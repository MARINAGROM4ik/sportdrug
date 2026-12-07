"""Rebuild all mobile shards and review exports from catalog.csv."""
from datetime import date
from collections import Counter, defaultdict
from urllib.parse import urlparse
import tempfile
import shutil
from common import *

def build():
    cities=read_json(DATA/'cities.json')
    byid={c['id']:c for c in cities}
    groups=defaultdict(list); seen=set(); branches=set()
    allrows=[]; reports=[]
    allowed={'operator','institution','listed','municipal','registry','closed','review'}
    for n,r in enumerate(read_csv(ROOT/'catalog.csv'),2):
        c=byid.get(r['city_id'])
        if not c or r['region']!=c['region'] or r['city']!=c['name'] or r['status'] not in allowed:
            raise ValueError(f'Строка {n}: проверьте город, регион и статус.')
        if r['status'] in {'closed','review'}: continue
        if not r['id']:r['id']=ident(c['id'],r['name'],r['address'])
        key=tuple(norm(r[k]) for k in ('city_id','name','address'))
        if key in branches or r['id'] in seen:raise ValueError(f'Повтор в строке {n}')
        branches.add(key);seen.add(r['id'])
        sports=[v.strip() for v in r['sports'].split('|') if v.strip()]
        if not sports or not r['name'].strip() or not r['address'].strip() or r['category'] not in sports:
            raise ValueError(f'Строка {n}: проверьте название, адрес и спорт.')
        for link in (r['source'],r['website'] or r['source']):
            if urlparse(link).scheme not in {'http','https'} or not urlparse(link).hostname:raise ValueError(f'Некорректный URL, строка {n}')
        date.fromisoformat(r['checked'])
        r['lat']=float(r['lat']) if r['lat'] else None;r['lon']=float(r['lon']) if r['lon'] else None
        if (r['lat'] is None)!=(r['lon'] is None) or r['lat'] is not None and not (-90<=r['lat']<=90 and -180<=r['lon']<=180):raise ValueError(f'Координаты, строка {n}')
        r['sports']=sports
        allrows.append(r);groups[c['id']].append(r)
    if not allrows:raise ValueError('Пустой каталог')
    compact=[]; duplicate=Counter((norm(c['name']),c['region_id']) for c in cities)
    with tempfile.TemporaryDirectory(dir=DATA) as td:
        stage=Path(td); folder=stage/'places'; folder.mkdir()
        for c in cities:
            group=groups.get(c['id'],[])
            label=c['name']; district=''
            if duplicate[norm(label),c['region_id']]>1:district=(c['district'] or c['type'])+' · '+c['id']
            compact.append([c['id'],label,c['region_id'],district,len(group)])
            gyms=sum(GYM in r['sports'] for r in group)
            register=sum(r['status']=='registry' for r in group)
            reports.append(dict(city_id=c['id'],city=label,region=c['region'],places=len(group),gyms=gyms,other=len(group)-gyms,registry=register,other_sources=len(group)-register,coverage='частично' if group else 'не обработан'))
            if not group:continue
            group.sort(key=lambda r:(r['status']=='registry',norm(r['name']),norm(r['address'])))
            save_json(folder/(c['id']+'.json'),[{k:r[k] for k in ('id','name','address','sports','status','source','website','note','checked')} for r in group])
        save_json(stage/'city-index.json',compact)
        save_json(stage/'gyms.json',[r for r in allrows if GYM in r['sports']])
        save_json(stage/'sports_places.json',[r for r in allrows if GYM not in r['sports']])
        write_csv(stage/'coverage.csv',reports,tuple(reports[0]))
        # All rows were validated before replacing generated files.
        for f in folder.iterdir():
            dst=DATA/'places'/f.name;dst.parent.mkdir(exist_ok=True);f.replace(dst)
        for f in (DATA/'places').glob('*.json'):
            if f.stem not in groups:f.unlink()
        for f in stage.iterdir():
            if f.is_file():f.replace(DATA/f.name)
    write_csv(ROOT/'surgut.csv',[dict(r,sports='|'.join(r['sports'])) for r in allrows if r['city_id']=='8600001000000'])
    print(f'{len(allrows)} places in {len(groups)} settlements')
if __name__=='__main__':build()
