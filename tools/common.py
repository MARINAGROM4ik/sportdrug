import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
FIELDS = 'id city_id city region name address category sports lat lon website status source checked note'.split()
GYM = 'Тренажёрный зал'
REGISTER = 'https://www.minsport.gov.ru/activity/government-regulation/vserossijskij-reestr-obektov-sporta/'
def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))
def save_json(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
def norm(s):
    return ' '.join(s.casefold().replace('ё','е').split())
def ident(*parts):
    return hashlib.sha256('|'.join(map(norm,parts)).encode()).hexdigest()[:20]
def write_csv(path, rows, fields=FIELDS):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))
def site_row(c,name,address,sports,source,status,date,note='',website=''):
    return dict(id=ident(c['id'],name,address),city_id=c['id'],city=c['name'],region=c['region'],name=name,address=address,
                category=GYM if GYM in sports else sports[0],sports='|'.join(sports),lat='',lon='',website=website,
                status=status,source=source,checked=date,note=note)
