"""Local answer suggestions. The host can always change the proposed match."""

import csv
import re
import unicodedata
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
LISTS = {
    "Afrikanische Staaten": ("afrikanische_staaten_de_en.csv", (0, 1, 2)),
    "Pokémon der ersten Generation": ("pokemon_generation_1_de_en.csv", (1, 2)),
    "Deutsche Meeresinseln": ("deutsche_meeresinseln_quiz.csv", (0, 3)),
}


def normalized(value):
    value = value.casefold().replace("♀", "weiblich").replace("♂", "männlich")
    value = value.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    return "".join(c for c in unicodedata.normalize("NFKD", value) if c.isalnum())


@lru_cache
def choices(topic):
    if topic not in LISTS:
        return {}
    filename, columns = LISTS[topic]
    with (ASSETS / filename).open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter=";")
        next(rows)
        entries = {}
        for row in rows:
            if not row:
                continue
            name = row[columns[0]].strip()
            if name in ("Nidoran♀", "Nidoran♂"):
                name = "Nidoran"
            variants = entries.setdefault(name, [name])
            for column in columns:
                for alias in row[column].split(";"):
                    alias = alias.strip()
                    if alias and alias not in variants:
                        variants.append(alias)
        return entries


@lru_cache
def normalized_choices(topic):
    return {name: {normalized(v) for v in variants}
            for name, variants in choices(topic).items()}


def similarity(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


@lru_cache(maxsize=512)
def suggest(topic, value):
    query = normalized(value)
    if not query:
        return None
    entries = normalized_choices(topic)
    for name, aliases in entries.items():
        if query in aliases:
            return name
    best, score = None, 0
    for name, aliases in entries.items():
        ratio = max(similarity(query, alias) for alias in aliases)
        if ratio > score:
            best, score = name, ratio
    return best if score >= 0.65 else None


def accepted_names(r):
    topic = r["question"]["prompt"]
    names = []
    for h in r["history"]:
        if h["accepted"]:
            name = h.get("canonical") or suggest(topic, h["entry"]) or h["entry"]
            names.append("Nidoran" if name in ("Nidoran♀", "Nidoran♂") else name)
    return names


ALTERNATIVES = {
    "I Feel Good": ["I Got You", "I Got You (I Feel Good)"],
    "Mambo No. 5": ["Mambo Number Five", "Mambo No Five", "Mambo 5"],
    "Summer of ’69": ["Summer of 1969"],
    "Aufstehn": ["Aufstehen"],
    "Eminem": ["Marshall Mathers"],
    "The Weeknd": ["The Weekend"],
}
FEATURES = {
    "Hips Don’t Lie": "Wyclef Jean", "Love the Way You Lie": "Rihanna",
    "Gangsta’s Paradise": "L.V.", "Hurra die Welt geht unter": "Henning May",
    "Aufstehn": "CeeLo Green",
}
SEPARATOR = re.compile(r"(?:\s+|[(\[])(?:feat(?:uring)?\.?|ft\.?|with|und|and|x)\s+|[,&;+]", re.I)


def music_match(answer, reference):
    actual = normalized(answer)
    if not actual:
        return False
    for variant in [reference, *ALTERNATIVES.get(reference, [])]:
        expected = normalized(variant)
        if actual == expected:
            return True
        if min(len(actual), len(expected)) >= 5 and similarity(actual, expected) >= 0.8:
            return True
    return False


def artist_match(answer, title, reference, strict):
    if music_match(answer, reference) and not (strict and title in FEATURES):
        return True
    expected = SEPARATOR.split(reference)
    if title in FEATURES:
        expected.append(FEATURES[title])
    artists = SEPARATOR.split(answer)
    if strict:
        return all(any(music_match(a, name) for a in artists) for name in expected)
    return any(music_match(a, expected[0]) for a in artists)


def music_marks(question, answers):
    marks = []
    solution = question["solution"]
    for i in range(0, len(solution), 2):
        title, artist = solution[i:i+2]
        marks.append(music_match(answers[i], title))
        marks.append(artist_match(answers[i+1], title, artist, question.get("strict", False)))
    return marks
