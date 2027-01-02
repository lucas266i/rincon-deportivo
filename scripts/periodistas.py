"""Preselección diaria. No publica fichas ni atribuye ligas automáticamente."""
import datetime, html, json, pathlib, re, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent":"Balonexia/1.0 (public football author directory)"})
    with urllib.request.urlopen(req,timeout=9) as r:
        return r.read(3000000).decode("utf8","replace")

def norm(s):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD',s.lower()))

def links(page):
    return re.findall(r'''href=["']([^"']+)["']''',page)

def scan():
    page = pathlib.Path("index.html").read_text(encoding="utf8")
    data = json.JSONDecoder().raw_decode(page.split("const journalists=")[1])[0]
    known = {norm(j["n"]) for j in data}
    ids = {(j["links"].get("X / Twitter") or "").split("?")[0].rstrip("/").split("/")[-1].lower() for j in data}
    today = datetime.date.today()
    ok = total = new = 0
    queue_path = pathlib.Path("data/candidatos-periodistas.json")
    previous = json.loads(queue_path.read_text(encoding="utf8")) if queue_path.exists() else []
    queue = {x["autor"]: x for x in previous if norm(x["nombre"]) not in known and x["posible_X"].rstrip("/").split("/")[-1].lower() not in ids}
    pending_ids = {x["posible_X"].rstrip("/").split("/")[-1].lower() for x in queue.values()}
    def safe_get(url):
        try: return url, get(url)
        except OSError: return url, ""
    for site in ["www.teamtalk.com","www.football365.com","www.planetfootball.com","www.football-espana.net","football-italia.net","www.caughtoffside.com","www.empireofthekop.com"]:
        base = "https://"+site+"/"
        try:
            urls = sorted({urljoin(base,x) for x in links(get(base)) if re.fullmatch(re.escape(base)+r"author/[\w-]+/?",urljoin(base,x))})
            if not urls: continue
            ok += 1
            start = (today.toordinal()*8)%len(urls)
            with ThreadPoolExecutor(max_workers=5) as pool:
                batch = list(pool.map(safe_get, (urls[start:]+urls[:start])[:8]))
            for url, s in batch:
                if not s or url in queue: continue
                total += 1
                h = re.search(r"<h1[^>]*>\s*([^<>]{4,75})</h1>",s)
                if not h: continue
                name = html.unescape(h[1]).strip()
                if norm(name) in known or len(name.split())<2: continue
                candidates = set()
                for x in links(s[h.start():h.end()+6000]):
                    m = re.fullmatch(r"https://(?:www\.)?(?:x|twitter)\.com/([a-zA-Z0-9_]{2,15})/?",x)
                    if m and m[1].lower() not in ids and m[1].lower() not in pending_ids and norm(m[1]) not in norm(site) and m[1].lower() not in ("share","intent","home"): candidates.add(x)
                if len(candidates)!=1: continue
                profile = candidates.pop()
                known.add(norm(name))
                ids.add(profile.rstrip("/").split("/")[-1].lower())
                new += 1
                record = dict(fecha=str(today),nombre=name,autor=url,posible_X=profile,estado="pendiente de verificar identidad y liga")
                queue[url] = record
                pending_ids.add(profile.rstrip("/").split("/")[-1].lower())
                print(json.dumps(record,ensure_ascii=False))
        except Exception as e: print(site,type(e).__name__)
    print(f"Medios con directorio: {ok}. Perfiles consultados: {total}. Candidatos: {new}")
    if not total and not queue: raise SystemExit("No se obtuvieron perfiles")
    queue_path.parent.mkdir(exist_ok=True)
    queue_path.write_text(json.dumps(sorted(queue.values(), key=lambda q: (q["fecha"], q["autor"])),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(f"Cola de candidatos pendientes: {len(queue)}")
if __name__ == "__main__": scan()
