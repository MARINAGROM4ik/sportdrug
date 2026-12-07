"""Run from any directory. Requires playwright and Chromium (BROWSER_BIN optional)."""
import functools
import json
import os
import threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(ROOT.parent)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/{ROOT.name}/'
def go(page):
    page.route('https://telegram.org/**',lambda r:r.fulfill(body='window.Telegram={WebApp:{ready(){},expand(){}}};',content_type='text/javascript'))
    page.goto(url)
def choose(page,field,picker,city,code):
    page.locator('#'+field).fill(city)
    page.locator('#'+picker).select_option(code)
def sport(page,root,cat,name):
    detail=page.locator('#'+root+' details').filter(has=page.get_by_text(cat,exact=True))
    if detail.get_attribute('open') is None:detail.locator('summary').click()
    detail.locator('input[value="'+name+'"]').check()
def run():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('BROWSER_BIN'),args=['--no-sandbox'])
        page=browser.new_page(viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        page.set_default_timeout(5000)
        errors=[];paths=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:paths.append(r.url))
        go(page);expect(page.locator('#cityPicker option')).not_to_have_count(1)
        assert not any('/places/' in p or 'gyms.json' in p or 'sports_places.json' in p for p in paths)
        print('PASS initial lazy loading')
        page.locator('#city').fill('Киров');assert page.locator('#cityPicker option').count()>2
        choose(page,'city','cityPicker','Сур','8600001000000')
        panel=page.locator('#searchPlaces');sport(page,'searchSports','Фитнес','Тренажёрный зал')
        expect(panel.locator('.catalog-list input')).to_have_count(20)
        panel.get_by_role('searchbox').fill('plaza');expect(panel.locator('.catalog-list input')).to_have_count(2)
        panel.locator('.catalog-list input').nth(0).check();panel.locator('.catalog-list input').nth(1).check()
        panel.get_by_role('searchbox').fill('Maison');expect(panel.locator('.catalog-list input')).to_have_count(2)
        page.locator('#find').click();assert 'Профсоюзов' in page.locator('#result').inner_text() and 'Университетская' in page.locator('#result').inner_text()
        panel.get_by_text('Любое место',exact=True).click();assert panel.locator('.catalog-actions button[aria-pressed=true]').count()==1
        print('PASS prefix, namesakes, gym filter, separate branches, multi-select, any')
        page.locator('#city').fill('Тестовый посёлок из проверки');page.get_by_text('Использовать свой населённый пункт',exact=True).first.click()
        expect(panel.locator('small[role=status]').last).to_contain_text('пока нет')
        panel.get_by_text('Добавить своё место',exact=True).click()
        panel.get_by_label('Название своего места').fill('Мой <зал>');panel.get_by_label('Адрес своего места').fill('ул. Новая, 1')
        panel.get_by_text('Добавить и выбрать',exact=True).click();page.locator('#find').click();expect(page.locator('#result')).to_contain_text('Мой <зал>')
        page.reload();page.locator('#city').fill('Тестовый посёлок из проверки');page.locator('#cityPicker').select_option('local:тестовый поселок из проверки')
        expect(panel.locator('.catalog-list')).to_contain_text('Мой <зал>')
        print('PASS empty city, manual settlement and place, persistence, literal HTML')
        page.locator('nav [data-page=profile]').click();choose(page,'profileCity','profileCityPicker','Сур','8600001000000')
        sport(page,'profileSports','Ракеточные виды спорта','Падел')
        pp=page.locator('#profilePlaces');expect(pp.locator('.catalog-list input')).to_have_count(2)
        pp.locator('.catalog-list input').first.check();expect(page.locator('#schedules .box')).to_have_count(1)
        page.locator('#name').fill('Тест');page.locator('#age').fill('30');page.locator('textarea').fill('Ищу компанию');page.locator('#save').click()
        expect(page.locator('#saved')).to_contain_text('Места:')
        page.locator('#files').set_input_files({'name':'test.svg','mimeType':'image/svg+xml','buffer':b'<svg xmlns="http://www.w3.org/2000/svg"/>'})
        expect(page.locator('#photos img')).to_have_count(1);page.locator('#photos button').click();expect(page.locator('#photos img')).to_have_count(0)
        for tab in ['favorites','chats','search']:
            page.locator('nav [data-page='+tab+']').click();expect(page.locator('#'+tab)).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
        print('PASS profile venues, photo controls, about, schedule, tabs, width')
        route='**/places/7200000100000.json'
        page.route(route,lambda r:r.abort());choose(page,'city','cityPicker','Тюм','7200000100000')
        retry=panel.get_by_text('Повторить загрузку площадок',exact=True);expect(retry).to_be_visible()
        page.unroute(route);retry.click();expect(panel.locator('.catalog-list input').first).to_be_visible()
        print('PASS request failure and retry')
        page.route('**/city-index.json',lambda r:r.abort());page.reload();retrycities=page.get_by_text('Повторить загрузку городов',exact=True).first;expect(retrycities).to_be_visible()
        page.unroute('**/city-index.json');retrycities.click();expect(retrycities).to_be_hidden()
        choose(page,'city','cityPicker','Моск','7700000000000');expect(panel.locator('.catalog-list input')).to_have_count(40)
        panel.get_by_text('Показать ещё площадки',exact=True).click();expect(panel.locator('.catalog-list input')).to_have_count(80)
        assert not errors,errors
        print('PASS city index retry, large city pagination, no uncaught JS errors')
        print('Browser',browser.version);browser.close()
try:run()
finally:server.shutdown()
