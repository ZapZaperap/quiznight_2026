# Quiznight · Weihnachtsquiz 2026

A local companion to `main.pdf`. The app collects team answers, runs the game and calculates scores. The host, team and projector interfaces are in German. Keep the deck and media in your existing presentation setup.

## Start on the laptop

Run the commands below from the `quiz_platform/` directory. Keep the adjacent `assets/` and `beamer/` directories available for the answer lists and Keynes portrait.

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

1. Under **Teams**, check names and active teams. Close registration to enable **Wieder beitreten** for phones without a team cookie. Anyone on the trusted LAN can then select a registered team. All connections to a team share one answer per phase. Late arrivals can play in the next round.
2. Under **Spiel**, select a round. Use the app's projector for the updated questions and order. Numbers use the displayed units. Use commas or decimal points without thousands separators. Set a deadline in seconds or 0 for manual close. The laptop enforces deadlines, even after restart.
3. **Abgabe schließen** freezes submissions. For **Ordnen**, everyone sees the same shuffled list. Teams can use arrows or drag with a mouse. Start the correction phase to reveal the solution, then close it too. Teams can only strike items from their original order. Each retained item in a valid sequence earns two points.
4. Review the scores. For **Clip Quiz** and **Musikquiz**, correct the automatic suggestions as needed. For **Mystery Shot**, assign each accepted guess to one ingredient. Each ingredient can count once. Unmatched guesses appear in red, accepted guesses in green. Edit any total directly if needed. Click **Speichern** on each changed team. Automatic results are already saved.
5. **Ergebnisse zeigen** publishes the answers and points to everyone. Use **Wertungen** to correct earlier results. Changes to published scores immediately update the totals. Each point entry replaces that team's previous award for the round. For separate bonus or penalty points, select **Freie Punkte**.
6. In **Round it goes**, announce the category, then click **Ersten Zug starten** to start the first 60-second turn. A submitted term stops the clock. Review the suggestion or search by any listed name before accepting. For spoken answers, enter the term and select its list entry. Aliases count as the same answer, including both forms of Nidoran. After timeout, eliminate the team or grant another 60 seconds. Only the host sees the history until reveal.
7. Select **Endstand**, check the tie setting and click **Endstand anzeigen** to show cumulative scores without awarding points.

**Schätzen** collects all eight answers in one submission per category. After closing, review the first question and click **Frage 1 von 8 auflösen**. Discuss the projected solution while reviewing the next question. Repeat through question eight. The host sees provisional totals for the whole round. Public totals increase only as each question is revealed. Use **Wertungen → Schätzfrage** to correct individual awards.

The first logarithmic round and each clip begin with an introduction. **Fragen und Abgabe öffnen** starts the timer and shows the questions. Dense ranking (1, 1, 2) is the default. Clear the checkbox for 1, 1, 3. The host browser remembers the tie rule and stores points separately for each category. **Google** and both **Keynes** rounds default to 20, 15, 10, 5 and **Round it goes** to 30, 25, 20, 15, 10. The projector shows the latest turn answer until the next one arrives.

**Pause** follows the Pokémon round. Start **Mystery Shot** or another round manually when ready. The four editable ingredients default to Rosmarin, Gin, Grapefruitsaft and Honig. Each **Keynes** round accepts 0 through 100 inclusive and uses only its own submissions.

**Google** accepts one German word containing the displayed string. Choose the ranking direction before starting. Teams with zero hits share last place in either direction. Enter all hit counts after closing, then calculate before applying manual overrides. Recalculation replaces awards for submitted words.

**Musikquiz** suggests and scores title and artist matches on close. Review both checkboxes per song. The strict checkbox requires known featured artists in the local list in `matching.py`. The text field explains your policy to teams. Mark changes take effect after **Speichern**.

**Compression** uses the three patterns from PDF pages 91, 93 and 95. Show the private reference to champions separately. Teams tap pixels. The default awards one point for each correct pixel beyond ten. Select **Alle richtigen Pixel** before starting to count every correct pixel. The reveal shows each team's correct pixel count and awarded points together. Red crosses mark mismatches. **Clip Quiz** collects the ten answers as one form. Close the form before projecting the answer slides.

## Stop, resume and reset

Stop with Ctrl+C. Restart with the same command and database path to resume. The laptop stores one JSON snapshot per session in SQLite (`quiz.sqlite3` by default). Accepted submissions, configured rounds, timers, team identity, and saved grades survive restart. Unsent form edits live in the browser. Use the same browser profile and laptop address to rejoin. An expired deadline is processed on the next request.

After upgrading, reload any existing **Leinwand** tab once. The updated projector checks for changed scripts and styles automatically. It polls every 0.6 seconds and every 0.25 seconds during active turns. Host and team pages poll about every 1.5 seconds.

**Teams → Neue Sitzung beginnen** archives the current session and starts an empty one. Under **Archiv**, inspect a saved game or select **Als Kopie fortsetzen**. This archives the current game and starts a new copy of the selected snapshot. Timers paused during archiving continue with their remaining time. Older archives use the original deadline. Keep the database private as it includes solutions and team data.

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
- [Open questions and assumptions](QUESTIONS.md) lists the current defaults.
