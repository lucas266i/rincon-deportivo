import concurrent.futures, urllib.request, urllib.parse, xml.etree.ElementTree as ET, json, re, unicodedata, datetime, email.utils
queries=[('ES','fútbol','es','ES'),('CO','fútbol colombiano','es','CO'),('AR','fútbol argentino','es','AR'),('MX','fútbol mexicano','es','MX'),('BR','futebol','pt','BR'),('GB','football','en','GB'),('IT','calcio','it','IT'),('FR','football','fr','FR'),('DE','Fußball','de','DE'),('US','soccer','en','US'),('PT','futebol','pt','PT'),('ZA','football','en','ZA'),('JP','サッカー','ja','JP'),('AU','football soccer','en','AU')]
now=datetime.datetime.now(datetime.timezone.utc)
def read(q):
    country,term,lang,edition=q
    url='https://news.google.com/rss/search?'+urllib.parse.urlencode({'q':term+' when:2d','hl':lang+'-'+edition,'gl':edition,'ceid':edition+':'+lang})
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'}),timeout=25) as f: root=ET.fromstring(f.read())
        out=[]
        for item in root.findall('./channel/item'):
            title=item.findtext('title',''); link=item.findtext('link',''); source=item.findtext('source',''); date=email.utils.parsedate_to_datetime(item.findtext('pubDate',''))
            if not title or not link.startswith('https://') or not source or not 0 <= (now-date).total_seconds() <= 172800: continue
            if title.endswith(' - '+source): title=title[:-len(source)-3]
            out.append(dict(title=title,url=link,source=source,date=date.isoformat(),country=country))
        return out
    except Exception as e:
        print(country,str(e)); return []
def tokens(t):
    return set(re.findall(r'\w{4,}',unicodedata.normalize('NFKD',t.lower())))
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: items=[x for batch in pool.map(read,queries) for x in batch]
if not items: raise SystemExit('No feeds returned; previous file preserved')
groups=[]
for x in sorted(items,key=lambda x:x['date'],reverse=True):
    t=tokens(x['title'])
    match=next((g for g in groups if t and len(t & g['tokens'])/max(1,len(t | g['tokens']))>=.65),None)
    if match: match['sources'].add(x['source']); continue
    groups.append({'item':x,'tokens':t,'sources':{x['source']}})
for g in groups:
    x=g['item']; age=(now-datetime.datetime.fromisoformat(x['date'])).total_seconds()/3600
    x['mentions']=len(g['sources']); x['score']=round(12*len(g['sources'])+max(0,48-age),2)
ranked=sorted((g['item'] for g in groups),key=lambda x:x['score'],reverse=True)[:100]
with open('virales.json','w',encoding='utf-8') as f: json.dump({'updated':now.isoformat(),'items':ranked},f,ensure_ascii=False,indent=2)
