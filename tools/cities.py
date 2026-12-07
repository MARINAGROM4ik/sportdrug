"""Build cities.json from extracted KLADR.DBF, hflabs city.csv and GeoNames RU.zip."""
import argparse
import csv
import json
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from dbfread import DBF

ROOT = Path(__file__).resolve().parents[1]
URBAN = {'г':'город','пгт':'пгт','рп.':'рабочий посёлок','дп.':'дачный посёлок','кп.':'курортный посёлок','гп.':'городской посёлок'}
GEO_REGIONS = dict(pair.split(':') for pair in (
    '01:01 03:04 04:22 05:28 06:29 07:30 08:02 09:31 10:32 11:03 12:20 13:74 15:87 16:21 17:05 19:06 20:38 21:37 22:07 23:39 24:08 25:40 27:09 28:10 29:42 30:27 31:19 32:86 33:43 34:11 37:44 38:23 40:45 41:46 42:47 43:48 44:49 45:12 46:13 47:50 48:77 49:51 50:83 51:52 52:53 53:54 54:55 55:56 56:57 57:58 59:25 60:60 61:61 62:62 63:14 64:65 65:63 66:78 67:64 68:15 69:67 70:26 71:66 72:68 73:16 75:70 76:71 77:69 78:72 79:17 80:18 81:73 83:33 84:34 85:35 86:36 87:89 88:76 89:79 90:59 91:24 92:41 93:75').split())
def norm(s):
    return ' '.join(s.casefold().replace('ё','е').split())

def region_name(row):
    name, kind = row['NAME'], row['SOCR']
    if kind == 'Респ':
        return name + ' Республика' if name.endswith(('ая','ная')) else 'Республика ' + name
    if row['CODE'][:2] == '21': return 'Чувашская Республика — Чувашия'
    if kind == 'г' or 'область' in name or 'округ' in name.lower(): return name
    return name+' '+{'обл':'область','АО':'автономный округ','Аобл':'автономная область'}.get(kind,kind)

def build(dbf, hfile, geofile):
    kladr = {r['CODE']:r for r in DBF(dbf,encoding='cp866') if r['CODE'].endswith('00') and not r['CODE'].startswith('99')}
    regions = {k[:2]:region_name(r) for k,r in kladr.items() if k[2:]=='0'*11}
    names = Counter((k[:2],norm(r['NAME'])) for k,r in kladr.items() if r['SOCR'] not in {'р-н','обл','край','Респ'})
    geos = defaultdict(list)
    with zipfile.ZipFile(geofile) as z, z.open('RU.txt') as stream:
        for line in stream:
            fields = line.decode().rstrip('\n').split('\t')
            if fields[6]!='P' or fields[7] not in {'PPL','PPLA','PPLA2','PPLA3','PPLC'}: continue
            reg = GEO_REGIONS.get(fields[10])
            if not reg: continue
            for alt in {norm(v) for v in fields[3].split(',') if re.fullmatch(r'[А-Яа-яЁё -]+',v)}:
                geos[reg,alt].append((float(fields[4]),float(fields[5]),fields[7],fields[0]))
    hrows = list(csv.DictReader(open(hfile,encoding='utf-8-sig')))
    bycode = {r['kladr_id']:r for r in hrows}
    byname = {(r['kladr_id'][:2],norm(r['address'].split(', г ')[-1].removeprefix('г '))):r for r in hrows}
    out = []
    for key,r in kladr.items():
        name,kind,reg = r['NAME'],r['SOCR'],key[:2]
        if kind not in URBAN and kind not in {'д.','с.','п.','ст-ца','аул','х.','нп.'}: continue
        ident = (reg,norm(name))
        h = bycode.get(key) or (byname.get(ident) if kind=='г' else None)
        if h and norm(h['address'].split(', г ')[-1].removeprefix('г '))!=norm(name): h=None
        options = geos.get(ident,[])
        geo = options[0] if len(options)==1 and names[ident]==1 else None
        admin = {'2':'центр региона','1':'центр района'}.get(h['capital_marker']) if h else None
        if key in ['7700000000000','7800000000000','9200000000000']:admin='город федерального значения'
        if geo and not admin: admin={'PPLC':'столица','PPLA':'центр региона','PPLA2':'административный центр','PPLA3':'административный центр'}.get(geo[2])
        if kind not in URBAN and not admin: continue
        lat,lon,coord_source = (float(h['geo_lat']),float(h['geo_lon']),'hflabs') if h and h['geo_lat'] and h['geo_lon'] else (geo[0],geo[1],'geonames:'+geo[3]) if geo else (None,None,None)
        parent = kladr.get(key[:5]+'0'*8) if key[2:5]!='000' else None
        out.append(dict(id=key,name=name,type=URBAN.get(kind,kind),region_id=reg,region=regions[reg],district=parent['NAME'] if parent and parent!=r else None,admin=admin,lat=lat,lon=lon,coord_source=coord_source,fias_id=h['fias_id'] if h else None))
    out.sort(key=lambda c:(norm(c['name']),c['region'],c['id']))
    def write(file,data): (ROOT/'data'/file).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
    write('cities.json',out);write('regions.json',regions)
    print(len(out),'settlements;',sum(c['lat'] is not None for c in out),'with coordinates')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['dbf','hfile','geofile']:p.add_argument(name)
    a=p.parse_args();build(a.dbf,a.hfile,a.geofile)
