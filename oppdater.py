"""Oppdater data.json med SSB tabell 03024 (fersk oppdrettslaks).
Kun standardbiblioteket; brukes av eksisterende GitHub Actions update.yml.
"""
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

API = 'https://data.ssb.no/api/v0/no/table/03024/'
OUTPUT = Path(__file__).with_name('data.json')


def request_json(url, payload=None):
    body = json.dumps(payload).encode('utf-8') if payload is not None else None
    headers = {'Accept': 'application/json', 'User-Agent': 'Laksepriser-GitHub-Pages/1.0'}
    if body is not None:
        headers['Content-Type'] = 'application/json'
    with urlopen(Request(url, data=body, headers=headers), timeout=45) as response:
        return json.load(response)


def decode(dataset):
    # JSON-stat2: dimensjonene kan ha ulik rekkefolge. Bruk id og size.
    obj = dataset.get('dataset', dataset)
    ids = obj['id']
    sizes = obj['size']
    dimensions = obj['dimension']
    values = obj['value']
    if not isinstance(values, list):
        raise ValueError('SSB svarte ikke med en verdiliste')
    def position(dim, code):
        idx = dimensions[dim]['category']['index']
        if isinstance(idx, dict):
            return idx[code]
        return idx.index(code)
    def get(codes):
        offset = 0
        for name, size in zip(ids, sizes):
            offset = offset * size + position(name, codes[name])
        return values[offset]
    weeks = list(dimensions['Tid']['category']['index'])
    weeks = sorted((w for w in weeks if re.fullmatch(r'\d{4}U\d{2}', w)))
    records = []
    for week in weeks:
        price = get({'VareGrupper2':'01','ContentsCode':'Kilopris','Tid':week})
        volume = get({'VareGrupper2':'01','ContentsCode':'Vekt','Tid':week})
        if price is None or volume is None:
            continue
        price, volume = float(price), float(volume)
        if not math.isfinite(price) or not math.isfinite(volume) or price <= 0 or volume < 0:
            continue
        records.append({'week':week.replace('U','-W'), 'price':round(price, 2), 'volume':round(volume)})
    if len(records) < 2:
        raise ValueError('SSB ga for faa gyldige uker til aa beregne endring')
    return records


def main():
    metadata = request_json(API)
    timevar = next(v for v in metadata['variables'] if v['code'] == 'Tid')
    weeks = sorted(w for w in timevar['values'] if re.fullmatch(r'\d{4}U\d{2}', w))[-104:]
    if len(weeks) < 2:
        raise ValueError('SSB returnerte ikke nok uker')
    payload = {'query': [
        {'code':'VareGrupper2','selection':{'filter':'item','values':['01']}},
        {'code':'ContentsCode','selection':{'filter':'item','values':['Vekt','Kilopris']}},
        {'code':'Tid','selection':{'filter':'item','values':weeks}}
    ], 'response':{'format':'json-stat2'}}
    records = decode(request_json(API, payload))
    last, prev = records[-1], records[-2]
    pct = lambda a, b: round((a / b - 1) * 100, 1) if b else 0.0
    year, week = map(int, last['week'].split('-W'))
    result = {
        'week':week, 'year':year, 'price':last['price'],
        'change':pct(last['price'],prev['price']),
        'volume':last['volume'], 'volumeChange':pct(last['volume'],prev['volume']),
        'updated':datetime.now(timezone.utc).date().isoformat(),
        'source':'SSB tabell 03024',
        'history':[{'week':r['week'],'price':r['price']} for r in records[-104:]]
    }
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print('SSB oppdatert:',last['week'],last['price'],'NOK/kg')

if __name__ == '__main__':
    main()
