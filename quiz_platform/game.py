"""Game rules. All changes happen inside the server's SQLite transaction."""

import re
import secrets
from fractions import Fraction

from rounds import INGREDIENTS, POINTS, QUESTIONS
from matching import accepted_names, choices, clip_marks, music_marks, normalized, suggest


class RuleError(ValueError):
    pass


def require(condition, message="Diese Aktion ist gerade nicht möglich."):
    if not condition:
        raise RuleError(message)


def text(value, limit=200):
    require(isinstance(value, str) and len(value) <= limit, "Text zu lang oder ungültig.")
    return value.strip()


def number(value):
    value = text(value, 40).replace(",", ".").replace(" ", "")
    require(re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)", value),
            "Bitte eine Zahl ohne Tausenderpunkte eingeben.")
    return Fraction(value)


def integer(value, low=0, high=9999):
    require(type(value) is int and low <= value <= high, f"Bitte eine ganze Zahl von {low} bis {high} eingeben.")
    return value


def new_game():
    return dict(id=secrets.token_hex(8), teams={}, rounds=[], locked=False)


def start(game, data, now):
    roster = [t for t, info in game["teams"].items() if info["active"]]
    question = QUESTIONS[integer(data.get("index"), 0, len(QUESTIONS)-1)].copy()
    require(roster or question["kind"] == "pause" or (question["kind"] == "final" and game["teams"]),
            "Zuerst ein Team anmelden.")
    seconds = integer(data.get("seconds", 0), 0, 3600)
    r = dict(index=data["index"], question=question, roster=roster, answers={}, scores={}, marks={}, ranks={},
             phase="open", deadline=now+seconds if seconds else None)
    kind = question["kind"]
    if kind == "pause":
        r.update(phase="paused", deadline=None, roster=[])
    if kind == "final":
        r.update(phase="shown", dense=data.get("dense", True) is True, deadline=None, roster=[])
    if kind in POINTS:
        points = data.get("points", POINTS[kind])
        require(isinstance(points, list) and 1 <= len(points) <= 100, "Punkteliste prüfen.")
        r["points"] = [integer(p) for p in points]
        r["dense"] = data.get("dense", True) is True
    if kind == "google":
        r.update(counts={}, ascending=data.get("ascending", True) is True)
    if kind == "order":
        order = list(range(len(question["items"])))
        secrets.SystemRandom().shuffle(order)
        if order == question["solution"]:
            order.reverse()
        question.update(items=[question["items"][i] for i in order],
                        solution=[order.index(i) for i in question["solution"]])
    if kind == "grid":
        method = data.get("method", "minus10")
        require(method in ("minus10", "full"), "Wertung prüfen.")
        r.update(method=method, correct_pixels={})
        question["policy"] = ("Ein Punkt je richtigem Pixel ab dem 11. Treffer."
                              if method == "minus10" else "Ein Punkt je richtigem Pixel.")
    if kind == "clip" or (question.get("log") and not any(
            old["question"].get("log") for old in game["rounds"])):
        r.update(phase="intro", seconds=seconds, deadline=None)
    if kind == "turn":
        require(len(roster) >= 2, "Mindestens zwei aktive Teams nötig.")
        r.update(phase="intro", queue=[], history=[], pending="", deadline=None, turn=0)
    if kind == "manual":
        r.update(phase="review", deadline=None)
    if kind == "shot":
        ingredients = text(data.get("ingredients", "\n".join(INGREDIENTS)), 500).splitlines()
        labels = [i.strip() for i in ingredients if i.strip()]
        require(1 <= len(labels) <= 12 and len(set(i.casefold() for i in labels)) == len(labels),
                "Jede Zutat einmal eintragen, eine pro Zeile.")
        question.update(solution=labels, fields=[f"Zutat {i+1}" for i in range(len(labels))])
        r["matches"] = {}
    if kind == "music":
        question["policy"] = text(data.get("policy", "Hauptinterpret genügt"))
        question["strict"] = data.get("strict") is True
    game["rounds"].append(r)


def validate_answer(r, team, value):
    q = r["question"]
    kind = q["kind"]
    if kind == "estimate" and "parts" in q:
        require(isinstance(value, list) and len(value) == len(q["parts"]), "Alle Schätzungen eintragen.")
        for i, answer in enumerate(value, 1):
            try:
                estimate = number(answer)
                require(not q["log"] or estimate > 0, "Bitte eine positive Zahl eingeben.")
            except RuleError as error:
                raise RuleError(f"Frage {i} · {error}") from error
        return [v.strip() for v in value]
    if kind in ("estimate", "keynes"):
        numeric = number(value)
        if kind == "keynes":
            require(0 <= numeric <= 100, "Bitte eine Zahl von 0 bis 100 eingeben.")
        require(not q.get("log") or numeric > 0, "Für Log bitte eine positive Zahl eingeben.")
        return value.strip()
    if kind == "google":
        require(isinstance(value, str) and re.fullmatch(r"[a-zA-ZäöüÄÖÜßẞ]{1,200}", value),
                "Nur Buchstaben ohne Leerzeichen eingeben.")
        require(q["prompt"].lower() in value.lower(), f'Das Wort muss „{q["prompt"]}“ enthalten.')
        return value
    if kind == "turn":
        value = text(value)
        require(value, "Bitte eine Antwort eingeben.")
        return value
    require(isinstance(value, list), "Antwortformat prüfen.")
    if kind == "grid":
        require(len(value) == q["height"] and all(
            isinstance(row, list) and len(row) == q["width"]
            and all(type(pixel) is int and pixel in (0, 1) for pixel in row)
            for row in value), "Ungültiges Raster.")
    elif kind == "order":
        require(all(type(i) is int for i in value))
        if r["phase"] == "correct":
            require(team in r["originals"])
            for sequence in [r["originals"][team], q["solution"]]:
                require(value == [i for i in sequence if i in value],
                        "Streicht weitere Elemente, bis die Reihenfolge stimmt.")
        else:
            require(sorted(value) == list(range(len(q["items"]))))
    else:
        require(len(value) == len(q["fields"]))
        value = [text(v) for v in value]
        require(any(value), "Mindestens eine Antwort eingeben.")
    return value


def submit(r, team, data):
    require(team in r["roster"], "Ihr seid ab der nächsten Runde dabei.")
    phase = r["phase"]
    require(phase in ("open", "correct") and phase == data.get("phase"), "Abgabe geschlossen.")
    if r["question"]["kind"] == "turn":
        require(team == r["queue"][0] and data.get("turn") == r["turn"] and not r["pending"])
        r["pending"] = validate_answer(r, team, data.get("value"))
        r["deadline"] = None
    else:
        require(team not in r["answers"], "Bereits abgegeben.")
        r["answers"][team] = validate_answer(r, team, data.get("value"))


def award(r, team, rank):
    r["ranks"][team] = rank
    r["scores"][team] = r["points"][rank-1] if rank <= len(r["points"]) else 0


def score_numbers(r):
    values = {t: number(v) for t, v in r["answers"].items()}
    if not values:
        return
    q = r["question"]
    if q["kind"] == "keynes":
        mean = sum(values.values()) / len(values)
        target = mean * Fraction(2, 3)
        r.update(mean=format(float(mean), ".10g"), target=format(float(target), ".10g"))
    else:
        target = number(q["solution"])
    # Ranking by max(x/y,y/x) is identical to absolute log distance, with exact ties.
    if q.get("log"):
        errors = {t: max(v/target, target/v) for t, v in values.items()}
    else:
        errors = {t: abs(v-target) for t, v in values.items()}
    rank_values(r, errors)


def rank_values(r, errors):
    previous, rank = None, 0
    for position, team in enumerate(sorted(errors, key=errors.get), 1):
        if errors[team] != previous:
            rank = rank+1 if r["dense"] else position
        award(r, team, rank)
        previous = errors[team]


def close(r):
    require(r["phase"] in ("open", "correct"))
    q = r["question"]
    require(q["kind"] != "turn")
    r["deadline"] = None
    if q["kind"] == "order" and r["phase"] == "open":
        r.update(phase="between", originals=r["answers"], answers={})
        return
    r["phase"] = "review"
    if q["kind"] == "estimate" and "parts" in q:
        # Each result is scored and published like an individual numerical round.
        r.update(results=[], revealed=0)
        for i, part in enumerate(q["parts"]):
            result = dict(question=part, phase="review", deadline=None, roster=r["roster"],
                          dense=r["dense"], points=r["points"], scores={}, ranks={}, marks={},
                          answers={team: values[i] for team, values in r["answers"].items()})
            score_numbers(result)
            r["results"].append(result)
    elif q["kind"] in ("estimate", "keynes"):
        score_numbers(r)
    if q["kind"] == "order":
        r["scores"] = {team: 2 * len(value) for team, value in r["answers"].items()}
    if q["kind"] in ("music", "clip"):
        assess = music_marks if q["kind"] == "music" else clip_marks
        for team, answers in r["answers"].items():
            r["marks"][team] = assess(q, answers)
            r["scores"][team] = sum(r["marks"][team])
    if q["kind"] == "grid":
        for team, rows in r["answers"].items():
            correct = sum(a == b for row, key in zip(rows, q["solution"]) for a, b in zip(row, key))
            r.setdefault("correct_pixels", {})[team] = correct
            r["scores"][team] = max(0, correct - 10) if r.get("method") == "minus10" else correct


def expire(r, now):
    if r and r["deadline"] is not None and now >= r["deadline"]:
        if r["question"]["kind"] == "turn":
            r.update(phase="timeout", deadline=None)
        else:
            close(r)
        return True
    return False


def decide_turn(r, data, now):
    require(r["question"]["kind"] == "turn" and data.get("turn") == r["turn"])
    require(r["phase"] in ("open", "timeout"))
    queue = r["queue"]
    team = queue[0]
    entry = r["pending"] or text(data.get("entry", ""))
    accepted = data.get("accept") is True
    canonical = None
    if accepted:
        require(entry, "Bitte den Begriff eintragen.")
        topic = r["question"]["prompt"]
        canonical = text(data.get("canonical", "")) or suggest(topic, entry)
        require(canonical in choices(topic), "Bitte einen gültigen Listeneintrag auswählen.")
        require(normalized(canonical) not in {normalized(n) for n in accepted_names(r)}, "Bereits genannt.")
    r["history"].append(dict(team=team, entry=entry, accepted=accepted, canonical=canonical))
    if accepted:
        queue.append(team)
    else:
        award(r, team, len(queue))
    queue.pop(0)
    r.update(turn=r["turn"]+1, pending="", phase="open", deadline=now+60)
    if len(queue) == 1:
        award(r, queue[0], 1)
        r.update(phase="review", deadline=None)


def grade(r, data):
    if "results" in r:
        r = r["results"][integer(data.get("part"), 0, len(r["results"])-1)]
    require(r["phase"] in ("review", "shown"))
    team = data.get("team")
    require(isinstance(team, str) and team in r["roster"])
    marks = data.get("marks")
    if "matches" in r and team in r["answers"]:
        matches = data.get("matches")
        size = len(r["question"]["solution"])
        require(isinstance(matches, list) and len(matches) == size)
        used = set()
        for guess, index in zip(r["answers"][team], matches):
            if index is not None:
                integer(index, 0, size-1)
                require(guess and index not in used, "Jede Zutat nur einmal einer Antwort zuordnen.")
                used.add(index)
        r["matches"][team] = matches
        marks = [i in used for i in range(size)]
    if marks is not None:
        require("fields" in r["question"] and isinstance(marks, list))
        require(len(marks) == len(r["question"]["fields"]) and all(type(m) is bool for m in marks))
        r["marks"][team] = marks
    r["scores"][team] = integer(data.get("score"), -9999, 9999)


def host_action(game, data, now):
    action = data.get("action")
    rounds = game["rounds"]
    if action == "lock":
        game["locked"] = data.get("locked") is True
        return
    if action == "team":
        team = data.get("team")
        require(isinstance(team, str) and team in game["teams"])
        info = game["teams"][team]
        name = text(data.get("name"), 36)
        require(name and all(t == team or x["name"].casefold() != name.casefold()
                             for t, x in game["teams"].items()), "Teamname fehlt oder ist vergeben.")
        info.update(name=name, active=data.get("active") is True)
        return
    if action in ("grade", "counts"):
        r = rounds[integer(data.get("round"), 1, len(rounds))-1]
        if action == "counts":
            require(r["question"]["kind"] == "google" and r["phase"] in ("review", "shown"))
            counts = data.get("counts")
            require(isinstance(counts, dict) and counts.keys() == r["answers"].keys(),
                    "Für jede Abgabe die Trefferzahl eintragen.")
            r["counts"] = {t: integer(n, 0, 10**15) for t, n in counts.items()}
            # Zero hits always come after all positive counts, with a shared rank.
            rank_values(r, {t: (n == 0, n if r["ascending"] else -n) for t, n in counts.items()})
        else:
            grade(r, data)
        return
    require(data.get("round") == len(rounds), "Runde hat gewechselt.")
    r = rounds[-1] if rounds else None
    if action == "start":
        require(not r or r["phase"] in ("shown", "paused"))
        start(game, data, now)
        return
    require(r and data.get("phase") == r["phase"], "Spielstand geändert.")
    if action == "open":
        require(r["phase"] == "intro")
        if r["question"]["kind"] == "turn":
            r.update(phase="open", queue=r["roster"].copy(), turn=1, deadline=now+60)
        else:
            r.update(phase="open", deadline=now+r["seconds"] if r["seconds"] else None)
    elif action == "close":
        close(r)
    elif action == "correct":
        require(r["phase"] == "between")
        seconds = integer(data.get("seconds", 0), 0, 3600)
        r.update(phase="correct", deadline=now+seconds if seconds else None)
    elif action == "reveal":
        require(r["phase"] == "review")
        if "results" in r:
            require(data.get("part") == r["revealed"], "Diese Frage wurde bereits aufgelöst.")
            r["results"][r["revealed"]]["phase"] = "shown"
            r["revealed"] += 1
            if r["revealed"] < len(r["results"]):
                return
        if r["question"]["kind"] == "google":
            require(r["counts"].keys() == r["answers"].keys(), "Zuerst Trefferzahlen speichern.")
        r["phase"] = "shown"
    elif action == "decide":
        decide_turn(r, data, now)
    elif action == "retry":
        require(r["phase"] == "timeout" and data.get("turn") == r["turn"])
        r.update(phase="open", deadline=now+60, turn=r["turn"]+1)
    else:
        raise RuleError("Unbekannte Aktion.")
