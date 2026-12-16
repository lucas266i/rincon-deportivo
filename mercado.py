import json, pathlib, datetime as dt, urllib.request, urllib.parse, email.utils, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
topics={"confirmados":"\"fichaje oficial\" OR \"anunció su fichaje\" OR \"oficializó\" \"refuerzo\" fútbol","negociaciones":"\"negociaciones avanzadas\" OR \"a un paso\" fichaje fútbol","rumores":"\"interesa\" OR \"pretende\" OR \"en la mira\" fichajes fútbol","renovaciones":"\"renovó\" OR \"renovación de contrato\" jugador fútbol","salidas":"\"agente libre\" OR \"rescindió\" OR \"no seguirá\" fútbol club","cesiones":"\"cedido\" OR \"a préstamo\" fichaje fútbol","nacional":"(\"Liga BetPlay\" OR \"fútbol colombiano\" OR \"FPC\") (fichajes OR refuerzos OR salidas)","exterior":"(\"futbolista colombiano\" OR \"delantero colombiano\" OR \"colombianos en el exterior\" OR \"defensa colombiano\") (fichaje OR fichó OR refuerzo OR préstamo OR renovación) -\"Liga BetPlay\"","argentina":"\"mercado de pases\" \"Liga Profesional\" Argentina","brasil":"\"mercado da bola\" Brasileirão","espana":"fichajes LaLiga España","inglaterra":"fichajes \"Premier League\" fútbol","italia":"fichajes \"Serie A\" Italia","alemania":"fichajes Bundesliga Alemania","francia":"fichajes \"Ligue 1\" Francia","mexico":"fichajes \"Liga MX\"","usa":"fichajes MLS fútbol","portugal":"fichajes \"Liga Portugal\" Benfica Porto Sporting"}
path=pathlib.Path('mercado.json')
data=json.loads(path.read_text()) if path.exists() else {}
def read(item):
    key,q=item
    lang,country,edition=('pt-BR','BR','BR:pt-419') if key=='brasil' else ('es-419','CO','CO:es-419')
    url='https://news.google.com/rss/search?'+urllib.parse.urlencode(dict(q=q+' when:30d',hl=lang,gl=country,ceid=edition))
    try:
        xml=ET.fromstring(urllib.request.urlopen(url,timeout=16).read())
        rows=[]
        for node in xml.findall('./channel/item'):
            name,src,link,date=[node.findtext(f,'') for f in ('title','source','link','pubDate')]
            if not link.startswith('https://') or not date:continue
            date=email.utils.parsedate_to_datetime(date).astimezone(dt.timezone.utc).isoformat()
            name=name.removesuffix(' - '+src).strip()
            if name and not any(r[1].casefold()==name.casefold() for r in rows):
                rows.append([date,name,src,link])
        print(key,len(rows))
        if rows:data[key]=sorted(rows,reverse=True)[:18]
    except Exception as e: print(key,str(e)[:90])
with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(read,topics.items()))
if not data:raise ValueError('Sin noticias')
path.write_text(json.dumps(dict(sorted(data.items())),ensure_ascii=False,indent=1))
