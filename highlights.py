import json, re, urllib.request, datetime, xml.etree.ElementTree as ET
from pathlib import Path

# IDs permanentes de los canales oficiales: no depende del HTML de YouTube.
channels = [
    ("Premier League", "UCG5qGWdu8nIRZqJ_GgDwQ-w"),
    ("LaLiga", "UCTv-XvfzLX3i4IGWAm4sbmA"),
    ("Serie A", "UCBJeMCIeLQos7wacox4hmLQ"),
    ("Bundesliga", "UC6UL29enLNe4mqwTfAyeNuw"),
    ("Ligue 1", "UCQsH5XtIc9hONE1BQjucM0g"),
]
ns = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
pattern = re.compile(r"highlights?|résumés?|res[uú]menes?|resumen|zusammenfassung|sintesi|all goals|every goal|todos los goles|tous les buts|goal collection|goals of the matchweek", re.I)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return response.read()

path = Path("highlights.json")
old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
out = dict(old.get("leagues", {}))
for league, channel_id in channels:
    try:
        root = ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id=" + channel_id))
        fresh = []
        for e in root.findall("a:entry", ns):
            title = e.findtext("a:title", default="", namespaces=ns)
            vid = e.findtext("yt:videoId", default="", namespaces=ns)
            if pattern.search(title) and re.fullmatch(r"[\w-]{11}", vid):
                fresh.append({"id": vid, "title": title, "published": e.findtext("a:published", default="", namespaces=ns)})
        if fresh:
            # Conserva los resúmenes anteriores si el feed trae pocos nuevos.
            merged = {v["id"]: v for v in out.get(league, [])}
            for v in fresh:
                merged[v["id"]] = v
            out[league] = sorted(merged.values(), key=lambda v: v.get("published") or "", reverse=True)[:8]
        print(league, len(fresh))
    except Exception as exc:
        print(league, "Se conservan los vídeos anteriores:", exc)

if out and out != old.get("leagues", {}):
    path.write_text(json.dumps({"updated": datetime.datetime.now(datetime.timezone.utc).isoformat(), "leagues": out}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
else:
    print("Sin cambios; se conserva la última actualización válida.")
