"""Hent siste publiserte uketall fra SalmonPrices og oppdater data.json."""
import json, re, urllib.request
from datetime import date
from pathlib import Path

URL = 'https://www.salmonprices.com/norway.html'
req = urllib.request.Request(URL, headers={'User-Agent':'Mozilla/5.0 (compatible; WeeklySalmonDashboard/1.0)'})
with urllib.request.urlopen(req, timeout=30) as response:
    html = response.read().decode('utf-8', errors='replace')
from html import unescape
text = unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', html, flags=re.S|re.I)))
text = re.sub(r'\s+', ' ', text)

def find(pattern, label):
    m = re.search(pattern, text, re.I)
    if not m:
        raise ValueError('Fant ikke '+label+' på kildesiden. Beholder forrige datafil.')
    return m

def num(s):
    return float(s.replace(',','').replace('−','-'))

m = find(r'Week\s+(\d{1,2})\s*[·,]\s*\d+\s+\w+\s*[–-]\s*\d+\s+\w+\s+(20\d\d)', 'uke/år')
week, year = int(m[1]), int(m[2])
p = find(r'Fresh whole export price\s*[·•]?\s*FOB\s*([\d,.]+)\s*NOK/kg\s*[▼▲]?\s*([+−-]?\d+(?:\.\d+)?)%\s*W/W', 'ferskpris')
v = find(r'Export volume\s*([\d,]+)\s*tonnes\s*[▼▲]?\s*([+−-]?\d+(?:\.\d+)?)%\s*W/W', 'eksportvolum')
path = Path(__file__).with_name('data.json')
old = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
key = f'{year}-W{week:02d}'
history = [x for x in old.get('history',[]) if x.get('week') != key]
history.append({'week':key,'price':num(p[1])})
history.sort(key=lambda x:x['week'])
new = {'week':week,'year':year,'price':num(p[1]),'change':num(p[2]),'volume':int(v[1].replace(',','')),'volumeChange':num(v[2]),'updated':date.today().isoformat(),'history':history[-260:]}
path.write_text(json.dumps(new,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Oppdatert', key)
