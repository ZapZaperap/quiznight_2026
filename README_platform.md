# Quiznight · Weihnachtsquiz 2026

A local companion to `main.pdf`. The app collects team answers, runs the game and calculates scores. The host, team and projector interfaces are in German. Keep the deck and media in your existing presentation setup.

## Start on the laptop

The project environment is already installed. From the workspace root run

```bash
.venv/bin/python app.py
```

Open [Spielleitung](http://127.0.0.1:8080/host) on the laptop. Show [Leinwand](http://127.0.0.1:8080/screen) in a second window for the QR code, current round, results and standings. Each team scans the code with one phone or opens the Teams address printed at startup. The laptop and phones need to reach each other over the LAN on TCP port 8080. All assets and grading run locally. The laptop's loopback address is reserved for host access.

The server listens on loopback and the first active private IPv4 address. If it chooses a VPN or virtual network, pass the laptop's Wi-Fi address explicitly, for example `.venv/bin/python app.py --lan-ip 192.168.1.23`. With no eligible LAN address, the server runs locally. Use a trusted private network. Team traffic is plain HTTP and joining is open to that network until you close registration. The LAN address serves the team and projector views.

For a solo rehearsal with separate data, run

```bash
.venv/bin/python app.py --lan-ip 127.0.0.1 --db rehearsal.sqlite3
```

Use a separate browser profile per team. Tabs in the same profile share a team cookie.

## Run a game

1. Under **Teams**, check names and active teams. You can close registration. Each round takes a snapshot of the active roster at start. Late arrivals can play in the next round.
2. Under **Spiel**, choose the prompt from the PDF sequence and start it. Numbers use the displayed units. Use commas or decimal points without thousands separators. Set a deadline in seconds or 0 for manual close. The laptop enforces deadlines, even after restart.
3. **Abgabe schließen** freezes submissions. For **Ordnen**, start the separate correction phase, then close it too. Teams can use arrows to order items or drag with a mouse. During correction they can strike items from their own original order. Only correctly ordered subsequences are accepted.
4. Review the scores. For **Clip Quiz** and **Musikquiz**, tick the accepted fields. For **Mystery Shot**, tick each recognized reference ingredient once, regardless of the order or spelling in the team's answer. Edit any total directly if needed. Click **Speichern** on each changed team. Automatic results are already saved.
5. **Ergebnisse zeigen** publishes the answers and points to everyone. Use **Wertungen** to correct earlier results. Changes to published scores immediately update the totals. Each point entry replaces that team's previous award for the round. For separate bonus or penalty points, select **Freie Punkte**.
6. In **Round it goes**, the team can type a term or the host can enter a spoken answer. A submitted term stops the 60-second clock. The host accepts or eliminates and the next turn begins. On timeout, the host may also grant another 60 seconds. Check aliases and semantic duplicates against the visible history. The last team wins.

**Compression** uses the three patterns from PDF pages 91, 93 and 95. Show the private reference to champions separately. Teams tap pixels. Red crosses mark mismatches after reveal. **Clip Quiz** collects the ten answers as one form. Close the form before projecting the answer slides. Enter the actual **Mystery Shot** ingredients before starting that round.

## Stop, resume and reset

Stop with Ctrl+C. Restart with the same command and database path to resume. The laptop stores one JSON snapshot per session in SQLite (`quiz.sqlite3` by default). Accepted submissions, configured rounds, timers, team identity, and saved grades survive restart. Unsent form edits live in the browser. Use the same browser profile and laptop address to rejoin. An expired deadline is processed on the next request. Clients poll about every 1.5 seconds.

**Teams → Neue Sitzung beginnen** archives the current session and starts an empty one after confirmation. The app opens the latest session. To keep an independently restartable copy, copy the database while the server is stopped and select the copy with `--db`. Keep the file private as it includes solutions and team data.

## Fresh installation

Arch Linux needs Python, uv and iproute2. These are present on the current laptop. Install the project packages from the workspace root with internet access once.

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

Run the focused checks with `.venv/bin/python -m unittest -v`. The application uses Flask, Waitress and Segno. SQLite is included with Python on this laptop. The optional browser testing tools used during development are outside the runtime requirements.

## Editing the quiz

- [rounds.py](rounds.py) holds the private questions, grids, solutions and displayed units. Ordering keys are zero-based indices into the displayed items. Grid dimensions follow the rectangular binary pattern. Changes take effect for newly started rounds after restarting.
- [game.py](game.py) contains the scoring and game rules. [app.py](app.py) handles LAN access, SQLite and role-specific data.
- [static/style.css](static/style.css) sets the colors and layout. [static/quiz.js](static/quiz.js) handles the three browser views.
- [Open questions and assumptions](QUESTIONS.md) lists the current defaults. The earlier feasibility study is under [investigation](investigation/README.md).
