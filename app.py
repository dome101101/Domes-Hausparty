import os, random
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# ------------- Weighted Task Pools -------------
# Each entry is (text_template, meta, weight)
# meta supports: min, max (for {n}); force ("EX"/"SHOT")

OWN_DRINK = [
    ("Trink {n} Schluck", {"min": 1, "max": 5}, 12),
    ("Trink {n} Schluck mit der linken Hand", {"min": 1, "max": 3}, 8),
    ("Trink {n} Schluck im Stehen", {"min": 1, "max": 3}, 8),
    ("Trink 1 Schluck mit geschlossenen Augen", {"min": 1, "max": 1}, 6),
    ("Trink 3 Schluck ohne zu reden (wer redet, trinkt +1)", {"min": 3, "max": 3}, 6),
    ("Trink so viele Schlucke wie dein Vorname Buchstaben hat (max 6)", {"min": 3, "max": 6}, 4),
    ("Nimm einen Shot", {"min": 1, "max": 1, "force": "SHOT"}, 4),
    # Rare EX
    ("Ex' dein Glas!", {"min": 1, "max": 1, "force": "EX"}, 1),
]

GIVE_DRINK = [
    ("Verteile {n} Schluck", {"min": 1, "max": 5}, 12),
    ("Verteile {n} Schluck an die Person links von dir", {"min": 1, "max": 3}, 7),
    ("Verteile {n} Schluck an die Person rechts von dir", {"min": 1, "max": 3}, 7),
    ("Verteile {n} Schluck an jemanden, der gerade auf Toilette war", {"min": 1, "max": 3}, 5),
    ("Verteile {n} Schluck an den, der am lautesten 'Prost' sagt", {"min": 2, "max": 4}, 6),
    ("Verteile einen Shot", {"min": 1, "max": 1, "force": "SHOT"}, 4),
]

EXTRAS = [
    ("Wasserfall! Alle trinken – du startest.", {}, 5),
    ("Rule Master: Erfinde eine Regel (gilt bis zum nächsten Rule Master).", {}, 4),
    ("Kategorie-Game: Nenne eine Kategorie. Wer stockt, trinkt 1.", {}, 5),
    ("Reim-Game: Sage ein Wort. Im Kreis reimen – Patzer trinkt 1.", {}, 5),
    ("Erzähle einen peinlichen Moment – oder trink 3 Schluck.", {}, 6),
    ("Mach 10 Hampelmänner – oder trink 2 Schluck.", {}, 6),
    ("Tanz 15 Sekunden – oder trink 2 Schluck.", {}, 6),
    ("Sing eine Liedzeile – oder trink 2 Schluck.", {}, 6),
    ("Mach dein bestes Tiergeräusch – der schlechteste trinkt 2 Schluck.", {}, 5),
    ("Mach eine Grimasse – der, der lacht, trinkt 2 Schluck.", {}, 5),
    ("Behalt deinen nächsten Schluck 5 Sekunden im Mund, bevor du schluckst.", {}, 5),
    ("Wer zuletzt 'Prost' sagt, trinkt 2 Schluck.", {}, 6),
    ("Alle müssen Daumen hoch machen – der Letzte trinkt 2 Schluck.", {}, 6),
    ("Alle zeigen gleichzeitig auf jemanden – wer die meisten Finger abbekommt, trinkt 2 Schluck.", {}, 6),
    ("Rechts-links-Game: Alle zeigen gleichzeitig rechts oder links – die Minderheit trinkt 2 Schluck.", {}, 6),
    ("Handy-Check: Zeig dein letztes Foto oder trink 2 Schluck.", {}, 5),
    ("Wahrheit oder Pflicht Light: Beantworte eine Frage ehrlich oder trink 2 Schluck.", {}, 6),
    ("🌿 Zieh am Joint – oder trink 2 Schluck.", {}, 4),
    ("Wer gerade raucht, darf 3 Schluck verteilen.", {}, 5),
    ("Rauchpause: Raucher trinken 1 Schluck, Nichtraucher trinken 2.", {}, 5),
    ("Skip: Du darfst die nächste Aufgabe überspringen.", {}, 4),
    ("Boss: Du bestimmst 1 Minute lang, wer trinkt.", {}, 3),
    ("Partner in Crime: Such dir jemanden aus, ihr trinkt immer zusammen.", {}, 4),
    ("Lucky You: Alle außer dir trinken 2 Schluck.", {}, 3),
    ("Switch: Tausch dein Getränk mit jemandem für die nächsten 2 Runden.", {}, 4),
]

def choose_player(players):
    return random.choice(players) if players else None

def weighted_choice(pool):
    total = sum(w for _,_,w in pool)
    r = random.uniform(0, total)
    upto = 0
    for text, meta, w in pool:
        if upto + w >= r:
            return text, meta
        upto += w
    return pool[-1][0], pool[-1][1]

def format_task(text, meta, players, kind):
    if "{n}" in text:
        n = random.randint(meta.get("min", 1), meta.get("max", 1))
        text = text.format(n=n)
    if players:
        actor = choose_player(players)
        if kind == "own":
            prefix = f"{actor}:" if actor else ""
            text = f"{prefix} {text}".strip()
        elif kind == "give":
            giver = actor or "Du"
            text = f"{giver}: {text}"
    return text

@app.route("/")
def index():
    return render_template("index.html")

@app.post("/api/task")
def api_task():
    data = request.get_json(silent=True) or {}
    players = data.get("players", [])
    include_extras = bool(data.get("extras", True))

    kinds = [("own", 10), ("give", 10)]
    if include_extras:
        kinds.append(("extra", 8))
    total = sum(w for _,w in kinds)
    r = random.uniform(0, total)
    upto = 0
    kind = "own"
    for name, w in kinds:
        if upto + w >= r:
            kind = name
            break
        upto += w

    if kind == "own":
        text, meta = weighted_choice(OWN_DRINK)
    elif kind == "give":
        text, meta = weighted_choice(GIVE_DRINK)
    else:
        text, meta = weighted_choice(EXTRAS)

    out = format_task(text, meta, players, kind)
    return jsonify({"instruction": out})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
