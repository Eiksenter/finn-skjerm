# Henter Eiksenterets annonser fra FINN og skriver data.js
# Kjøres automatisk av GitHub hver morgen.
import json, re, html, sys, urllib.request, datetime

ORG = "497077304"
KATEGORIER = [
    ("Traktor", "agriculturetractor"),
    ("Maskiner og utstyr", "agriculturetools"),
]
STEDER = {"Hunndalen": "Gjøvik", "Gjøvik": "Gjøvik", "Dokka": "Dokka",
          "Borgenhaugen": "Sarpsborg", "Sarpsborg": "Sarpsborg"}

def hent(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Eiksenteret butikkskjerm)",
        "Accept-Language": "nb-NO,nb;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")

def tekst(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()

def kr(p):
    try:
        return f"{int(float(p)):,} kr".replace(",", " ")
    except Exception:
        return ""

def les_side(side, kat):
    ut = {}
    m = re.search(r'<script[^>]*id="seoStructuredData"[^>]*>(.*?)</script>', side, re.S)
    if m:
        data = json.loads(m.group(1))
        for el in data.get("mainEntity", {}).get("itemListElement", []):
            it = el.get("item", {})
            kode = re.search(r"(\d+)\s*$", it.get("url", ""))
            if not kode:
                continue
            ut[kode.group(1)] = {
                "kat": kat, "tittel": it.get("name", ""), "kode": kode.group(1),
                "pris": kr(it.get("offers", {}).get("price")),
                "bilde": it.get("image", ""), "aar": "", "sted": "", "timer": ""}
    for blokk in side.split("<article")[1:]:
        kode = re.search(r'id="(\d{6,})"', blokk)
        if not kode or kode.group(1) not in ut:
            continue
        a = ut[kode.group(1)]
        h2 = re.search(r"<h2[^>]*>(.*?)</h2>(.*)", blokk, re.S)
        rest = tekst(h2.group(2)) if h2 else tekst(blokk)
        aar = re.match(r"((?:19|20)\d{2})\b", rest)
        if aar:
            a["aar"] = aar.group(1)
        sted = re.search(r"([A-Za-zÆØÅæøå\- ]+?) ∙ Eik Senteret", rest)
        if sted:
            s = sted.group(1).strip().split(" ")[-1]
            a["sted"] = STEDER.get(s, s)
        t = re.search(r"(\d[\d\s]*) timer", rest)
        if t:
            a["timer"] = re.sub(r"\s", " ", t.group(1).strip()) + " timer"
        if not a["pris"]:
            p = re.search(r"(\d[\d\s]*) kr", rest)
            if p:
                a["pris"] = re.sub(r"\s", " ", p.group(1).strip()) + " kr"
    return ut

alle = {}
for kat, sti in KATEGORIER:
    for nr in range(1, 11):
        url = f"https://www.finn.no/mobility/search/b2b/{sti}?orgId={ORG}&page={nr}"
        nye = les_side(hent(url), kat)
        nye = {k: v for k, v in nye.items() if k not in alle}
        if not nye:
            break
        alle.update(nye)

annonser = [a for a in alle.values() if a["bilde"]]
if len(annonser) < 3:
    print("Fant for få annonser – beholder forrige liste.")
    sys.exit(0)

idag = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
with open("data.js", "w", encoding="utf-8") as f:
    f.write("// Annonser fra FINN – Eik Senteret (oppdateres automatisk hver morgen)\n")
    f.write(f'window.OPPDATERT = "{idag}";\n')
    f.write("window.ANNONSER = " + json.dumps(annonser, ensure_ascii=False, indent=0) + ";\n")
print(f"Skrev {len(annonser)} annonser.")
