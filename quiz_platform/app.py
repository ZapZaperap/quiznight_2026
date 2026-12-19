"""Local Quiznight server. Start with python app.py."""

import argparse
import hashlib
import io
import ipaddress
import json
import secrets
import sqlite3
import subprocess
import time
from contextlib import closing
from pathlib import Path

import segno
from flask import Flask, abort, jsonify, render_template, request, send_file
from waitress import serve

from game import RuleError, expire, host_action, new_game, require, submit, text
from rounds import INGREDIENTS, POINTS, QUESTIONS
from matching import ASSETS, accepted_names, choices, suggest

PRIVATE = [ipaddress.ip_network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def local_network(address):
    return any(address in net for net in PRIVATE)


def lan_addresses():
    interfaces = json.loads(subprocess.check_output(["ip", "-j", "-4", "addr", "show", "up"]))
    return [item["local"] for interface in interfaces for item in interface["addr_info"]
            if local_network(ipaddress.ip_address(item["local"]))]


def view(game, role, team):
    rounds = game["rounds"]
    # A batch has no award of its own. Only published parts contribute to public totals.
    scored = [part for r in rounds for part in r.get("results", [r])
              if role == "host" or part["phase"] == "shown"]
    teams = {key: {"name": info["name"], "active": info["active"],
                   "total": sum(r["scores"].get(key, 0) for r in scored)}
             for key, info in game["teams"].items()}
    state = dict(game=game["id"], teams=teams, team=team, number=len(rounds),
                 locked=game["locked"], current=None)
    if role == "host":
        state.update(rounds=rounds, questions=QUESTIONS, remaining=game.get("remaining"),
                     points=POINTS, ingredients=INGREDIENTS)
    if not rounds or (role == "team" and not team):
        return state
    r = rounds[-1]
    q = r["question"]
    if role != "host" and r.get("revealed"):
        state["current"] = r["results"][r["revealed"]-1]
        return state
    if role == "host" or r["phase"] == "shown":
        current = r.copy()
        if q["kind"] == "turn":
            current.update(options=list(choices(q["prompt"])), accepted=accepted_names(r))
            if role == "host":
                current["suggestion"] = suggest(q["prompt"], r["pending"])
                current["variants"] = choices(q["prompt"])
        state["current"] = current
        return state
    question = {k: v for k, v in q.items() if k not in ("solution", "original", "parts", "explanation")}
    if "parts" in q:
        question["parts"] = [dict(prompt=p["prompt"], unit=p["unit"]) for p in q["parts"]]
    if r["phase"] == "intro":
        question = dict(kind=q["kind"], title=q["title"], log=q.get("log"))
        if q["kind"] == "turn":
            question["prompt"] = q["prompt"]
    current = dict(question=question, phase=r["phase"], deadline=r["deadline"],
                   eligible=team in r["roster"], submitted=team in r["answers"])
    if r["phase"] == "correct":
        question["solution"] = q["solution"]
        current.update(original=r["originals"].get(team), eligible=team in r["originals"])
    if q["kind"] == "turn":
        current.update(queue=r["queue"], roster=r["roster"], turn=r["turn"],
                       pending=bool(r["pending"]))
        if role == "screen" and r["phase"] in ("open", "timeout"):
            current["latest"] = r["pending"] or next(
                (h["entry"] for h in reversed(r["history"]) if h["entry"]), "")
    state["current"] = current
    return state


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def read_archive(db, archive_id):
    row = db.execute("SELECT state FROM games WHERE id=? AND id < (SELECT max(id) FROM games)",
                     (archive_id,)).fetchone()
    require(row, "Archivierte Sitzung nicht gefunden.")
    return json.loads(row[0])


def create_app(database, join_url):
    app = Flask(__name__)
    screen_files = [Path(app.static_folder) / name for name in ("quiz.js", "presentation.js", "style.css")]

    def screen_revision():
        # A projector can stay open across deployments while still polling fresh game data.
        return "-".join(str(path.stat().st_mtime_ns) for path in screen_files)

    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
    with closing(sqlite3.connect(database)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS games (id INTEGER PRIMARY KEY, state TEXT NOT NULL)")
        if not db.execute("SELECT id FROM games LIMIT 1").fetchone():
            db.execute("INSERT INTO games(state) VALUES (?)", (json.dumps(new_game()),))
        db.commit()

    @app.before_request
    def local_only():
        remote = ipaddress.ip_address(request.remote_addr)
        if not (remote.is_loopback or local_network(remote)):
            abort(403)
        if request.method == "POST":
            if request.headers.get("X-Quiznight") != "1" or not request.is_json:
                abort(403)
            if request.headers.get("Origin", request.host_url.rstrip("/")) != request.host_url.rstrip("/"):
                abort(403)

    def check_host():
        if request.remote_addr != "127.0.0.1" or request.host.split(":")[0] not in ("localhost", "127.0.0.1"):
            abort(403)

    @app.after_request
    def private_response(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

    @app.get("/")
    def player():
        return render_template("index.html", role="team")

    @app.get("/host")
    def host():
        check_host()
        return render_template("index.html", role="host", join_url=join_url)

    @app.get("/screen")
    def screen():
        return render_template("index.html", role="screen", join_url=join_url, revision=screen_revision())

    @app.get("/keynes.png")
    def keynes():
        return send_file(ASSETS.parent / "beamer/categories/assets/keynes_beauty_contest.png")

    @app.get("/archives")
    def archives():
        check_host()
        with closing(sqlite3.connect(database)) as db:
            if "id" in request.args:
                game = read_archive(db, request.args["id"])
                return jsonify(view(game, "host", None))
            rows = db.execute("SELECT id, state FROM games ORDER BY id DESC LIMIT -1 OFFSET 1")
            summaries = []
            for key, raw in rows:
                game = json.loads(raw)
                summaries.append(dict(id=key, teams=[t["name"] for t in game["teams"].values()],
                                      rounds=len(game["rounds"])))
            return jsonify(summaries)

    @app.get("/qr")
    def qr():
        image = io.BytesIO()
        segno.make_qr(join_url).save(image, kind="png", scale=8, border=3)
        image.seek(0)
        return send_file(image, mimetype="image/png")

    @app.errorhandler(RuleError)
    def invalid(error):
        return jsonify(error=str(error)), 409

    @app.route("/api/<role>", methods=["GET", "POST"])
    def api(role):
        if role == "host":
            check_host()
        elif role not in ("screen", "team") or (role == "screen" and request.method != "GET"):
            abort(403)
        token = request.cookies.get("quizteam", "")
        issued = None
        # Serialize read/modify/write, including deadline checks and joining.
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row_id, raw = db.execute("SELECT id, state FROM games ORDER BY id DESC LIMIT 1").fetchone()
            game = json.loads(raw)
            teams = game["teams"]
            key = digest(token)
            team = next((t for t, info in teams.items()
                         if info["key"] == key or key in info.get("connections", [])), None)
            now = time.time()
            changed = expire(game["rounds"][-1] if game["rounds"] else None, now)
            if request.method == "POST":
                data = request.get_json()
                require(isinstance(data, dict) and data.get("game") == game["id"], "Die Sitzung hat gewechselt.")
                if role == "host":
                    if data.get("action") in ("new", "resume"):
                        if game["rounds"] and game["rounds"][-1]["deadline"] is not None:
                            game["remaining"] = game["rounds"][-1]["deadline"] - now
                        db.execute("UPDATE games SET state=? WHERE id=?", (json.dumps(game), row_id))
                        if data["action"] == "resume":
                            require(type(data.get("archive")) is int)
                            game = read_archive(db, data["archive"])
                            game["id"] = secrets.token_hex(8)
                            if "remaining" in game:
                                game["rounds"][-1]["deadline"] = now + game.pop("remaining")
                            elif game["rounds"]:
                                expire(game["rounds"][-1], now)
                        else:
                            game = new_game()
                        row_id = db.execute("INSERT INTO games(state) VALUES ('{}')").lastrowid
                        team = None
                    else:
                        host_action(game, data, now)
                elif data.get("action") == "rejoin":
                    team_id = data.get("team")
                    require(not team and game["locked"] and isinstance(team_id, str)
                            and team_id in teams, "Bitte ein angemeldetes Team auswählen.")
                    team = team_id
                    issued = secrets.token_urlsafe(32)
                    teams[team].setdefault("connections", []).append(digest(issued))
                elif data.get("action") == "join":
                    require(not team and not game["locked"], "Anmeldung geschlossen oder bereits angemeldet.")
                    name = text(data.get("name"), 36)
                    require(name and all(name.casefold() != x["name"].casefold() for x in teams.values()),
                            "Teamname fehlt oder ist bereits vergeben.")
                    team = secrets.token_hex(6)
                    issued = secrets.token_urlsafe(32)
                    teams[team] = dict(name=name, active=True, key=digest(issued))
                else:
                    require(team and game["rounds"] and data.get("round") == len(game["rounds"]),
                            "Diese Runde ist nicht mehr aktuell.")
                    submit(game["rounds"][-1], team, data)
                changed = True
            if changed:
                db.execute("UPDATE games SET state=? WHERE id=?", (json.dumps(game), row_id))
        state = view(game, role, team)
        if role == "screen":
            state["revision"] = screen_revision()
        response = jsonify(**state, now=now)
        if issued:
            response.set_cookie("quizteam", issued, httponly=True, samesite="Lax", max_age=31536000)
        return response

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--lan-ip", help="Private IPv4-Adresse oder 127.0.0.1 für einen lokalen Test")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--db", type=Path, default=Path(__file__).with_name("quiz.sqlite3"))
    args = parser.parse_args()
    addresses = [args.lan_ip] if args.lan_ip else lan_addresses()
    lan = addresses[0] if addresses else "127.0.0.1"
    if lan != "127.0.0.1" and not local_network(ipaddress.ip_address(lan)):
        parser.error("Bitte eine private IPv4-Adresse angeben.")
    join = f"http://{lan}:{args.port}/"
    local = f"http://127.0.0.1:{args.port}"
    print(f"Spielleitung  {local}/host\nLeinwand      {local}/screen\nTeams         {join}", flush=True)
    if len(addresses) > 1:
        print("Mehrere Adressen gefunden. Bei Bedarf mit --lan-ip auswählen:", ", ".join(addresses))
    if lan == "127.0.0.1":
        print("Nur auf diesem Laptop erreichbar.")
    listen = " ".join(f"{host}:{args.port}" for host in {"127.0.0.1", lan})
    serve(create_app(args.db, join), listen=listen)
