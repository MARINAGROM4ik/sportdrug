(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const norm = s => s.trim().toLocaleLowerCase('ru').replaceAll('ё', 'е');
  const statusText = {listed:'Отраслевая публикация · уточните посещение',registry:'В реестре Минспорта · уточните посещение', municipal:'Муниципальный источник · уточните расписание', institution:'По данным учреждения · уточните условия входа', operator:'По данным клуба', local:'Добавлено на этом устройстве'};
  const priorities = ['Сургут','Краснодар','Тюмень','Нижневартовск','Москва','Санкт-Петербург'];
  const storageKey = 'sportdrug:catalog:v1';
  let saved;
  try { saved = JSON.parse(localStorage.getItem(storageKey)); } catch {}
  if (!saved || !Array.isArray(saved.cities) || !Array.isArray(saved.places)) saved = {cities:[],places:[]};
  const save = () => { try { localStorage.setItem(storageKey,JSON.stringify(saved)); return true; } catch { return false; } };
  const views = [];
  let cities = [], regions = {}, ready = false, failed = false;
  const cache = new Map();
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function button(text, fn) {
    const b = el('button', text); b.type='button'; b.onclick=fn; return b;
  }
  async function json(path) {
    const response = await fetch(path);
    if (!response.ok) throw Error(String(response.status));
    return response.json();
  }
  async function placesFor(id) {
    if (!cache.has(id)) {
      if (cache.size>=5) cache.delete(cache.keys().next().value);
      const p=json('data/places/'+id+'.json');
      cache.set(id,p);
      p.catch(() => { if(cache.get(id)===p) cache.delete(id); });
    }
    return cache.get(id);
  }
  function cityLabel(c) {
    return [c[1],regions[c[2]] || (c[2] || 'добавлен вручную'),c[3]].filter(Boolean).join(' · ');
  }
  function makeView(kind,inputId,pickerId) {
    const input=byId(inputId),picker=byId(pickerId),root=byId(kind+'Places'),sportRoot=byId(kind+'Sports');
    const chosen=new Map();
    let current=null,rows=[],pending=false,loadError=false,epoch=0,limit=60,placeLimit=40;
    const hint=el('small','','place-status');hint.setAttribute('role','status');
    const cityTools=el('div','','catalog-actions');
    const moreCity=button('Показать ещё города',()=>{limit+=100; options();});
    const addCity=button('Использовать свой населённый пункт',()=>{
      const name=input.value.trim().slice(0,120); if(!name)return;
      const matches=cities.filter(c=>norm(c[1])===norm(name)||norm(cityLabel(c))===norm(name));
      if(matches.length===1){choose(matches[0]);return;}
      if(matches.length>1){hint.textContent='Выбери регион в списке. Для нового места введи также район или регион.';picker.focus();return;}
      const key='local:'+norm(name);let local=saved.cities.find(c=>c[0]===key);
      if(!local){local=[key,name,'','',0];saved.cities.push(local);cities.push(local);}
      const stored=save();choose(local);views.forEach(v=>v.options());
      if(!stored)hint.textContent='Место доступно до закрытия страницы.';
    });
    input.maxLength=160;
    const suggestions=el('datalist');
    suggestions.id=inputId+'Suggestions';
    input.setAttribute('list',suggestions.id);
    input.after(suggestions);
    const retryCity=button('Повторить загрузку городов',()=>loadCities());
    cityTools.append(moreCity,addCity,retryCity);picker.after(cityTools,hint);
    root.className='box';root.append(el('strong','Места занятий'));
    const search=el('input');search.type='search';search.placeholder='Название или адрес площадки';search.setAttribute('aria-label','Поиск площадки');search.className='catalog-input';
    const tools=el('div','','catalog-actions');
    const any=button('Любое место',()=>{chosen.clear();render();});
    const manual=button('Добавить своё место',()=>{form.hidden=!form.hidden;if(!form.hidden)ownName.focus();});
    tools.append(any,manual);
    const form=el('div'); form.hidden=true;
    const ownName=el('input'),ownAddr=el('input');ownName.placeholder='Название';ownAddr.placeholder='Адрес или ориентир';
    ownName.setAttribute('aria-label','Название своего места');ownAddr.setAttribute('aria-label','Адрес своего места');
    ownName.maxLength=160;ownAddr.maxLength=240;
    const message=el('small','','place-status');message.setAttribute('role','status');
    const add=button('Добавить и выбрать',()=>{
      const name=ownName.value.trim(),address=ownAddr.value.trim(),tags=sports();
      if(!current||!name||!address||!tags.length){message.textContent='Выбери город и вид спорта, затем введи название и адрес.';return;}
      const city=current[0];
      let r=saved.places.find(p=>p.city===city && norm(p.name)===norm(name) && norm(p.address)===norm(address));
      if(!r){r={id:'local-'+(globalThis.crypto?.randomUUID?.() || Date.now().toString(36)+Math.random().toString(36).slice(2)),name,address,city,sports:[],status:'local'};saved.places.push(r);}
      r.sports=[...new Set([...r.sports,...tags])];const stored=save();chosen.set(r.id,r);ownName.value='';ownAddr.value='';form.hidden=true;
      views.forEach(v=>v.render());message.textContent=stored?'Добавлено на этом устройстве.':'Добавлено до закрытия страницы.';
    });
    form.append(ownName,ownAddr,add);
    const chips=el('div','','catalog-actions');
    const status=el('small','','place-status');status.setAttribute('role','status');
    const list=el('div','','catalog-list');
    const more=button('Показать ещё площадки',()=>{placeLimit+=40;render();});
    const retry=button('Повторить загрузку площадок',()=>choose(current,true));
    root.append(tools,form,message,chips,search,status,list,more,retry);
    function sports(){return [...sportRoot.querySelectorAll('input:checked')].map(i=>i.value);}
    function options(){
      const q=current ? '' : norm(input.value);
      const matches=cities.filter(c=>!q || norm(c[1]).startsWith(q) || norm(cityLabel(c)).startsWith(q));
      const first=matches.slice(0,limit);
      if(current&&!first.some(c=>c[0]===current[0]))first.unshift(current);
      suggestions.replaceChildren(...matches.slice(0,30).map(c=>new Option(cityLabel(c),cityLabel(c))));
      picker.replaceChildren(new Option(matches.length?'Выбери город и регион':'Нет совпадений',''));
      first.forEach(c=>picker.add(new Option(cityLabel(c),c[0])));
      picker.value=current?.[0] || '';
      moreCity.hidden=matches.length<=limit;retryCity.hidden=!failed;
      addCity.hidden=!!current||!input.value.trim();
      hint.textContent=current?cityLabel(current):failed?'Справочник городов недоступен. Можно указать город вручную.':!ready?'Загружаем города…':q?'Совпадений: '+matches.length+'. Выбери вариант или укажи свой.':'Начни вводить название или открой список.';
    }
    async function choose(c,force=false){
      if(!force && c?.[0]===current?.[0]){options();render();return;}
      const ticket=++epoch;
      if(!force){chosen.clear();search.value='';form.hidden=true;ownName.value='';ownAddr.value='';message.textContent='';}
      current=c || null;rows=[];loadError=false;pending=!!c?.[4];placeLimit=40;
      if(c) input.value=c[1];
      options();render();
      if(!pending)return;
      try{const data=await placesFor(c[0]);if(ticket!==epoch)return;rows=data;}
      catch{if(ticket!==epoch)return;loadError=true;}
      pending=false;render();
    }
    function render(){
      const tags=sports(),q=norm(search.value);
      const local=current?saved.places.filter(p=>p.city===current[0]):[];
      const eligible=[...local,...rows].filter(r=>!tags.length||r.sports.some(t=>tags.includes(t)));
      const allowed=new Set(eligible.map(r=>r.id));
      for(const id of chosen.keys())if(!allowed.has(id))chosen.delete(id);
      const matches=eligible.filter(r=>!q||norm(r.name+' '+r.address).includes(q));
      const count=chosen.size;chips.replaceChildren();any.setAttribute('aria-pressed',String(!count));
      for(const [id,r] of chosen){const b=button(r.name+' · '+r.address+' ×',()=>{chosen.delete(id);render();});b.setAttribute('aria-label','Убрать '+r.name+', '+r.address);chips.append(b);}
      manual.disabled=!current;search.disabled=!current;
      status.textContent=!current?'Сначала выбери город.':pending?'Загружаем площадки…':loadError?'Не удалось загрузить каталог. Можно повторить запрос или добавить место вручную.':!eligible.length?(rows.length?'По выбранным видам спорта пока нет площадок.':'Для этого населённого пункта пока нет площадок.')+' Можно добавить своё место.':!matches.length?'По этому запросу ничего не найдено.':'Найдено: '+matches.length+' · выбрано: '+count;
      list.replaceChildren();more.hidden=matches.length<=placeLimit;retry.hidden=!loadError;
      for(const r of matches.slice(0,placeLimit)){
        const line=el('div','','catalog-item'),label=el('label'),check=el('input'),info=el('span',r.name);
        check.type='checkbox';check.checked=chosen.has(r.id);check.value=r.id;
        check.onchange=()=>{if(check.checked)chosen.set(r.id,r);else chosen.delete(r.id);render();list.querySelector('input[value="'+CSS.escape(r.id)+'"]')?.focus({preventScroll:true});};
        info.append(el('small',r.address),el('small',statusText[r.status]));label.append(check,info);line.append(label);
        if(r.source){
          const details=el('details'),summary=el('summary','Сведения');
          const a=el('a','Источник');a.href=r.source;a.target='_blank';a.rel='noopener noreferrer';
          details.append(summary,el('small','Проверка источника: '+r.checked),el('small',(r.note||'').replace(/https?:\/\/\S+/g,'(ссылка в каталоге)')),a);
          if(r.website && r.website!==r.source){
            const site=el('a','Сайт клуба');site.href=r.website;site.target='_blank';site.rel='noopener noreferrer';details.append(' · ',site);
          }
          line.append(details);
        }
        list.append(line);
      }
    }
    input.oninput=()=>{limit=60;choose(null);};
    input.onchange=()=>{
      if(current)return;
      const matches=cities.filter(c=>norm(c[1])===norm(input.value)||norm(cityLabel(c))===norm(input.value));
      if(matches.length===1)choose(matches[0]);
    };
    picker.onchange=()=>{const c=cities.find(c=>c[0]===picker.value);if(c)choose(c);};
    search.oninput=()=>{placeLimit=40;render();};sportRoot.addEventListener('change',()=>{placeLimit=40;render();});
    options();render();
    return {options,render,selection:()=>[...chosen.values()],city:()=>current};
  }
  const filter=makeView('search','city','cityPicker'),profile=makeView('profile','profileCity','profileCityPicker');
  views.push(filter,profile);
  for(const [id,out,view] of [['find','result',filter],['save','saved',profile]]){
    const original=byId(id).onclick;
    byId(id).onclick=e=>{
      original(e);
      const result=byId(out);
      if(id==='find' && !view.city()){result.textContent='Выбери населённый пункт из списка или подтверди ручной ввод.';return;}
      if(result.textContent.startsWith('Фильтры выбраны')||result.textContent.startsWith('Анкета заполнена')){
        const names=view.selection().map(r=>r.name+' ('+r.address+')');
        result.textContent+=' Места: '+(names.length?names.join(' • '):'любое место')+'.';
      }
    };
  }
  async function loadCities(){
    failed=false;views.forEach(v=>v.options());
    try{
      const [c,r]=await Promise.all([json('data/city-index.json'),json('data/regions.json')]);regions=r;
      const rank=v=>{const i=priorities.indexOf(v[1]);return i<0?priorities.length:i;};
      cities=[...c.sort((a,b)=>rank(a)-rank(b)),...saved.cities];ready=true;
    } catch {failed=true;cities=[...saved.cities];}
    views.forEach(v=>v.options());
  }
  loadCities();
})();
