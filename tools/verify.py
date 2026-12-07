"""Cross-check every mobile shard, export and coverage row after a build."""
from collections import Counter
from common import *

def verify():
    cities={c['id']:c for c in read_json(DATA/'cities.json')}
    index={c[0]:c for c in read_json(DATA/'city-index.json')}
    coverage={c['city_id']:c for c in read_csv(DATA/'coverage.csv')}
    assert cities.keys()==index.keys()==coverage.keys()
    rows=[r for r in read_csv(ROOT/'catalog.csv') if r['status'] not in {'review','closed'}]
    for r in rows:
        if not r['id']:r['id']=ident(r['city_id'],r['name'],r['address'])
    counts=Counter(r['city_id'] for r in rows)
    folders={p.stem:p for p in (DATA/'places').glob('*.json')}
    assert counts.keys()==folders.keys()
    published={}
    for city,definition in index.items():
        assert counts[city]==definition[4]==int(coverage[city]['places'])
        for r in read_json(folders[city]) if city in folders else []:
            assert r['id'] not in published
            published[r['id']]=(city,r)
    full=read_json(DATA/'gyms.json')+read_json(DATA/'sports_places.json')
    assert len(full)==len(rows)==len(published)
    assert {r['id'] for r in full}==set(published)
    app=(ROOT/'index.html').read_text()
    for r in rows:
        cid,m=published[r['id']]
        assert r['city_id']==cid and cities[cid]['name']==r['city']
        assert all(m[k]==r[k] for k in ('address','name','source','checked','status','note','website'))
        assert r['sports'].split('|')==m['sports']
        assert all("'"+sport+"'" in app for sport in m['sports']),m['sports']
    authors={i['url'] for i in read_json(DATA/'sources.json')}
    assert {r['source'] for r in rows}<=authors
    print(len(cities),'settlements;',len(folders),'city shards;',len(rows),'unique records. All exports and source references matched.')
if __name__=='__main__':verify()
