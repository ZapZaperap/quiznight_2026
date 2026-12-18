import tempfile
import unittest
from pathlib import Path

from app import create_app
from game import RuleError, close, decide_turn, expire, grade, new_game, start, submit
from rounds import QUESTIONS


class GameTests(unittest.TestCase):
    def setUp(self):
        self.game = new_game()
        self.game["teams"] = {team: {"active": True} for team in "abcd"}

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
        self.assertEqual(r["scores"], {"a": 5, "b": 5, "c": 2})
        grade(r, dict(team="a", score=3))
        self.assertEqual(r["scores"]["a"], 3)
        empty = self.begin("keynes")
        close(empty)
        self.assertFalse(empty["scores"])

    def test_log_reciprocal_tie(self):
        r = self.begin("estimate", dense=True)
        r["question"].update(solution="100", log=True)
        for team, answer in zip("abc", ["10", "1000", "0,1"]):
            submit(r, team, dict(phase="open", value=answer))
        with self.assertRaises(RuleError):
            submit(r, "d", dict(phase="open", value="0"))
        close(r)
        self.assertEqual(r["ranks"], {"a": 1, "b": 1, "c": 2})

    def test_correction(self):
        r = self.begin("order")
        r["question"].update(items=list("ABCDE"), solution=[0, 1, 2, 3, 4])
        submit(r, "a", dict(phase="open", value=[1, 0, 2, 4, 3]))
        close(r)
        r["phase"] = "correct"
        for value in ([0, 1, 2], [1, 4, 3], [1, 1], [1, 2, 6]):
            with self.assertRaises(RuleError):
                submit(r, "a", dict(phase="correct", value=value))
        submit(r, "a", dict(phase="correct", value=[1, 2, 4]))
        close(r)
        self.assertEqual(r["scores"]["a"], 3)

    def test_turn_decisions(self):
        r = self.begin("turn")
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
            self.assertEqual(client.get("/api/host").json["current"]["scores"][team], 24)
            post("host", action="reveal", phase="review", round=1)
            self.assertEqual(client.get("/api/screen").json["teams"][team]["total"], 24)
