"""Rebuild source index and its readable, offline attribution page."""
from html import escape
from urllib.parse import urlparse
from common import *

def build():
    checked='2026-12-07'
    items=[]
    def record(name,url,use,terms,terms_url=None,updated=None,role='used'):
        items.append(dict(name=name,url=url,use=use,terms=terms,terms_url=terms_url,source_updated=updated,checked=checked,role=role))
    record('ФНС России · ФИАС, адресная выгрузка КЛАДР','https://fias-file.nalog.ru/downloads/2026.10.02/base.7z','Названия, типы, коды и субъекты. Взяты актуальные записи выгрузки КЛАДР от 2 октября.','Типовые условия открытых данных ФНС, с указанием источника.','https://www.nalog.gov.ru/files/tipovye_usloviya_od.pdf','2026-10-02')
    record('ФНС России · ГАР','https://www.nalog.gov.ru/opendata/7707329152-fias/','Проверена публикация ГАР от 4 декабря. Для этого выпуска использована отдельная компактная выгрузка ФИАС в формате КЛАДР.','Открытые данные ФНС.','https://www.nalog.gov.ru/files/tipovye_usloviya_od.pdf','2026-12-04','reviewed')
    record('DaData / HFLabs · Города России','https://github.com/hflabs/city/tree/ae661bffe572880472249097c9b29c42b09650ea','Координаты, идентификаторы ФИАС и признаки административных центров. Изменения: сопоставление по кодам и названию, отбор полей, преобразование в JSON. Справочник городов и его компактный индекс распространяются на условиях CC BY-SA 4.0.','CC BY-SA 4.0','https://creativecommons.org/licenses/by-sa/4.0/')
    record('GeoNames · RU','https://download.geonames.org/export/dump/RU.zip','Дополнительные координаты и административные центры. Сопоставление по субъекту и однозначному русскому названию.','CC BY 4.0','https://creativecommons.org/licenses/by/4.0/','2026-12-07')
    record('Минспорт России · Всероссийский реестр объектов спорта',REGISTER,'Названия и адреса принятых объектов. Направление присвоено по явным словам в названии. Запись в реестре не устанавливает доступ для посетителей.','Воспроизведение материалов допускается со ссылкой на первоисточник.','https://www.minsport.gov.ru/information-usage/','2026-11-05')
    record('Центр спортивной подготовки Вологодской области · копия выгрузки ВРОС','https://www.xn---35-rdd4bdgjddod3c.xn--p1ai/sportivnye-obekty','Файл «Всероссийский реестр объектов спорта на 05.11.2026», 8 612 принятых записей. Автор данных — Минспорт России.','Условия воспроизведения первоисточника.','https://www.minsport.gov.ru/information-usage/','2026-11-05')
    seen={i['url'] for i in items}
    for r in read_csv(ROOT/'catalog.csv'):
        if r['status'] in {'closed','review'}: continue
        if r['source'] in seen:continue
        seen.add(r['source']);u=r['source'];host=urlparse(u).netloc
        if host.endswith('admsurgut.ru'):
            record(host,u,'Муниципальные сведения об объектах и занятиях.','Указание источника, гиперссылка для интернет-публикации.','https://www.admsurgut.ru/gorodskaya-vlast/administratsiya/strukturnye-podrazdeleniya/komitet-informatsionnoy-politiki/press-tsentr/usloviya-ispolzovaniya-materialov-portala/')
        else:record(host,u,'Поштучная сверка фактических сведений по месту занятий.','Отдельная открытая лицензия на содержимое сайта не установлена. Включены отдельные факты, без фотографий, описаний и копирования каталогов.')
    record('Яндекс Карты','https://yandex.ru/dev/commercial/doc/ru/','Данные API в файлы не переносились.','Бесплатные условия запрещают сохранять результаты API для собственной базы.',role='reviewed')
    record('2ГИС','https://law.2gis.ru/api-rules','Данные API в файлы не переносились.','Для хранения и дальнейшего использования справочных данных требуются соответствующие договорные права.',role='reviewed')
    record('OpenStreetMap contributors','https://www.openstreetmap.org/copyright','Изучен как дополнительный источник. В этой версии нет записей, импортированных из OSM.','ODbL 1.0; атрибуция и условия для производных баз.','https://opendatacommons.org/licenses/odbl/1-0/',role='reviewed')
    save_json(DATA/'sources.json',items)
    sections=[]
    for i in items:
        terms=escape(i['terms'])
        if i['terms_url']:terms+=' <a href="'+escape(i['terms_url'],quote=True)+'">Условия</a>'
        sections.append('<li><a href="'+escape(i['url'],quote=True)+'">'+escape(i['name'])+'</a><p>'+escape(i['use'])+'</p><small>'+terms+'</small></li>')
    (ROOT/'sources.html').write_text('<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Источники каталога</title><style>body{background:#151817;color:white;font:16px/1.5 system-ui;max-width:48rem;margin:auto;padding:1.5rem}a{color:#c9fa66;overflow-wrap:anywhere}li{margin:1rem 0}p{margin:.25rem 0}small{color:#c6d1c9}</style><h1>Источники каталога</h1><p>Проверка публикаций 7 декабря 2026 года. Даты и ссылки на конкретные площадки также указаны в карточках.</p><ul>'+''.join(sections)+'</ul><a href="index.html">К приложению</a></html>',encoding='utf-8')
if __name__=='__main__':build()
