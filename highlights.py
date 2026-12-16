import json, re, urllib.request, datetime, xml.etree.ElementTree as ET
from pathlib import Path
channels = [
 ("Premier League","premierleague"), ("LaLiga","LaLiga"),
 ("Serie A","seriea"), ("Bundesliga","bundesliga"), ("Ligue 1","Ligue1")]
ns={"a":"http://www.w3.org/2005/Atom","yt":"http://www.youtube.com/xml/schemas/2015"}
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=25) as response:
        return response.read()
path=Path("highlights.json")
old=json.loads(path.read_text()) if path.exists() else {}
out=dict(old.get("leagues",{}))
for league,handle in channels:
    try:
        html=get("https://www.youtube.com/@"+handle).decode("utf-8")
        match=re.search(r'<meta[^>]+itemprop="channelId"[^>]+content="(UC[\w-]{22})"',html)
        if not match:
            match=re.search(r'"externalId":"(UC[\w-]{22})"',html)
        if not match:
            raise ValueError("Canal no identificado")
        root=ET.fromstring(get("https://www.youtube.com/feeds/videos.xml?channel_id="+match[1]))
        items=[]
        for e in root.findall("a:entry",ns):
            title=e.findtext("a:title",default="",namespaces=ns)
            vid=e.findtext("yt:videoId",default="",namespaces=ns)
            if re.search(r"highlights?|résumé|resumen|zusammenfassung|extended highlights|all goals|tous les buts",title,re.I) and re.fullmatch(r"[\w-]{11}",vid):
                items.append({"id":vid,"title":title,"published":e.findtext("a:published",namespaces=ns)})
        if items:
            out[league]=items[:8]
        print(league,len(items))
    except Exception as exc:
        print(league,exc)
if out:
    path.write_text(json.dumps({"updated":datetime.datetime.now(datetime.timezone.utc).isoformat(),"leagues":out},ensure_ascii=False,indent=2))
