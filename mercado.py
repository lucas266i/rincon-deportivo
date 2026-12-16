import json, pathlib, datetime as dt, urllib.request, urllib.parse, email.utils, xml.etree.ElementTree as ET
import re
from concurrent.futures import ThreadPoolExecutor
topics={"confirmados":"\"fichaje oficial\" OR \"anunció su fichaje\" OR \"oficializó\" \"refuerzo\" fútbol","negociaciones":"\"negociaciones avanzadas\" OR \"a un paso\" fichaje fútbol","rumores":"\"interesa\" OR \"pretende\" OR \"en la mira\" fichajes fútbol","renovaciones":"\"renovó\" OR \"renovación de contrato\" jugador fútbol","salidas":"\"agente libre\" OR \"rescindió\" OR \"no seguirá\" fútbol club","cesiones":"\"cedido\" OR \"a préstamo\" fichaje fútbol","nacional":"(\"Liga BetPlay\" OR \"fútbol colombiano\" OR \"FPC\") (fichajes OR refuerzos OR salidas)","exterior":"(\"futbolista colombiano\" OR \"delantero colombiano\" OR \"colombianos en el exterior\" OR \"defensa colombiano\") (fichaje OR fichó OR refuerzo OR préstamo OR renovación) -\"Liga BetPlay\"","argentina":"\"mercado de pases\" \"Liga Profesional\" Argentina","brasil":"\"mercado da bola\" Brasileirão","espana":"fichajes LaLiga España","inglaterra":"fichajes \"Premier League\" fútbol","italia":"fichajes \"Serie A\" Italia","alemania":"fichajes Bundesliga Alemania","francia":"fichajes \"Ligue 1\" Francia","mexico":"fichajes \"Liga MX\"","usa":"fichajes MLS fútbol","portugal":"fichajes \"Liga Portugal\" Benfica Porto Sporting"}
topics.update({
'exterior2':'("Luis Díaz" OR "Jhon Durán" OR "James Rodríguez" OR "Daniel Muñoz" OR "Richard Ríos" OR "Luis Suárez colombiano") (fichaje OR renovación OR traspaso OR oferta)',
'exterior3':'("Jhon Arias" OR "Jhon Lucumí" OR "Yáser Asprilla" OR "Davinson Sánchez" OR "Jefferson Lerma" OR "Luis Sinisterra" OR "Santiago Arias") (mercado OR fichaje OR oferta OR cesión)',
'exterior4':'"colombianos en el exterior" (fichajes OR mercado OR futuro OR refuerzo)',
})
patterns={'confirmados':r'oficial|firmó|anunci[oó]|confirm[oó]|present[oó]', 'negociaciones':r'negocia|a un paso|avanzad|cerca de|detalles|acuerdo|ultim[aó]|encaminad', 'rumores':r'inter[eé]s|pretende|mira|sondea|busca|quiere|suena|rumor|apunta|podr[ií]a','cesiones':r'pr[eé]stamo|cedid|cesi[oó]n|prestado','renovaciones':r'renov|renuev|extendió|extensi[oó]n|amplió','salidas':r'salid|baja|despid|libre|no seguir|rescindi|desvincul|deja |ciclo|adiós|se va '}
market=r'fich|traspas|firm[aó]|refuer|reforz|mercado|salid|negocia|renov|contrat|incorpor|cedid|pr[eé]stamo|cesi[oó]n|transfer|oferta|sondea|rumor|inter[eé]s|futuro|pretend|alta[s ]|baja[s ]|llega|vender|venta|volver|retorn|regres|deja |libre|despid|no seguir|se va |reforço|renova|anuncia|acerto|saída'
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
            if not re.search(patterns.get(key,market),name,re.I):continue
            if re.search(r'polític|congresista|elecciones|nba|béisbol|baloncesto|voleibol|nfl|subsidio|vivienda|hipotec|crédito|bancario|financiero|tarjeta de crédito|banco central|tenis |fórmula 1',name,re.I):continue
            if key=='negociaciones' and not re.search(market+'|club|equipo|delantero|jugador|acuerdo',name,re.I):continue
            if key.startswith('exterior') and re.search('femenil|Liga BetPlay|bajas del América para',name,re.I):continue
            if name and not any(r[1].casefold()==name.casefold() for r in rows):
                rows.append([date,name,src,link])
        print(key,len(rows))
        if rows:data[key]=sorted(rows,reverse=True)[:22]
    except Exception as e: print(key,str(e)[:90])
with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(read,topics.items()))
if not data:raise ValueError('Sin noticias')
path.write_text(json.dumps(dict(sorted(data.items())),ensure_ascii=False,indent=1))
