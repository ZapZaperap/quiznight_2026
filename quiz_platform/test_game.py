import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from app import create_app, view
from game import RuleError, close, decide_turn, expire, grade, host_action, new_game, start, submit
from matching import LISTS, artist_match, choices, clip_marks, music_match, suggest
from rounds import INGREDIENTS, QUESTIONS


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = new_game()
        self.game["teams"] = {team: {"active": True, "name": team} for team in "abcd"}

    def begin(self, kind, **settings):
        index = next(i for i, q in enumerate(QUESTIONS) if q["kind"] == kind)
        start(self.game, dict(index=index, **settings), 100)
        return self.game["rounds"][-1]

    def test_keynes(self):
        r = self.begin("keynes")
        for team, answer in zip("abc", ["3", "5", "10"]):
            submit(r, team, dict(phase="open", value=answer))
        self.assertFalse(r["scores"])
        close(r)
        self.assertEqual((r["mean"], r["target"]), ("6", "4"))
        self.assertEqual(r["scores"], {"a": 20, "b": 20, "c": 15})
        grade(r, dict(team="a", score=3))
        self.assertEqual(r["scores"]["a"], 3)
        empty = self.begin("keynes")
        close(empty)
        self.assertFalse(empty["scores"])

    def test_log_reciprocal_tie(self):
        index = next(i for i,q in enumerate(QUESTIONS) if q.get("log"))
        start(self.game, dict(index=index), 100)
        r = self.game["rounds"][-1]
        host_action(self.game, dict(action="open", phase="intro", round=1), 110)
        for team, answer in zip("abc", ["4000", "400000", "0,1"]):
            submit(r, team, dict(phase="open", value=["1",answer]+["1"]*6))
        with self.assertRaises(RuleError):
            submit(r, "d", dict(phase="open", value=["1"]*7+["0"]))
        close(r)
        self.assertEqual(r["results"][1]["ranks"], {"a": 1, "b": 1, "c": 2})
        self.assertEqual(r["results"][6]["question"]["solution"], "362000")

    def test_estimates_publish_one_at_a_time(self):
        r = self.begin("estimate", seconds=10, points=[9,4])
        parts = r["question"]["parts"]
        self.assertEqual(len(parts), 8)
        self.assertEqual(parts[-1]["solution"], "46.86")
        for invalid in ("1", ["1"]*7, ["1"]*7+[""], ["1"]*9):
            with self.assertRaises(RuleError):
                submit(r, "a", dict(phase="open", value=invalid))
        answers = [p["solution"] for p in parts]
        submit(r, "a", dict(phase="open", value=[answers[0]]+["9999998"]*7))
        submit(r, "b", dict(phase="open", value=["100"]+answers[1:]))
        for role in ["team","screen"]:
            public = view(self.game,role,"b")["current"]
            self.assertNotIn("answers", public)
            self.assertTrue(all(set(p)=={"prompt","unit"} for p in public["question"]["parts"]))
        self.assertTrue(expire(r, 110))
        self.assertFalse(expire(r, 111))
        self.assertEqual(r["results"][0]["scores"], {"a":9, "b":4})
        self.assertEqual(r["results"][1]["scores"], {"a":4, "b":9})
        self.assertEqual(view(self.game,"screen",None)["teams"]["a"]["total"],0)
        for i in range(8):
            reveal = dict(action="reveal", round=1, phase="review", part=i)
            with self.assertRaises(RuleError):
                host_action(self.game, dict(reveal, part=i+1), 111)
            host_action(self.game, reveal, 111)
            with self.assertRaises(RuleError):
                host_action(self.game, reveal, 111)
            for role in ["team","screen"]:
                public = view(self.game, role, "b")
                current = public["current"]
                self.assertEqual(current["question"],parts[i])
                self.assertNotIn("results",current)
                self.assertEqual(current["answers"]["b"],r["answers"]["b"][i])
                self.assertEqual(public["teams"]["a"]["total"],9+4*i)
                self.assertEqual(public["teams"]["b"]["total"],4+9*i)
            if i<7:
                with self.assertRaises(RuleError):
                    host_action(self.game, dict(action="start", round=1, index=0), 112)
        self.assertEqual(r["phase"], "shown")
        for _ in range(2):
            host_action(self.game, dict(action="grade",round=1,part=2,team="a",score=7), 120)
        self.assertEqual(view(self.game,"screen",None)["teams"]["a"]["total"],40)
        self.assertEqual(view(self.game,"host",None)["teams"]["a"]["total"],40)

    def test_keynes_range_and_fresh_rounds(self):
        indices = [i for i,q in enumerate(QUESTIONS) if q["kind"]=="keynes"]
        self.assertEqual(len(indices),2)
        for i, index in enumerate(indices):
            start(self.game,dict(index=index),100)
            r = self.game["rounds"][-1]
            for invalid in ["-0,1","100.001","1e2"]:
                with self.assertRaises(RuleError):
                    submit(r,"a",dict(phase="open",value=invalid))
            submit(r,"a",dict(phase="open",value=["0","100"][i]))
            close(r)
            self.assertEqual(r["mean"],["0","100"][i])
            self.assertAlmostEqual(float(r["target"]), i*200/3)
            self.assertEqual(r["points"], [20, 15, 10, 5])
            self.assertEqual(r["scores"], {"a": 20})
        custom = self.begin("keynes", points=[13, 9, 6], dense=False)
        for team, answer in zip("abc", ["3", "5", "10"]):
            submit(custom, team, dict(phase="open", value=answer))
        close(custom)
        self.assertEqual(custom["scores"], {"a": 13, "b": 13, "c": 6})

    def test_google_words_and_ranking(self):
        for ascending, dense, ranks in [(True, True, [1, 1, 2]), (True, False, [1, 1, 3]),
                                        (False, True, [2, 2, 1])]:
            r = self.begin("google", ascending=ascending, dense=dense)
            for bad in ["Wein ", "Wein7", "wein!", "Glüh", "Weinø", "Rot Wein"]:
                with self.assertRaises(RuleError):
                    submit(r, "a", dict(phase="open", value=bad))
            for team, word in zip("abc", ["Glühwein", "WEINglas", "Weißwein"]):
                submit(r, team, dict(phase="open", value=word))
            close(r)
            host_action(self.game, dict(action="counts", round=len(self.game["rounds"]),
                                        counts={"a": 1, "b": 1, "c": 2}), 120)
            self.assertEqual([r["ranks"][t] for t in "abc"], ranks)
            self.assertNotIn("d", r["scores"])

    def test_canonical_turns_and_privacy(self):
        r = self.begin("turn")
        host_action(self.game, dict(action="open", phase="intro", round=1), 100)
        topic = r["question"]["prompt"]
        self.assertEqual(suggest(topic, "Elfenbeinkueste"), "Côte d’Ivoire")
        self.assertEqual(suggest(topic, "Ghaana"), "Ghana")
        self.assertEqual(suggest("Pokémon der ersten Generation", "Bulbasaur"), "Bisasam")
        submit(r, "a", dict(turn=1, phase="open", value="Ivory Coast"))
        self.assertEqual(view(self.game, "screen", None)["current"]["latest"], "Ivory Coast")
        decide_turn(r, dict(turn=1, accept=True), 110)
        self.assertEqual(view(self.game, "screen", None)["current"]["latest"], "Ivory Coast")
        with self.assertRaises(RuleError):
            decide_turn(r, dict(turn=2, accept=True, entry="Elfenbeinküste"), 115)
        self.assertEqual(r["queue"][0], "b")
        submit(r, "b", dict(turn=2, phase="open", value="Ghana"))
        self.assertEqual(view(self.game, "screen", None)["current"]["latest"], "Ghana")
        decide_turn(r, dict(turn=2, accept=False), 116)
        self.assertEqual(view(self.game, "screen", None)["current"]["latest"], "Ghana")
        self.assertNotIn("latest", view(self.game, "team", "c")["current"])
        for role in ["team", "screen"]:
            self.assertNotIn("history", view(self.game, role, "b")["current"])

    def test_music_suggestions_and_correction(self):
        self.assertTrue(music_match("Mambo number five", "Mambo No. 5"))
        self.assertTrue(music_match("Dancing Quen", "Dancing Queen"))
        self.assertFalse(music_match("Toxicity", "Toxic"))
        self.assertFalse(music_match("", "Feel"))
        self.assertTrue(artist_match("Rihanna ft. Eminem", "Love the Way You Lie", "Eminem", True))
        self.assertTrue(artist_match("Eminem (feat. Rihanna)", "Love the Way You Lie", "Eminem", True))
        self.assertFalse(artist_match("Eminem", "Love the Way You Lie", "Eminem", True))
        r = self.begin("music")
        submit(r, "a", dict(phase="open", value=["All of me!", "John Legend"]+[""]*18))
        close(r)
        self.assertEqual(r["scores"]["a"], 2)
        grade(r, dict(team="a", marks=[False]*20, score=0))
        self.assertEqual(r["scores"]["a"], 0)

    def test_rejoin_and_resume_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            app = create_app(Path(folder)/"game.sqlite3", "http://localhost/")
            host, first, second = [app.test_client() for _ in range(3)]
            game = host.get("/api/host").json["game"]

            def post(client, action, **data):
                return client.post("/api/host" if client is host else "/api/team",
                                   json=dict(action=action, game=game, **data), headers={"X-Quiznight":"1"})

            team = post(first, "join", name="One").json["team"]
            post(host, "lock", locked=True)
            log_index = next(i for i,q in enumerate(QUESTIONS) if q.get("log"))
            post(host, "start", round=0, index=log_index, seconds=100)
            intro = first.get("/api/team").json["current"]
            self.assertEqual(intro["phase"], "intro")
            self.assertIsNone(intro["deadline"])
            post(host, "open", round=1, phase="intro")
            post(first, "answer", phase="open", round=1, value=["100"]*8)
            self.assertNotIn("original", host.get("/api/screen").json["current"]["question"])
            recovered = post(second, "rejoin", team=team).json
            self.assertTrue(recovered["current"]["submitted"])
            self.assertEqual(first.get("/api/team").json["team"], team)
            self.assertEqual(post(second, "answer", phase="open", round=1, value=["200"]*8).status_code, 409)
            post(host, "close", round=1, phase="open")
            post(host, "reveal", round=1, phase="review", part=0)
            self.assertEqual(second.get("/api/team").json["teams"][team]["total"], 5)
            game = post(host, "new").json["game"]
            post(host, "resume", archive=1)
            game = host.get("/api/host").json["game"]
            post(host, "grade", round=1, part=0, team=team, score=9)
            self.assertEqual(first.get("/api/team").json["teams"][team]["total"], 9)
            self.assertEqual(host.get("/archives?id=1").json["teams"][team]["total"], 40)
            post(host, "reveal", round=1, phase="review", part=1)
            self.assertEqual(first.get("/api/team").json["teams"][team]["total"], 14)
            self.assertEqual(len(host.get("/archives").json), 2)
            self.assertEqual(host.get("/archives", environ_base={"REMOTE_ADDR":"192.168.1.5"}).status_code, 403)

    def test_correction(self):
        r = self.begin("order")
        key = QUESTIONS[r["index"]]
        q = r["question"]
        self.assertEqual([q["items"][i] for i in q["solution"]], [key["items"][i] for i in key["solution"]])
        for role in ["screen","team"]:
            public = view(self.game,role,"a")["current"]["question"]
            self.assertEqual(public["items"],q["items"])
            self.assertNotIn("solution",public)
        r["question"].update(items=list("ABCDE"), solution=[0, 1, 2, 3, 4])
        submit(r, "a", dict(phase="open", value=[1, 0, 2, 4, 3]))
        close(r)
        r["phase"] = "correct"
        for value in ([0, 1, 2], [1, 4, 3], [1, 1], [1, 2, 6]):
            with self.assertRaises(RuleError):
                submit(r, "a", dict(phase="correct", value=value))
        submit(r, "a", dict(phase="correct", value=[1, 2, 4]))
        close(r)
        self.assertEqual(r["scores"]["a"], 6)

    def test_turn_decisions(self):
        r = self.begin("turn")
        self.assertEqual(r["phase"], "intro")
        self.assertFalse(expire(r, 1000))
        self.assertIsNone(r["deadline"])
        self.assertFalse(r["queue"])
        host_action(self.game, dict(action="open", phase="intro", round=1), 100)
        self.assertEqual(r["deadline"], 160)
        self.assertTrue(expire(r, 160))
        self.assertEqual(r["phase"], "timeout")
        decide_turn(r, dict(turn=1, accept=False), 162)
        submit(r, "b", dict(phase="open", turn=2, value="Ghana"))
        self.assertFalse(expire(r, 300))
        decide_turn(r, dict(turn=2, accept=True), 305)
        with self.assertRaises(RuleError):
            decide_turn(r, dict(turn=3, accept=True, entry="GHANA"), 306)
        decide_turn(r, dict(turn=3, accept=False), 307)
        decide_turn(r, dict(turn=4, accept=False), 308)
        self.assertEqual(r["ranks"], {"a": 4, "c": 3, "d": 2, "b": 1})
        self.assertEqual(r["scores"], {"a":15,"c":20,"d":25,"b":30})

    def test_google_zero_results_share_last_rank(self):
        for ascending, expected in [(True, [3, 2, 1, 3]), (False, [3, 1, 2, 3])]:
            r = self.begin("google", ascending=ascending)
            for team in r["roster"]:
                submit(r, team, dict(phase="open", value="Rotwein"))
            close(r)
            host_action(self.game, dict(action="counts", round=len(self.game["rounds"]),
                                        counts={"a": 0, "b": 20, "c": 1, "d": 0}), 120)
            self.assertEqual([r["ranks"][t] for t in "abcd"], expected)
            self.assertEqual(r["scores"]["a"], r["scores"]["d"])
            self.assertEqual(r["scores"]["a"], 10)
        self.assertEqual(self.begin("google",points=[8,2])["points"],[8,2])
        self.assertEqual(self.begin("turn",points=[7,4])["points"],[7,4])

    def test_grid_methods(self):
        for method in ["minus10","full"]:
            for correct in [0,10,11,12,15,20,25]:
                r = self.begin("grid", method=method)
                rows = [[pixel ^ int(y*5+x>=correct) for x,pixel in enumerate(row)]
                        for y,row in enumerate(r["question"]["solution"])]
                submit(r,"a",dict(phase="open",value=rows))
                close(r)
                self.assertEqual(r["correct_pixels"]["a"],correct)
                self.assertEqual(r["scores"]["a"],correct if method=="full" else max(0,correct-10))

    def test_pause_and_shot(self):
        r = self.begin("pause", seconds=5)
        index = r["index"]
        self.assertEqual([q["kind"] for q in QUESTIONS[index-1:index+2]], ["turn","pause","shot"])
        self.assertFalse(expire(r, 200))
        self.assertIsNone(r["deadline"])
        with self.assertRaises(RuleError):
            submit(r, "a", dict(phase="paused",value="1"))
        with self.assertRaises(RuleError):
            grade(r, dict(team="a",score=5))
        host_action(self.game, dict(action="start",round=1,index=index+1), 200)
        shot = self.game["rounds"][-1]
        self.assertEqual(shot["question"]["solution"], INGREDIENTS)
        submit(shot,"a",dict(phase="open",value=["Honig","Gin","GIN","Rosemarin"]))
        close(shot)
        with self.assertRaises(RuleError):
            grade(shot, dict(team="a",matches=[3,1,1,0],score=4))
        grade(shot, dict(team="a",matches=[3,1,None,0],score=3))
        self.assertEqual(shot["marks"]["a"], [True,True,False,True])
        self.assertEqual(shot["scores"]["a"],3)

    def test_csv_variants_and_nidoran(self):
        for topic in LISTS:
            for name, variants in choices(topic).items():
                for alias in variants:
                    self.assertEqual(suggest(topic, alias), name)
        topic = "Pokémon der ersten Generation"
        self.assertEqual(len(choices(topic)), 150)
        self.assertEqual(set(choices(topic)["Nidoran"]), {"Nidoran", "Nidoran♀", "Nidoran♂"})
        index = next(i for i, q in enumerate(QUESTIONS) if q["prompt"] == topic)
        start(self.game, dict(index=index), 100)
        r = self.game["rounds"][-1]
        host_action(self.game, dict(action="open", phase="intro", round=1), 101)
        decide_turn(r, dict(turn=1, accept=True, entry="Nidoran♀"), 102)
        with self.assertRaises(RuleError):
            decide_turn(r, dict(turn=2, accept=True, entry="Nidoran♂"), 103)

    def test_clip_marks_and_manual_override(self):
        r = self.begin("clip")
        host_action(self.game, dict(action="open", phase="intro", round=1), 100)
        answers = ["A HOLE", "Jannine", "517,00", "gelb Gruen, weiss blau rot", "43.0",
                   "Wassermelone", "05", "3", "15", "Computer Mouse, Remote Control Tastatur"]
        submit(r, "a", dict(phase="open", value=answers))
        close(r)
        self.assertEqual(r["marks"]["a"], [True]*10)
        self.assertEqual(r["scores"]["a"], 10)
        grade(r, dict(team="a", marks=[False]+[True]*9, score=9))
        self.assertEqual(r["scores"]["a"], 9)
        wrong = answers.copy()
        wrong[2], wrong[3], wrong[9] = "517.1", "Rot Rot Blau Grün Gelb", "Maus Maus Tastatur"
        self.assertEqual(clip_marks(r["question"], wrong), [i not in (2,3,9) for i in range(10)])

    def test_final_has_no_points(self):
        r = self.begin("final", dense=False)
        self.assertEqual(r["phase"], "shown")
        self.assertFalse(r["dense"])
        self.assertFalse(r["scores"])
        with self.assertRaises(RuleError):
            grade(r, dict(team="a", score=3))

    def test_paused_archive_clock(self):
        with tempfile.TemporaryDirectory() as folder, patch("app.time.time") as clock:
            clock.return_value = 100
            client = create_app(Path(folder)/"test.sqlite3", "http://localhost/").test_client()
            game = client.get("/api/host").json["game"]

            def post(role, **data):
                return client.post("/api/"+role, json=dict(game=game, **data),
                                   headers={"X-Quiznight":"1"}).json

            post("team", action="join", name="A")
            post("host", action="start", index=0, round=0, seconds=60)
            clock.return_value = 115
            game = post("host", action="new")["game"]
            clock.return_value = 300
            resumed = post("host", action="resume", archive=1)
            self.assertEqual(resumed["current"]["deadline"], 345)
            self.assertEqual(client.get("/archives?id=1").json["remaining"], 45)

    def test_restart_and_privacy(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "quiz.sqlite3"
            client = create_app(path, "http://localhost/").test_client()
            game = client.get("/api/team").json["game"]
            headers = {"X-Quiznight": "1"}

            def post(role, **data):
                return client.post("/api/"+role, json=dict(game=game, **data), headers=headers)

            self.assertEqual(client.get("/api/host", environ_base={"REMOTE_ADDR":"192.168.1.5"}).status_code, 403)
            team = post("team", action="join", name="Sterne").json["team"]
            index = next(i for i,q in enumerate(QUESTIONS) if q["kind"]=="grid")
            post("host", action="start", index=index, round=0, seconds=100)
            grid = [row.copy() for row in QUESTIONS[index]["solution"]]
            grid[0][0] ^= 1
            invalid = post("team", phase="open", round=1, value=grid[:-1])
            self.assertEqual(invalid.status_code, 409)
            self.assertEqual(post("team", phase="open", round=1, value=grid).status_code, 200)
            self.assertEqual(post("team", phase="open", round=1, value=grid).status_code, 409)
            post("host", action="close", phase="open", round=1)
            for role in ("team", "screen"):
                view = client.get("/api/"+role).json
                self.assertNotIn("solution", view["current"]["question"])
                self.assertNotIn("answers", view["current"])
                self.assertEqual(view["teams"][team]["total"], 0)
            client = create_app(path, "http://localhost/").test_client()
            self.assertEqual(client.get("/api/host").json["current"]["scores"][team], 14)
            post("host", action="reveal", phase="review", round=1)
            screen = client.get("/api/screen").json
            self.assertEqual(screen["teams"][team]["total"], 14)
            self.assertEqual(screen["current"]["correct_pixels"][team], 24)
            self.assertEqual(screen["current"]["scores"][team], 14)
            self.assertIn(f'data-revision="{screen["revision"]}"', client.get("/screen").get_data(as_text=True))
