"""Generate a proposed catalog.csv from a VROS snapshot, KLADR and editorial.csv."""
import argparse
import re
from collections import defaultdict, Counter
from datetime import date
import xlrd
from dbfread import DBF
from common import *

SPORTS = {
 'Тренажёрный зал':r'тренажерн', 'Плавание':r'плавательн|бассейн', 'Коньки':r'каток|ледов(?:ая|ый|ого|ый) (?:арен|двор|комплекс)|конькобеж',
 'Хоккей':r'хокке', 'Беговые лыжи':r'лыжн(?:ая|ые|ый|ых|ая спортивная) (?:баз|трасс|гон|стадион)|лыжно-биатлон',
 'Горные лыжи':r'горнолыж', 'Сноуборд':r'сноуборд', 'Тюбинг':r'тюбинг', 'Падел':r'пад[еэ]л', 'Настольный теннис':r'настольн\w* теннис',
 'Теннис':r'теннисн\w* (?:корт|центр|комплекс)|больш\w+ теннис', 'Сквош':r'сквош', 'Бадминтон':r'бадминтон',
 'Футбол':r'футбол', 'Баскетбол':r'баскетбол', 'Волейбол':r'волейбол','Бокс':r'\bбокс', 'Борьба':r'спорт\w* борьб|вольн\w* борьб|греко-римск', 'Самбо':r'самбо',
 'Карате':r'карат[еэ]', 'Кикбоксинг':r'кикбокс', 'Скалолазание':r'скалодром|скалолаз', 'Велоспорт':r'велотрек|велоспорт|велосипедн',
 'Бег':r'бегов\w* дорож|легкоатлетич', 'Другие танцы':r'танцевальн', 'Кроссфит':r'кроссфит',
 'Йога':r'\bйог', 'Пилатес':r'пилатес','Стретчинг':r'стретчинг', 'Аквааэробика':r'аквааэроб', 'SUP':r'\bsup\b'}
def clean(s): return ' '.join(str(s).split()).strip(' ,')
def region_hit(c,addr):
    reg=norm(c['region'])
    stem=reg.replace('республика','').strip().split()[0]
    if c['region_id']=='04':return bool(re.search(r'респ(?:ублика)?\.? алтай',addr))
    if c['region_id']=='50':return bool(re.search(r'московская (?:обл|область)',addr))
    if c['region_id']=='77':return bool(re.search(r'\b(?:город |г\. ?)?москва\b',addr)) and 'московская обл' not in addr
    return bool(re.search(r'\b'+re.escape(stem)+r'\b',addr))
def assign(name,address,index,allnames):
    opts=index.get(norm(name),[])
    a=norm(address)
    if not opts:return
    allopts=allnames.get(norm(name),[])
    explicit=bool(re.search(r'(?:\bгород\s+|\bг\.\s*)'+re.escape(norm(name))+r'\b',a))
    if explicit:
        opts=[c for c in opts if c['type']=='город']
        allopts=[v for v in allopts if v[1]=='г']
    local=[c for c in opts if region_hit(c,a)]
    if local:
        opts=local
        allopts=[v for v in allopts if v[0] in {c['region_id'] for c in local}]
    if len(opts)==1 and len(allopts)==1:return opts[0]
def addr_key(city,address):
    a=norm(address)
    # Keep building, block and unit identifiers; remove generic address labels.
    for token in [city['name'],city['region'],'Россия','Российская Федерация']:
        a=re.sub(r'(?<!\w)'+re.escape(norm(token))+r'(?!\w)',' ',a)
    a=re.sub(r'\b\d{6}\b|\b(?:г|ул|улица|дом|д|город)\b\.?',' ',a)
    return ''.join(sorted(re.findall(r'[а-яa-z0-9]+',a)))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for v in ['xls','dbf','output']:p.add_argument(v)
    p.add_argument('--checked',required=True,type=date.fromisoformat)
    args=p.parse_args()
    cities=read_json(DATA/'cities.json')
    index=defaultdict(list); byid={c['id']:c for c in cities}
    for c in cities:index[norm(c['name'])].append(c)
    allnames=defaultdict(list)
    for r in DBF(args.dbf,encoding='cp866'):
        if r['CODE'].endswith('00') and r['SOCR'] not in {'р-н','обл','край','Респ','АО','Аобл','с/с','с.п.','снт'}:
            allnames[norm(r['NAME'])].append((r['CODE'][:2],r['SOCR']))
    rows=read_csv(DATA/'editorial.csv')
    occupied={(r['city_id'],addr_key(byid[r['city_id']],r['address'])) for r in rows}
    grouped=defaultdict(dict); stats=Counter()
    sheet=xlrd.open_workbook(args.xls).sheet_by_index(0)
    if sheet.row_values(0)[1:5]!=['Населенный пункт','Полный адрес','Наименование объекта спорта','Статус']:raise ValueError('Неизвестный формат выгрузки')
    for i in range(1,sheet.nrows):
        _,name,address,title,status,_=map(clean,sheet.row_values(i)[:6])
        if status!='Принят':continue
        c=assign(name,address,index,allnames)
        if not c:stats['нет однозначного города']+=1;continue
        if c['id']=='8600001000000':stats['Сургут проверяется вручную']+=1;continue
        if not title or not address or re.search(r'закрыт на|ликвидир|демонтирован',norm(title)):
            stats['нет данных или доступ закрыт']+=1;continue
        key=(c['id'],addr_key(c,address))
        if not re.search('[а-я]',key[1]) or not re.search('[0-9]',key[1]) or len(key[1])<4:
            stats['неполный адрес']+=1;continue
        if key in occupied:stats['адрес уже проверен вручную']+=1;continue
        sports=[s for s,pattern in SPORTS.items() if re.search(pattern,norm(title))]
        if not sports:sports=['Спортивный объект']
        row=site_row(c,title,address,sports,REGISTER,'registry',str(args.checked),'Запись в реестре. Расписание и допуск посетителей уточняйте.')
        if norm(title) in grouped[key]:stats['повтор названия и адреса']+=1
        grouped[key][norm(title)]=row
    for group in grouped.values():
        if len(group)==1:rows.extend(group.values())
        else:stats['несколько названий у одного адреса, нужно проверить']+=len(group)
    write_csv(Path(args.output),rows)
    print(json.dumps(dict(stats),ensure_ascii=False));print(len(rows),'rows')
if __name__=='__main__':main()
