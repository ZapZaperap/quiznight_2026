"""Private question sheet, in presentation order. Values are in the displayed units."""

ESTIMATES = [
    ("Wie viel Prozent des weltweiten Stromverbrauchs entfielen 2024 auf Rechenzentren?", "Prozent", "1.5"),
    ("Welchen Anteil am weltweiten Anstieg des Strombedarfs im Jahr 2025 deckte der Zuwachs bei der Solarstromerzeugung?", "Prozent", "75"),
    ("Wie groß kann der Durchmesser der Kreisbewegung sein, die die Spitze des Eiffelturms an einem sonnigen Tag beschreibt?", "cm", "15"),
    ("Wie groß ist die Gesamtmasse der künstlichen Objekte, die derzeit die Erde umkreisen?", "Tonnen", "17000"),
    ("Wie viele Beine hatte das bislang beinreichste wissenschaftlich dokumentierte Tier?", "Beine", "1306"),
    ("Wie viel Prozent der weltweiten Säugetierbiomasse entfallen auf wild lebende Säugetiere?", "Prozent", "4"),
    ("Wie viel Prozent der DB-Fernzüge waren 2024 pünktlich (weniger als sechs Minuten Verspätung)?", "Prozent", "62.5"),
    ("Wie viel Prozent der ganzen Zahlen von 1 bis 999.999 enthalten mindestens einmal die Ziffer 7?", "Prozent", "46.86"),
    ("Wie viele Ameisen leben schätzungsweise gleichzeitig auf der Erde?", "Ameisen", "20000000000000000"),
    ("Wie viele ungekochte Reiskörner enthält ein Kilogramm Reis ungefähr?", "Reiskörner", "40000"),
    ("Wie viele verschiedene Konstruktionen lassen sich aus sechs identischen LEGO-2×4-Steinen zusammensetzen?", "Konstruktionen", "915103765"),
    ("Wie viele Bakterien befinden sich schätzungsweise im und auf dem Körper eines durchschnittlichen Erwachsenen?", "Bakterien", "38000000000000"),
    ("Wie viele Terabyte an digitalen Daten werden weltweit schätzungsweise pro Tag erzeugt?", "Terabyte", "402740000"),
    ("Wie viele Bäume gibt es auf der Erde?", "Bäume", "3040000000000"),
    ("Wie viele Kinder wurden 2023 weltweit durchschnittlich pro Tag geboren?", "Kinder", "362000"),
    ("Wie viele Parameter hat GPT-3 (OpenAI, 2020)?", "Parameter", "175000000000"),
]

LOG_LABELS = [
    "20 Billiarden", "40.000", "915.103.765", "38 Billionen",
    "402,74 Millionen Terabyte", "3,04 Billionen", "ca. 362.000 Kinder", "175 Milliarden",
]
EXPLANATIONS = {
    7: "468.559 von 999.999 Zahlen enthalten eine 7 – fast jede zweite Zahl.",
    14: "132.110.264 Geburten im Jahr 2023 geteilt durch 365 ergeben rund 361.946 pro Tag.",
}
INGREDIENTS = ["Rosmarin", "Gin", "Grapefruitsaft", "Honig"]
POINTS = {"google": [20, 15, 10, 5], "turn": [30, 25, 20, 15, 10],
          "estimate": [5, 3, 2, 1], "keynes": [20, 15, 10, 5]}

HISTORY = [
    "Der Eiffelturm wird eröffnet.", "Die Titanic sinkt.",
    "Der Amerikanische Bürgerkrieg endet.",
    "Frauen erhalten in Neuseeland das Wahlrecht bei Parlamentswahlen.",
    "Der Suezkanal wird eröffnet.", "Roald Amundsen erreicht als Erster den Südpol.",
    "Die erste Londoner U-Bahn nimmt den Betrieb auf.",
    "Die ersten Olympischen Spiele der Neuzeit finden in Athen statt.",
    "Das Deutsche Kaiserreich wird gegründet.",
    "Die Freiheitsstatue in New York wird eingeweiht.",
]
CITIES = ["Berlin", "Madrid", "Tokio", "Rom", "San Francisco", "Toronto",
          "Peking", "Chicago", "Lissabon", "New York", "Seoul"]
PATTERNS = [
    ["10101", "11011", "00100", "10111", "01010"],
    ["10001", "01010", "01100", "01110", "11011"],
    ["110011", "011010", "101101", "011110", "100001", "001100"],
]
CLIP = [
    ("Was steht auf dem Post-it unter dem Jigsaw-Bild in der Bürokabine?", "A-hole"),
    ("Wie heißt die Frau am Telefon?", "Janine"),
    ("Wie viele Pop-ups erscheinen auf dem Bildschirm?", "517"),
    ("Welche Farben haben die Pins auf der Computermaus?", "Rot, Blau, Weiß, Grün und Gelb"),
    ("Wie alt wird der Kollege, der Geburtstag feiert?", "43"),
    ("Welches Motiv ist auf der Krawatte des Kollegen, der den Kuchen trotzdem isst?", "Eine Wassermelone"),
    ("Wie viele Personen warten im Fahrstuhl?", "5"),
    ("Wie viele Bilder hängen im Flur vor dem Fahrstuhl?", "3"),
    ("Welches ist das höchste Stockwerk, das im Aufzug angezeigt wird?", "15"),
    ("Welche drei elektronischen Geräte liegen auf dem Tisch im Konferenzraum?", "Fernbedienung, Tastatur und Maus"),
]
# Numeric clip keys use digit strings. List entries group equivalent names for one item.
CLIP_ALIASES = {
    "A-hole": ["asshole"],
    "Janine": ["Jeanine"],
    "Eine Wassermelone": ["Wassermelone", "Wasser Melone", "Watermelon"],
}
CLIP_LISTS = {
    "Rot, Blau, Weiß, Grün und Gelb": [
        ["Rot", "Red"], ["Blau", "Blue"], ["Weiß", "White"], ["Grün", "Green"], ["Gelb", "Yellow"],
    ],
    "Fernbedienung, Tastatur und Maus": [
        ["Fernbedienung", "Remote Control", "Remote"],
        ["Tastatur", "Keyboard"], ["Maus", "Computermaus", "Computer Mouse", "Mouse"],
    ],
}
MEDLEYS = [
    [
        ("All of Me", "John Legend"), ("Someone Like You", "Adele"),
        ("Father and Son", "Cat Stevens"), ("Rehab", "Amy Winehouse"),
        ("Feel", "Robbie Williams"), ("Gangsta’s Paradise", "Coolio"),
        ("We Will Rock You", "Queen"), ("Love the Way You Lie", "Eminem"),
        ("Hurra die Welt geht unter", "K.I.Z"), ("Jesus of Suburbia", "Green Day"),
    ], [
        ("Dancing Queen", "ABBA"), ("Hips Don’t Lie", "Shakira"),
        ("Haus am See", "Peter Fox"), ("Aufstehn", "Seeed"),
        ("Running Up That Hill", "Kate Bush"), ("Highway to Hell", "AC/DC"),
        ("Numb", "Linkin Park"), ("Toxicity", "System of a Down"),
        ("Wenn du tanzt", "Von Wegen Lisbeth"), ("Denkmal", "Wir sind Helden"),
    ], [
        ("I Feel Good", "James Brown"), ("Mambo No. 5", "Lou Bega"),
        ("Blinding Lights", "The Weeknd"), ("Holding Out for a Hero", "Bonnie Tyler"),
        ("Toxic", "Britney Spears"), ("Paint It Black", "The Rolling Stones"),
        ("Beat It", "Michael Jackson"), ("Shake It Off", "Taylor Swift"),
        ("Summer of ’69", "Bryan Adams"), ("Schrei nach Liebe", "Die Ärzte"),
    ],
]


def questions():
    for offset, mode in [(0, "Linear"), (8, "Log")]:
        title = f"Schätzen · {mode}"
        parts = []
        for i, (prompt, unit, solution) in enumerate(ESTIMATES[offset:offset+8]):
            parts.append(dict(kind="estimate", title=f"{title} {i+1}/8", prompt=prompt, unit=unit,
                              solution=solution, log=bool(offset), original=LOG_LABELS[i] if offset else None,
                              explanation=EXPLANATIONS.get(offset+i)))
        yield dict(kind="estimate", title=title, prompt="Acht Schätzfragen", log=bool(offset), parts=parts)
    yield dict(kind="order", title="Ordnen · Geschichte", items=HISTORY,
               prompt="Ältestes Ereignis zuerst", solution=[6, 2, 4, 8, 9, 0, 3, 7, 5, 1])
    yield dict(kind="order", title="Ordnen · Städte", items=CITIES,
               prompt="Von Süden nach Norden", solution=[2, 10, 4, 8, 6, 1, 9, 7, 3, 5, 0])
    for topic in ["Wein", "Spende", "Wahrheit"]:
        yield dict(kind="google", title=f"Google · {topic}", prompt=topic)
    for topic in ["Afrikanische Staaten", "Pokémon der ersten Generation"]:
        yield dict(kind="turn", title=f"Round it goes · {topic}", prompt=topic)
    yield dict(kind="pause", title="Pause", prompt="Zeit für eine kleine Pause.")
    yield dict(kind="shot", title="Mystery Shot", prompt="Welche Zutaten schmeckt ihr heraus?")
    for index in (1, 2):
        yield dict(kind="keynes", title=f"Keynes’ Beauty Contest · {index}/2",
                   prompt="Welche Zahl liegt am nächsten an zwei Dritteln des Durchschnitts?",
                   policy="Wählt eine Zahl von 0 bis 100. Beide Grenzen sind erlaubt.")
    for index, rows in enumerate(PATTERNS, 1):
        yield dict(kind="grid", title=f"Compression · {index}/3", prompt="Rekonstruiert das Muster.",
                   width=len(rows[0]), height=len(rows), solution=[list(map(int, row)) for row in rows])
    yield dict(kind="clip", title="Clip Quiz", prompt="Was habt ihr im Clip gesehen?",
               fields=[q for q, _ in CLIP], solution=[a for _, a in CLIP])
    for index, songs in enumerate(MEDLEYS, 1):
        yield dict(kind="music", title=f"Musikquiz · {index}/3", prompt="Erkennt ihr die Songs?",
                   fields=[f"{n}. {key}" for n in range(1, len(songs)+1) for key in ("Titel", "Interpret")],
                   solution=[field for song in songs for field in song])
    yield dict(kind="manual", title="Freie Punkte", prompt="Sonderwertung")
    yield dict(kind="turn", title="Round it goes · Deutsche Meeresinseln", prompt="Deutsche Meeresinseln")
    yield dict(kind="final", title="Endstand", prompt="Endstand")


QUESTIONS = list(questions())
