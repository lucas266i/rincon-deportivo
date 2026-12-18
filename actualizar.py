from bs4 import BeautifulSoup
import urllib.request as net, json, datetime as dt, pathlib, re
url='https://dailysports.net/stat/football/transfers/'
doc=BeautifulSoup(net.urlopen(net.Request(url,headers={'User-Agent':'RinconDeportivo/1.0 (+https://lucas266i.github.io/rincon-deportivo/)'}),timeout=30).read().decode('utf-8'),'html.parser')
def label(cell):
    img=cell.find('img',alt=True)
    if img and img['alt'].strip() and img['alt'].lower() not in ('image','logo','player','team'):
        return img['alt'].strip()
    return next(cell.stripped_strings,'—')
def country(cell):
    # Only explicit country labels, never infer nationality from club.
    for el in cell.select('[data-country], [class*="country"], img[alt]'):
        v=el.get('data-country') or (el.get('alt') if el.name=='img' else el.get_text(' ',strip=True))
        if v and ('country' in ' '.join(el.get('class',[])).lower() or el.has_attr('data-country') or 'flag' in str(el.get('src','')).lower()):
            return v.strip()
    return ''
def fee(cell):
    v=cell.get_text(' ',strip=True)
    return v if re.search(r'[€$£]|\b(?:EUR|USD|GBP)\b',v,re.I) and re.search(r'\d',v) else ''
def normalize_club(value):
    import unicodedata
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD', value.casefold()) if not unicodedata.combining(c)).split())

def club_index():
    index = {}
    catalog = pathlib.Path(__file__).with_name('clubes_mundiales.json')
    if not catalog.exists():
        return index
    data = json.loads(catalog.read_text(encoding='utf-8'))
    entries = [(c, l.get('country', '')) for l in data.get('leagues', []) for c in l.get('clubs', [])]
    entries += [(c, c.get('country', '')) for c in data.get('clubReferences', [])]
    for club, nation in entries:
        if not nation: continue
        for alias in [club.get('name', '')] + club.get('aliases', []):
            if alias: index.setdefault(normalize_club(alias), set()).add(nation)
    return {key: next(iter(values)) for key, values in index.items() if len(values) == 1}

clubs = club_index()
def enrich(row):
    row = (list(row) + [''] * 9)[:9]
    for club_col, country_col in ((2, 6), (3, 7)):
        if not row[country_col].strip():
            row[country_col] = clubs.get(normalize_club(row[club_col]), '')
    return row

rows=[]
for tr in doc.select('tr'):
    cells=tr.select('td')
    if len(cells)<5: continue
    try: date=dt.datetime.strptime(cells[0].get_text(strip=True),'%d.%m.%Y').date()
    except ValueError: continue
    name,origin,target=map(label,[cells[1],cells[2],cells[4]])
    kind=cells[3].get_text(' ',strip=True)
    if date>dt.datetime.now(dt.timezone.utc).date() or name=='—' or target.lower() in ('without club','—','free agent') or origin==target: continue
    rows.append([date.isoformat(),name,origin,target,kind,country(cells[1]),country(cells[2]),country(cells[4]),fee(cells[5]) if len(cells)>5 else ""])
print('Filas válidas',len(rows), 'tablas',len(doc.select('table')), 'ejemplo',rows[:2])
if len(rows)<5: raise ValueError('Fuente incompleta, se conserva la última lista')
path=pathlib.Path('fichajes.json')
old=json.loads(path.read_text(encoding='utf-8'))['rows'] if path.exists() else []
seen=set()
output=[]
for r in sorted(rows+old,key=lambda row:row[0],reverse=True):
    key=tuple(x.casefold() for x in r[1:4])
    if key in seen: continue
    seen.add(key)
    output.append(enrich(r))
if output[:50]!=old or not path.exists():
    path.write_text(json.dumps(dict(rows=output[:50]),ensure_ascii=False,indent=1), encoding='utf-8')
