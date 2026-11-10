'use strict';
const attractionDirectory=[{"name":"Колесо обозрения","risk":"RB-1","year":"2018","id":"attraction-001","label":"Колесо обозрения · RB-1 · 2018"},{"name":"Цепочная карусель","risk":"RB-1","year":"1984","id":"attraction-002","label":"Цепочная карусель · RB-1 · 1984"},{"name":"Циклон (Американские горки)","risk":"RB-1","year":"2003","id":"attraction-003","label":"Циклон (Американские горки) · RB-1 · 2003"},{"name":"Ниагара","risk":"RB-1","year":"1993","id":"attraction-004","label":"Ниагара · RB-1 · 1993"},{"name":"Маятник","risk":"RB-1","year":"2023","id":"attraction-005","label":"Маятник · RB-1 · 2023"},{"name":"Мельница","risk":"RB-1","year":"2024","id":"attraction-006","label":"Мельница · RB-1 · 2024"},{"name":"Седьмое небо","risk":"RB-1","year":"2023","id":"attraction-007","label":"Седьмое небо · RB-1 · 2023"},{"name":"Башня падения 63м","risk":"RB-1","year":"2023","id":"drop-tower","label":"Башня падения 63м · RB-1 · 2023"},{"name":"Русские горки","risk":"RB-1","year":"2023","id":"attraction-009","label":"Русские горки · RB-1 · 2023"},{"name":"Вращающаяся вышка","risk":"RB-1","year":"2026","id":"attraction-010","label":"Вращающаяся вышка · RB-1 · 2026"},{"name":"Пиратский корабль","risk":"RB-2","year":"2026","id":"attraction-011","label":"Пиратский корабль · RB-2 · 2026"},{"name":"Цепочная карусель","risk":"RB-2","year":"2026","id":"attraction-012","label":"Цепочная карусель · RB-2 · 2026"},{"name":"Брейк Данс","risk":"RB-2","year":"1989","id":"attraction-013","label":"Брейк Данс · RB-2 · 1989"},{"name":"Подводная лодка","risk":"RB-2","year":"1997","id":"attraction-014","label":"Подводная лодка · RB-2 · 1997"},{"name":"Шхуна Прерий","risk":"RB-2","year":"1996","id":"attraction-015","label":"Шхуна Прерий · RB-2 · 1996"},{"name":"Шары","risk":"RB-2","year":"1996","id":"attraction-016","label":"Шары · RB-2 · 1996"},{"name":"Аттракцион надувной (горка) со средней степенью потенциального биомеханического риска (RB2), Надувная горка (14х7х8/3,5м)","risk":"RB-2","year":"2023","id":"attraction-017","label":"Аттракцион надувной (горка) со средней степенью потенциального биомеханического риска (RB2), Надувная горка (14х7х8/3,5м) · RB-2 · 2023"},{"name":"Аттракцион «Тарзанка»","risk":"RB-2","year":"2023","id":"attraction-018","label":"Аттракцион «Тарзанка» · RB-2 · 2023 · объект 1"},{"name":"Аттракцион «Тарзанка»","risk":"RB-2","year":"2023","id":"attraction-019","label":"Аттракцион «Тарзанка» · RB-2 · 2023 · объект 2"},{"name":"Батутная арена «Граффити»","risk":"RB-2","year":"2022","id":"attraction-020","label":"Батутная арена «Граффити» · RB-2 · 2022"},{"name":"Манеж","risk":"RB-3","year":"2012","id":"attraction-021","label":"Манеж · RB-3 · 2012"},{"name":"Катальная гора Гусеница","risk":"RB-3","year":"2008","id":"attraction-022","label":"Катальная гора Гусеница · RB-3 · 2008"},{"name":"Отважный капитан","risk":"RB-3","year":"2005","id":"attraction-023","label":"Отважный капитан · RB-3 · 2005"},{"name":"Jump Around, Прыгающие машинки","risk":"RB-3","year":"2013","id":"attraction-024","label":"Jump Around, Прыгающие машинки · RB-3 · 2013"},{"name":"Детская цепочная карусель","risk":"RB-3","year":"1998","id":"attraction-025","label":"Детская цепочная карусель · RB-3 · 1998"},{"name":"Путешествие в Париж","risk":"RB-3","year":"1994","id":"attraction-026","label":"Путешествие в Париж · RB-3 · 1994"},{"name":"Стеклянная карусель","risk":"RB-3","year":"1994","id":"attraction-027","label":"Стеклянная карусель · RB-3 · 1994"},{"name":"Аттракцион «Роскошная двухъярусная карусель»","risk":"RB-4","year":"2022","id":"attraction-028","label":"Аттракцион «Роскошная двухъярусная карусель» · RB-4 · 2022"},{"name":"Автодром","risk":"RB-4","year":"2007","id":"attraction-029","label":"Автодром · RB-4 · 2007"},{"name":"Индейская река","risk":"RB-4","year":"2013","id":"attraction-030","label":"Индейская река · RB-4 · 2013"},{"name":"Дилижанс","risk":"RB-4","year":"1996","id":"attraction-031","label":"Дилижанс · RB-4 · 1996"},{"name":"Карамелька","risk":"RB-4","year":"1998","id":"attraction-032","label":"Карамелька · RB-4 · 1998"},{"name":"Крытый Автодром","risk":"RB-4","year":"2023","id":"attraction-033","label":"Крытый Автодром · RB-4 · 2023"}];
const app=document.getElementById('app');let auth={},attempt=null,modules=[],timer=null;
const positions={operator:'Оператор-контролёр',mechanic:'Механик',electrician:'Электрик',cashier:'Кассир',cleaner:'Уборщик территории'};
function testCount(position){const n=modules.filter(m=>m.positions.includes(position)).length;const suffix=n%10===1&&n%100!==11?'тест':n%10>=2&&n%10<=4&&(n%100<12||n%100>14)?'теста':'тестов';return `Доступно ${n} ${suffix}`;}
function stopTimer(){clearInterval(timer);timer=null;}
function duration(n){return `${Math.floor(n/60)}:${String(n%60).padStart(2,'0')}`;}
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
function showError(msg){const e=document.getElementById('error');e.textContent=msg;e.hidden=false;setTimeout(()=>e.hidden=true,6500);}
async function api(path,payload){const r=await fetch(path,{method:payload===undefined?'GET':'POST',headers:payload===undefined?{}:{'Content-Type':'application/json','X-CSRF-Token':auth.csrf||''},body:payload===undefined?undefined:JSON.stringify(payload)});const data=await r.json();if(!r.ok)throw Error(data.error||'Ошибка соединения');return data;}
async function action(fn,button){if(button)button.disabled=true;try{await fn();}catch(e){showError(e.message);}finally{if(button)button.disabled=false;}}
function button(text,fn,cls=''){const b=el('button',text,cls);b.type='button';b.onclick=()=>action(()=>fn(b),b);return b;}
function title(t,sub){document.body.classList.remove('home-background','module-hub-background');app.classList.remove('module-selection','module-hub');stopTimer();app.replaceChildren(el('div','ОБУЧЕНИЕ И РАЗВИТИЕ','eyebrow'),el('h1',t));if(sub)app.append(el('p',sub,'muted'));}
function input(form,label,type,name){const id='field-'+name;const l=el('label',label);l.htmlFor=id;const i=el('input');i.id=id;i.name=name;i.type=type;i.required=true;i.maxLength=100;form.append(l,i);return i;}
function chooseModule(){
 title('Выберите тест',auth.employee+' · '+positions[auth.position]);app.classList.add('module-selection');app.querySelector('.eyebrow')?.remove();
 const available=modules.filter(m=>m.positions.includes(auth.position));
 if(!available.length){app.append(el('section','Тесты для этой должности готовятся.','card'));return;}
 const f=el('form',undefined,'card');f.append(el('p',auth.position==='cashier'?'В билете 30 вопросов: 15 из основного банка (13 тестовых и 2 ситуации) и 15 по прайсу. Время — 10 минут. Ответы на ситуации проверяет руководитель. Неотправленные ответы после истечения времени получают 0 баллов.':auth.position==='cleaner'?'Тест содержит 15 вопросов с выбором одного ответа. Время — 30 минут. Проверка автоматическая. Отсчёт начнётся после нажатия кнопки. Неотправленные ответы после истечения времени получат 0 баллов.':'Время прохождения — 10 минут. Ледовый каток Лагуна: 20 вопросов (18 тестовых и 2 ситуации). Остальные тесты операторов, механиков и электриков: 15 вопросов. Первичная аттестация проверяется автоматически; в остальных билетах на 15 вопросов — 13 тестовых и 2 ситуации. Отсчёт начнётся после нажатия кнопки. По истечении времени сохранятся отправленные ответы, неотправленные получат 0 баллов.','muted'));
 const grid=el('div',undefined,'attraction-grid');grid.setAttribute('role','group');grid.setAttribute('aria-label','Выбор теста');let selected=null,opening=false;const choices=[];
 const submit=el('button','Продолжить →','full');submit.type='submit';submit.disabled=true;
 for(const [i,m] of available.entries()){
  const choice=el('button',undefined,'attraction-choice');choice.type='button';choice.setAttribute('aria-pressed','false');
  const hasPhoto=['laguna','seventh-heaven','drop-tower','russian-coaster','mill','initial-operator'].includes(m.id);
  const icon=hasPhoto?el('img',undefined,'module-photo'):el('span',m.id==='cashier-basics'?'▤':'✓','attraction-icon');
  if(hasPhoto){icon.src='/module-'+m.id+'.jpg';icon.alt='';icon.width=160;icon.height=100;icon.loading='lazy';}else icon.setAttribute('aria-hidden','true');
  choice.append(icon,el('strong',m.name),el('span',m.positions.map(p=>positions[p]).join(' · '),'attraction-position'),el('span',`${m.id==='cashier-basics'?m.main_questions+' основных + '+m.price_questions+' по прайсу':m.questions_by_position[auth.position]+' вопросов в банке'} · ${m.ticket_count} в билете · ${m.test_seconds/60} минут${['initial-operator','cleaner-basics'].includes(m.id)?' · автопроверка':''}`,'attraction-meta'));
  choice.ondblclick=e=>{e.preventDefault();openSelected(m.id);};
  choice.onclick=()=>{if(opening)return;selected=m.id;for(const other of choices)other.setAttribute('aria-pressed',String(other===choice));submit.disabled=false;};choices.push(choice);grid.append(choice);
 }
 f.append(grid,submit);
 async function openSelected(id){if(opening||!id)return;opening=true;for(const choice of choices)choice.disabled=true;try{await action(async()=>{await questionnaireForm(id);},submit);}finally{opening=false;for(const choice of choices)choice.disabled=false;}}
 f.onsubmit=e=>{e.preventDefault();openSelected(selected);};app.append(f);
}
function parentTable(){
 const table=el('table',undefined,'parents-table'),head=el('thead'),tr=el('tr'),body=el('tbody'),cells={};
 for(const label of ['ФИО','Номер телефона','Место работы родителей']){const th=el('th',label);th.scope='col';tr.append(th);}head.append(tr);
 for(const i of [1,2]){const row=el('tr');for(const part of ['name','phone','work']){const td=el('td');cells[`parent_${i}_${part}`]=td;row.append(td);}body.append(row);}table.append(head,body);return {table,cells};
}
function identifyForSurvey(position){
 title('Анкета сотрудника',positions[position]);app.querySelector('h1')?.remove();
 const layout=el('div',undefined,'survey-journey survey-identity'),f=el('form',undefined,'card questionnaire-form');
 f.append(el('h2','Первый шаг — ваше ФИО'));
 const name=input(f,'Фамилия, имя, отчество','text','employee');name.minLength=2;name.autocomplete='name';
 const submit=el('button','Продолжить →','full');submit.type='submit';f.append(submit);
 f.onsubmit=e=>{e.preventDefault();action(async()=>{auth=await api('/api/login',{role:'employee',employee:name.value,position});document.getElementById('logout').hidden=false;const status=await api('/api/questionnaire-status');if(status.required)await questionnaireForm(null);else{attempt=await api('/api/current');if(attempt&&!attempt.finished)renderAttempt();else chooseModule();}},submit);};
 layout.append(f);app.append(button('← Выбрать другую должность',()=>login(),'quiet'),layout);
}
async function questionnaireForm(attraction){
 const status=await api('/api/questionnaire-status');
 if(!status.required){if(!attraction){chooseModule();return;}attempt=await api('/api/start',{attraction});renderAttempt();window.scrollTo(0,0);return;}
 const [fields,consentTemplate]=await Promise.all([api('/api/questionnaire-fields'),api('/api/consent-template')]);const module=modules.find(m=>m.id===attraction);
 title('Анкета сотрудника',(module?module.name:positions[auth.position])+' · '+auth.employee);
 const layout=el('div',undefined,'survey-journey'),map=el('aside',undefined,'survey-map'),f=el('form',undefined,'card questionnaire-form');f.noValidate=true;
 map.setAttribute('aria-label','Карта прохождения анкеты');map.append(el('h2','Ваш маршрут'),el('p','Три остановки — и к тесту!'));
 const names=['Знакомство','Опыт и навыки','Финиш'],icons=['★','★','🏆'],stops=[];
 names.forEach((name,i)=>{const stop=el('div',undefined,'survey-stop'),coin=el('span',icons[i],'survey-coin');coin.setAttribute('aria-hidden','true');stop.append(coin,el('strong',`${i+1}. ${name}`));stops.push(stop);map.append(stop);});
 const controls={},panels=[],groups=[['employee','position','birth_date','address','family'],['education','skills','experience','additional_info'],['driving','hobbies','health','filled_date']];let step=0,sending=false;
 function input(field){const control=el(field.type==='textarea'?'textarea':'input');control.id='survey-'+field.key;control.name=field.key;if(field.type!=='textarea')control.type=field.type;control.required=field.key!=='additional_info';control.maxLength=field.key==='additional_info'?4000:1000;if(field.type==='textarea'){control.rows=5;control.placeholder='Расскажите о себе то, что считаете важным';}controls[field.key]=control;
 if(field.key==='employee'){control.value=auth.employee;control.readOnly=true;}
 if(field.key==='position'){control.value=positions[auth.position];}
 if(field.key==='filled_date'){const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Moscow',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()),v=Object.fromEntries(parts.map(p=>[p.type,p.value]));control.value=`${v.year}-${v.month}-${v.day}`;control.readOnly=true;}
 return control;}
 groups.forEach((group,i)=>{const panel=el('section',undefined,'survey-stage');panel.append(el('h2',`${names[i]} · этап ${i+1} из 3`));group.forEach((key,j)=>{const block=el('div',undefined,'survey-field');if(key==='additional_info')block.classList.add('survey-wide');{const field=fields.find(x=>x.key===key),label=el('label',`${j+1}. ${field.label}`);label.htmlFor='survey-'+key;block.append(label,input(field));}panel.append(block);});panels.push(panel);f.append(panel);});
 const consentBlock=el('section',undefined,'survey-consent survey-wide'),consentTitle=el('h3','Согласие на обработку персональных данных');
 consentTitle.id='personal-data-consent-title';consentBlock.setAttribute('aria-labelledby',consentTitle.id);
 const consentDetails=el('details',undefined,'consent-text');consentDetails.append(el('summary','Ознакомиться с текстом согласия'));
 const consentCopy=el('div',undefined,'consent-copy');for(const paragraph of consentTemplate.text.split('\n\n'))consentCopy.append(el('p',paragraph));consentDetails.append(consentCopy);
 const downloadConsent=button('Скачать согласие с моими данными · Word',async()=>{
  const response=await fetch('/api/consent-document',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':auth.csrf||''},body:JSON.stringify({questionnaire:{birth_date:controls.birth_date.value}})});
  if(!response.ok){const error=await response.json();throw Error(error.error||'Не удалось скачать согласие');}
  const blob=await response.blob(),url=URL.createObjectURL(blob),link=el('a');link.href=url;link.download='Согласие на обработку персональных данных.docx';document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
 },'quiet consent-download');
 const consentLabel=el('label',undefined,'consent-check'),consentCheck=el('input');consentCheck.type='checkbox';consentCheck.id='personal-data-consent';consentCheck.required=true;consentCheck.checked=false;consentLabel.htmlFor=consentCheck.id;
 consentLabel.append(consentCheck,el('span','Я ознакомлен(а) с текстом согласия и даю согласие на обработку моих персональных данных на изложенных в нём условиях.'));
 consentBlock.append(consentTitle,consentDetails,downloadConsent,el('p','В Word подставляются ФИО, дата рождения и текущая дата. Остальные реквизиты можно заполнить в документе перед подписанием.','fine'),consentLabel);panels[2].append(consentBlock);
 const nav=el('div',undefined,'survey-nav'),back=button('← Назад',()=>show(step-1),'quiet'),next=el('button','Далее →');next.type='submit';nav.append(back,next);f.append(nav);
 function valid(i){for(const control of panels[i].querySelectorAll('input,textarea')){if(!control.readOnly&&!control.value.trim())control.value='';if(!control.reportValidity())return false;}return true;}
 function show(i){step=i;panels.forEach((panel,n)=>{panel.hidden=n!==step;});stops.forEach((stop,n)=>{stop.classList.toggle('current',n===step);stop.classList.toggle('complete',n<step);if(n===step)stop.setAttribute('aria-current','step');else stop.removeAttribute('aria-current');stop.querySelector('.survey-coin').textContent=n<step?'✓':icons[n];});back.hidden=step===0;next.textContent=step===2?(attraction?'Отправить и начать тест →':'Сохранить и выбрать тест →'):'Далее →';}
 f.onsubmit=async e=>{e.preventDefault();if(sending||!valid(step))return;if(step<2){show(step+1);return;}for(let i=0;i<3;i++){show(i);if(!valid(i))return;}sending=true;back.disabled=true;const questionnaire={...Object.fromEntries(Object.entries(controls).map(([k,v])=>[k,v.value])),personal_data_consent:consentCheck.checked,consent_version:consentTemplate.version};try{await action(async()=>{if(attraction){attempt=await api('/api/start',{attraction,questionnaire});f.reset();renderAttempt();}else{await api('/api/questionnaire',{questionnaire});f.reset();chooseModule();}window.scrollTo(0,0);},next);}finally{sending=false;back.disabled=false;}};
 layout.append(map,f);app.append(button(attraction?'← Выбрать другой тест':'← Изменить ФИО',attraction?chooseModule:()=>identifyForSurvey(auth.position),'quiet'),layout);show(0);
}
function login(selectedPosition){
 document.body.classList.remove('module-hub-background');app.classList.remove('module-selection','module-hub');
 if(location.pathname==='/admin')return legacyLogin();
 if(selectedPosition)return identifyForSurvey(selectedPosition);
 stopTimer();document.body.classList.add('home-background');app.replaceChildren();
 const layout=el('section',undefined,'welcome-layout'),intro=el('div',undefined,'welcome-intro');
 const heading=el('div',undefined,'welcome-heading');
 heading.append(el('span','Центр обучения сотрудников ООО «Парк»','eyebrow'));
 const greeting=el('section',undefined,'welcome-greeting'),greetingTitle=el('h2','Уважаемый сотрудник!');
 greetingTitle.id='welcome-greeting-title';greeting.setAttribute('aria-labelledby',greetingTitle.id);
 const format=el('p');format.append('Оценка проводится в форме тестирования — теста из ',el('strong','15–20 вопросов'),'.');
 const rules=el('p');rules.append('Для успешного прохождения теста отводится ',el('strong','ограниченное количество времени'),', допускается сделать ',el('strong','две ошибки'),'.');
 greeting.append(greetingTitle,el('p','Настоящий модуль предназначен для оценки знаний по направлениям, соответствующим Вашей должности.'),format,rules,el('p','Будьте внимательны!','welcome-attention'),el('p','Успешного прохождения тестирования!','welcome-wish'));
 const message=el('div',undefined,'welcome-message');message.append(heading,greeting,el('p','Выберите должность и пройдите проверку знаний по своему направлению','muted welcome-instruction'));intro.append(message,el('p','ООО «Парк». Все права защищены','welcome-copyright'));
 layout.classList.add(selectedPosition?'welcome-identification':'welcome-selection');
 const panel=el('section',undefined,'welcome-panel');
 if(!selectedPosition){
  const list=el('div',undefined,'position-list');
  for(const id of ['mechanic','electrician','operator','cashier','cleaner']){
   const name=positions[id];
   const b=button('',()=>login(id),'position-choice'),photo=el('img'),copy=el('span',undefined,'position-copy');
   photo.src='/role-'+id+'.jpg';photo.alt='';photo.width=720;photo.height=480;
   copy.append(el('strong',name),el('span',testCount(id),'position-caption'),el('span','Выбрать →','role-cta'));b.append(photo,copy);list.append(b);
  }panel.append(list);
 }else{
  panel.append(button('← Выбрать другую должность',()=>login(),'quiet'),el('h2',positions[selectedPosition]));
  const f=el('form');const name=input(f,'ФИО сотрудника','text','employee');name.minLength=2;name.autocomplete='name';
  f.append(el('p',selectedPosition==='cashier'?'30 вопросов · 15 из банка + 15 по прайсу · 10 минут':selectedPosition==='cleaner'?'15 вопросов · 30 минут · автопроверка':selectedPosition==='operator'?'15–20 вопросов · 10 минут на тест':'15 вопросов · 10 минут на каждый тест','fine'));
  const submit=el('button','Продолжить →','full');submit.type='submit';f.append(submit,el('p','ФИО, должность и ответы сохраняются для проверки руководителем.','fine'));
  f.onsubmit=e=>{e.preventDefault();action(async()=>{auth=await api('/api/login',{role:'employee',employee:name.value,position:selectedPosition});document.getElementById('logout').hidden=false;attempt=await api('/api/current');if(attempt&&!attempt.finished)renderAttempt();else chooseModule();},submit);};panel.append(f);
 }
 layout.append(intro,panel);app.append(layout);
}
function legacyLogin(){
 stopTimer();const admin=location.pathname==='/admin';document.body.classList.toggle('home-background',!admin);app.innerHTML='';const hero=el('div',undefined,'hero'),intro=el('section',undefined,'intro');
 intro.append(el('div','ЦЕНТР ОБУЧЕНИЯ СОТРУДНИКОВ','eyebrow'),el('h1',admin?'Знания команды.\nПод вашим контролем.':'Уверенность\nв каждом действии.'),el('p',admin?'Проверяйте результаты, разбирайте ситуационные ответы и определяйте темы для повторного обучения.':'Проверка знаний сотрудников ЦПКиО Волгограда. Укажите ФИО и выберите свою должность. Готовые тесты доступны операторам-контролёрам.'));
 const features=el('div',undefined,'feature-grid');for(const [a,b]of[['15–30','вопросов в билете'],['13 + 2','тесты и ситуации'],['10 мин','на один аттракцион']]){const s=el('div');s.append(el('b',a),el('span',b));features.append(s);}intro.append(features);const scene=el('div',undefined,'scene');for(let i=0;i<16;i++){const s=el('span');s.style.height=(35+(i*19)%78)+'px';scene.append(s);}intro.append(scene);
 const f=el('form',undefined,'card');f.append(el('span',admin?'Раздел руководителя':'Проверка знаний · 3 аттракциона','pill'),el('h2',admin?'Вход руководителя':'Начать проверку'),el('p',admin?'Войдите с паролем администратора.':'Вопросы выдаются по одному. Результат и разбор появятся после завершения.','muted'));
 let name,position,pass;
 if(admin){pass=input(f,'Пароль руководителя','password','password');pass.autocomplete='current-password';}
 else{
  name=input(f,'ФИО сотрудника','text','employee');name.minLength=2;name.autocomplete='name';
  const label=el('label','Должность');label.htmlFor='position';position=el('select');position.id='position';position.required=true;
  const empty=el('option','Выберите должность');empty.value='';position.append(empty);
  for(const [id,text]of Object.entries(positions)){const option=el('option',text);option.value=id;position.append(option);}f.append(label,position);
  const notice=el('p','','fine');position.onchange=()=>{notice.textContent=position.value&&position.value!=='operator'?'Тесты для этой должности готовятся. Сейчас доступны тесты операторов-контролёров.':'';};f.append(notice);
 }
 const submit=el('button',admin?'Войти в кабинет →':'Продолжить →','full');submit.type='submit';f.append(submit,el('p',admin?'Доступ к результатам ограничен паролем.':'ФИО, должность и ответы сохраняются для проверки руководителем. Пароль сотруднику не нужен.','fine'));
 f.onsubmit=e=>{e.preventDefault();action(async()=>{auth=await api('/api/login',admin?{role:'admin',password:pass.value}:{role:'employee',employee:name.value,position:position.value});document.getElementById('logout').hidden=false;if(admin)await dashboard();else{attempt=await api('/api/current');if(!attempt||attempt.finished)return chooseModule();renderAttempt();}},submit);};hero.append(intro,f);app.append(hero);
}
function questionImage(parent,q){
 if(!q.image)return;
 const figure=el('figure',undefined,'question-figure'),img=el('img');img.src=q.image;img.alt=q.image_caption||'Иллюстрация к вопросу';img.loading='lazy';
 const zoom=button('Увеличить схему / фото',()=>{const d=el('dialog',undefined,'image-dialog'),full=el('img');full.src=q.image;full.alt=img.alt;d.append(button('Закрыть ×',()=>d.close(),'quiet'),full,el('p',img.alt,'fine'));d.addEventListener('close',()=>d.remove());document.body.append(d);d.showModal();});
 img.onclick=()=>zoom.click();figure.append(img,el('figcaption',img.alt,'fine'),zoom);parent.append(figure);
}
function optionPhoto(option){
 if(!option.image)return null;
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),region=option.image_region||[0,0,1,1];
 svg.setAttribute('viewBox',region.join(' '));svg.setAttribute('class','option-photo');svg.setAttribute('aria-hidden','true');
 const img=document.createElementNS(svg.namespaceURI,'image');img.setAttribute('href',option.image);img.setAttribute('width','1');img.setAttribute('height','1');img.setAttribute('preserveAspectRatio','none');svg.append(img);return svg;
}
function renderAttempt(){
 app.classList.remove('module-selection');
 document.body.classList.remove('home-background');stopTimer();if(attempt.finished)return result();app.innerHTML='';const wrap=el('section',undefined,'test-wrap');const top=el('div',undefined,'test-top');top.append(el('span',attempt.attraction_name+' · Проверка знаний'),el('span',`${attempt.answered+1} из ${attempt.total}`));const progress=el('div',undefined,'progress'),fill=el('span');fill.style.width=(attempt.answered/attempt.total*100)+'%';progress.append(fill);
 const card=el('form',undefined,'card'),q=attempt.question;card.append(el('span',q.options.length?'Выберите один ответ':'Практическая ситуация','pill'),el('h2',q.question,'question'));questionImage(card,q);let answerBox;
 if(q.options.length){for(const o of q.options){const label=el('label',undefined,'option'),radio=el('input');radio.type='radio';radio.name='answer';radio.value=o.id;radio.required=true;const copy=el('span',undefined,'option-copy');copy.append(el('span',o.text));const photo=optionPhoto(o);if(photo)copy.append(photo);label.append(radio,el('b',o.id),copy);card.append(label);}}
 else{const label=el('label','Ваши действия');label.htmlFor='free-answer';answerBox=el('textarea');answerBox.id='free-answer';answerBox.maxLength=4000;answerBox.required=true;answerBox.placeholder='Опишите действия своими словами…';card.append(label,answerBox,el('p','Ответ проверит руководитель по критериям банка вопросов.','fine'));}
 const toolbar=el('div',undefined,'toolbar');toolbar.append(el('span','Ответы сохраняются после отправки','fine'));const submit=el('button',attempt.answered===attempt.total-1?'Завершить проверку →':'Сохранить и продолжить →');submit.type='submit';toolbar.append(submit);card.append(toolbar);card.onsubmit=e=>{e.preventDefault();action(async()=>{const answer=answerBox?answerBox.value:new FormData(card).get('answer');attempt=await api('/api/answer',{attempt:attempt.id,question:q.id,answer});renderAttempt();window.scrollTo(0,0);},submit);};const clock=el('div','','test-timer');clock.setAttribute('role','timer');clock.setAttribute('aria-label','Оставшееся время');
 const end=performance.now()+attempt.remaining*1000;let syncing=false;
 const tick=()=>{const remaining=Math.max(0,Math.ceil((end-performance.now())/1000));clock.textContent='Осталось '+duration(remaining);clock.classList.toggle('urgent',remaining<=60);if(!remaining&&!syncing){syncing=true;submit.disabled=true;api('/api/current').then(a=>{attempt=a;renderAttempt();}).catch(e=>{showError(e.message);syncing=false;});}};
 if(attempt.remaining!==null){timer=setInterval(tick,1000);tick();}else clock.textContent='Старая попытка без лимита времени';
 wrap.append(top,clock,progress,card,el('p',attempt.employee+' · Версия банка '+attempt.version,'fine'));app.append(wrap);
}
function result(){title(attempt.timed_out?'Время истекло':'Проверка завершена',attempt.employee+' · '+attempt.attraction_name);app.append(el('p',`Время прохождения: ${duration(attempt.duration)}${attempt.timed_out?' · Время теста исчерпано. Неотправленные ответы — 0 баллов.':''}`,'muted'));const stats=el('div',undefined,'stats');for(const [v,t] of [[`${attempt.correct}/${attempt.evaluated}`,'правильных среди оценённых'],[attempt.pending,'ответов на проверке'],[`${attempt.percent??0}%`,'результат по оценённым вопросам']]){const s=el('div',undefined,'stat');s.append(el('b',v),el('span',t));stats.append(s);}app.append(stats,el('p',attempt.pending?'Это предварительный результат. Ситуационные ответы ожидают проверки руководителем.':'Все ответы оценены. При необходимости обсудите ошибки с руководителем.','muted'));
 const card=el('section',undefined,'card');card.append(el('h2','Разбор ответов'));for(const [i,d]of attempt.details.entries()){const details=el('details');details.append(el('summary',`${i+1}. ${d.question}`));questionImage(details,d);const chosen=d.options.find(o=>o.id===d.answer);const expected=d.options.find(o=>o.id===d.expected);details.append(el('p','Ваш ответ: '+(chosen?chosen.id+'. '+chosen.text:(d.answer||'Не отправлен — 0 баллов')),'answer-text'),el('p','Эталон: '+(expected?expected.id+'. '+expected.text:d.expected)),el('p',d.source,'fine'));if(d.review)details.append(el('p',`Оценка: ${d.review.score}/1. ${d.review.note}`));card.append(details);}card.append(button('Обновить результат',async()=>{attempt=await api('/api/current');result();},'quiet'),button('Новая попытка',async()=>{chooseModule(attempt.employee);},'quiet'));app.append(card);}
function formatDate(n){return n?new Date(n*1000).toLocaleString('ru-RU',{timeZone:'Europe/Moscow'}):'—';}
function analyticsCharts(data,selected,services){
 const grid=el('div',undefined,'analytics-charts');
 const states=[['passed','Успешно','#248362'],['failed','Ниже порога','#d96b51'],['pending','На проверке','#dfa536'],['active','В процессе','#7c92aa']];
 const distribution=el('section',undefined,'card chart-card');distribution.append(el('h3','Статусы всех попыток'));
 const total=selected.attempts,ring=el('div',undefined,'chart-ring-wrap');
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 200 200');svg.setAttribute('class','chart-ring');svg.setAttribute('role','img');
 svg.setAttribute('aria-label',total?states.map(([key,label])=>`${label}: ${selected[key]}`).join('; '):'Попыток пока нет');
 const circle=(color,width)=>{const c=document.createElementNS(svg.namespaceURI,'circle');c.setAttribute('cx','100');c.setAttribute('cy','100');c.setAttribute('r','76');c.setAttribute('fill','none');c.setAttribute('stroke',color);c.setAttribute('stroke-width',width);return c;};
 svg.append(circle('#e9efec','23'));let offset=0;const length=2*Math.PI*76;
 if(total)for(const [key,label,color]of states){const value=selected[key];if(!value)continue;const c=circle(color,'23');c.setAttribute('stroke-dasharray',`${value/total*length} ${length}`);c.setAttribute('stroke-dashoffset',String(-offset));c.setAttribute('transform','rotate(-90 100 100)');const title=document.createElementNS(svg.namespaceURI,'title');title.textContent=`${label}: ${value} (${Math.round(value/total*100)}%)`;c.append(title);svg.append(c);offset+=value/total*length;}
 const center=el('div',undefined,'chart-ring-center');center.append(el('b',total),el('span','попыток'));ring.append(svg,center);distribution.append(ring);
 const legend=el('div',undefined,'chart-legend');for(const [key,label,color]of states){const row=el('div'),dot=el('span',undefined,'chart-dot');dot.style.backgroundColor=color;row.append(dot,el('span',label),el('b',`${selected[key]} · ${total?Math.round(selected[key]/total*100):0}%`));legend.append(row);}distribution.append(legend);if(!total)distribution.append(el('p','Диаграмма появится после первой попытки.','fine'));grid.append(distribution);
 const comparison=el('section',undefined,'card chart-card');comparison.append(el('h3','Результаты по службам'),el('p','Доля успешных среди полностью проверенных попыток.','fine'));
 for(const service of services){const row=el('div',undefined,'chart-service');row.append(el('strong',service.name));const line=el('div',undefined,'chart-value-line');line.append(el('span',`Успешно ${service.passed} из ${service.verified}`),el('b',service.pass_rate===null?'Нет проверенных':service.pass_rate+'%'));const track=el('div',undefined,'chart-track');track.setAttribute('role','img');track.setAttribute('aria-label',`${service.name}: ${service.pass_rate===null?'нет проверенных попыток':service.pass_rate+'% успешных'}`);if(service.verified){const fill=el('span',undefined,'chart-fill');fill.style.width=service.pass_rate+'%';track.append(fill);}row.append(line,track,el('p',`Средний результат: ${service.average===null?'—':service.average+'%'} · На проверке: ${service.pending}`,'fine'));comparison.append(row);}
 comparison.append(el('p',`Порог успеха — ${data.pass_percent}%. Непроверенные ответы не влияют на успешность и средний результат.`,'fine'));grid.append(comparison);
 return grid;
}
function renderAnalytics(data){
 const section=el('section',undefined,'analytics');
 section.append(el('h2','Аналитика знаний'),el('p',`За всё время · Успешно: от ${data.pass_percent}% после полной проверки. На проверке и в процессе — отдельно.`,'muted'));
 const summary=data.overall,stats=el('div',undefined,'analytics-stats');
 for(const [value,label]of [[summary.employees,'Сотрудников завершили тесты'],[summary.completed,'Завершённых попыток'],[summary.passed,'Успешных попыток'],[summary.failed,'Ниже порога'],[summary.pending,'Ожидают проверки'],[summary.active,'В процессе']]){
  const item=el('div',undefined,'analytics-stat');item.append(el('b',value),el('span',label));stats.append(item);
 }
 section.append(stats,el('p',`Успешность проверенных попыток: ${summary.pass_rate===null?'—':summary.pass_rate+'%'} · Средний результат: ${summary.average===null?'—':summary.average+'%'} · Сотрудников хотя бы с одним успешным тестом: ${summary.successful_employees}`,'fine'));
 const label=el('label','Показать службу');label.htmlFor='analytics-service';const select=el('select');select.id=label.htmlFor;
 for(const [id,name]of [['all','Все службы'],...data.services.map(s=>[s.id,s.name])]){const option=el('option',name);option.value=id;select.append(option);}
 section.append(label,select);const detail=el('div');section.append(detail);
 function ranking(parent,title,people,kind){
  const card=el('section',undefined,'card ranking '+kind);card.append(el('h3',title));
  if(!people.length)card.append(el('p','Пока нет сотрудников с такими результатами.','muted'));
  for(const p of people){const row=el('div',undefined,'ranking-row'),copy=el('div');copy.append(el('strong',p.employee),el('p',`${p.position_name} · Тестов: ${p.tests} · Успешно: ${p.passed_tests}`,'fine'));row.append(copy,el('b',p.percent+'%'));card.append(row);}
  parent.append(card);
 }
 function draw(){
  detail.replaceChildren();const filtered=data.services.filter(s=>select.value==='all'||s.id===select.value);
  const scroll=el('div',undefined,'card scroll'),table=el('table'),thead=el('thead'),tr=el('tr');
  for(const text of ['Служба','Сотрудников¹','Завершено²','Успешно²','Ниже порога²','На проверке²','В процессе²','Успешность','Средний балл'])tr.append(el('th',text));thead.append(tr);table.append(thead);const body=el('tbody');
  for(const s of filtered){const row=el('tr');for(const value of [s.name,s.employees,s.completed,s.passed,s.failed,s.pending,s.active,s.pass_rate===null?'—':s.pass_rate+'%',s.average===null?'—':s.average+'%'])row.append(el('td',value));body.append(row);}table.append(body);scroll.append(table);detail.append(scroll,el('p','¹ Уникальные ФИО среди завершивших. ² Количество попыток. Служба определяется по выбранной должности.','fine'));
  const selected=select.value==='all'?data.overall:data.services.find(s=>s.id===select.value),ranks=el('div',undefined,'analytics-rankings');
  detail.prepend(analyticsCharts(data,selected,filtered));
  ranking(ranks,`Высокие результаты · от ${data.pass_percent}%`,selected.strong,'strong-results');ranking(ranks,`Нужно повторное обучение · ниже ${data.pass_percent}%`,selected.weak,'weak-results');detail.append(ranks);
 }
 select.onchange=draw;draw();section.append(el('p','Рейтинг: до 5 сотрудников в каждой группе. Учитывается последняя полностью проверенная попытка по каждому тесту и должности; затем — доля правильных ответов по этим тестам. ФИО с разным регистром и лишними пробелами объединяются. При совпадении ФИО результаты могут объединяться. Это результаты тестирования, а не оценка работы сотрудника.','fine'));app.append(section);
}
function confirmDeleteAttempt(a){
 const d=el('dialog',undefined,'delete-dialog'),heading=el('h2','Удалить результат?');heading.id='delete-heading';d.setAttribute('aria-labelledby',heading.id);
 d.append(heading,el('p',a.employee+' · '+a.attraction_name),el('p',positions[a.position]+' · '+formatDate(a.started),'fine'),el('p','Будут безвозвратно удалены эта попытка, ответы и оценки. Результат исчезнет из аналитики и выгрузки. Другие попытки сотрудника сохранятся.'));
 const controls=el('div',undefined,'delete-controls'),cancel=button('Отмена',()=>d.close(),'quiet'),confirm=button('Удалить результат',async()=>{await api('/api/admin/delete-attempt',{attempt:a.id,confirmation:a.id});d.close();await dashboard();},'danger');
 controls.append(cancel,confirm);d.append(controls);d.addEventListener('close',()=>d.remove());document.body.append(d);d.showModal();cancel.focus();
}
async function dashboard(){
 const [rows,analytics]=await Promise.all([api('/api/admin/attempts'),api('/api/admin/analytics')]);title('Результаты команды','Все аттракционы · Время указано по Москве');const header=el('div',undefined,'admin-head');header.append(el('p',`${rows.length} последних попыток · свободные ответы проверяются вручную`,'muted'));const link=el('a','Скачать все результаты · CSV','button');link.href='/api/admin/export';link.download='cpkio-results.csv';header.append(link);const trainingLink=el('a','Управление учебными материалами','button quiet');trainingLink.href='/#training';header.append(trainingLink);app.append(header);renderAnalytics(analytics);
 if(!rows.length){app.append(el('div','Попыток пока нет. Передайте сотрудникам адрес сайта.','card empty'));return;}
 const scroll=el('div',undefined,'card scroll'),table=el('table'),head=el('tr');for(const t of ['Сотрудник','Должность','Аттракцион','Начало','Время','Статус','Результат','Проверка'])head.append(el('th',t));table.append(head);
 for(const a of rows){const tr=el('tr');for(const t of [a.employee,a.position_name,a.attraction_name,formatDate(a.started),duration(a.duration),!a.finished?'В процессе':a.timed_out?(a.pending?'Время истекло · на проверке':'Время истекло'):a.pending?'Ожидает проверки':'Проверено',a.finished?`${a.correct}/${a.evaluated}`:'—'])tr.append(el('td',t));const cell=el('td');if(a.finished)cell.append(button(a.pending?`Проверить (${a.pending})`:'Открыть',()=>review(a.id),'quiet'),button('Удалить',()=>confirmDeleteAttempt(a),'quiet danger-text'));tr.append(cell);table.append(tr);}scroll.append(table);app.append(scroll);
}
async function review(id){const a=await api('/api/admin/attempt/'+id);title(a.employee,a.attraction_name+' · Попытка '+a.id+' · Банк '+a.version);app.append(button('← Все результаты',dashboard,'quiet'));if(a.questionnaire&&Object.keys(a.questionnaire).length){const fields=await api('/api/questionnaire-fields'),survey=el('section',undefined,'card');survey.append(el('h2','Анкета сотрудника'));const list=el('dl',undefined,'questionnaire-answers');for(const field of fields){if(field.key.startsWith('parent_'))continue;list.append(el('dt',field.label),el('dd',a.questionnaire[field.key]||'—'));}if(a.questionnaire.parents||Object.keys(a.questionnaire).some(k=>k.startsWith('parent_'))){const parents=parentTable();for(const [key,cell] of Object.entries(parents.cells))cell.textContent=a.questionnaire[key]||'—';list.append(el('dt','Контактные данные родителей'));const parentAnswer=el('dd');if(a.questionnaire.parents)parentAnswer.append(el('p',a.questionnaire.parents));else parentAnswer.append(parents.table);list.append(parentAnswer);}if(a.questionnaire.personal_data_consent?.accepted){const consent=a.questionnaire.personal_data_consent;list.append(el('dt','Согласие на обработку персональных данных'),el('dd','Подтверждено '+formatDate(consent.accepted_at)+' · Версия документа: '+consent.version));}survey.append(list);app.append(survey);}else app.append(el('p','Анкета отсутствует: результат сохранён до введения обязательной анкеты.','fine'));
 for(const q of a.questions){const card=el('section',undefined,'card review');card.append(el('h3',q.question));questionImage(card,q);const given=a.answers[q.id];const opt=q.options.find(x=>x.id===given);card.append(el('p','Ответ сотрудника: '+(opt?opt.id+'. '+opt.text:(given||'Не отправлен — 0 баллов')),'answer-text'));const expected=q.options.find(x=>x.id===q.answer);card.append(el('p','Эталон: '+(expected?expected.id+'. '+expected.text:q.criteria)),el('p',q.source,'fine'));
 if(!q.options.length&&given){const f=el('form'),old=a.reviews[q.id];const l=el('label','Обоснование оценки');l.htmlFor='note-'+q.id;const note=el('textarea');note.id=l.htmlFor;note.maxLength=2000;note.required=true;note.value=old?.note||'';f.append(l,note);const sl=el('label','Оценка');sl.htmlFor='score-'+q.id;const select=el('select');select.id=sl.htmlFor;for(const [v,t] of [['','Выберите оценку'],['1','1 — соответствует критериям'],['0','0 — не соответствует критериям']]){const o=el('option',t);o.value=v;select.append(o);}select.value=old?String(old.score):'';select.required=true;f.append(sl,select);const save=el('button',old?'Обновить оценку':'Сохранить оценку','full');save.type='submit';f.append(save);f.onsubmit=e=>{e.preventDefault();action(async()=>{await api('/api/admin/review',{attempt:id,question:q.id,score:Number(select.value),note:note.value});await review(id);},save);};card.append(f);}app.append(card);}}
document.getElementById('logout').onclick=()=>action(async()=>{await api('/api/logout',{});stopTimer();auth={};attempt=null;document.getElementById('logout').hidden=true;login();});

function mainModuleIcon(kind){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 48 48');svg.setAttribute('aria-hidden','true');svg.setAttribute('fill','none');svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','2.5');svg.setAttribute('stroke-linecap','round');svg.setAttribute('stroke-linejoin','round');
 const shapes=kind==='qualification'?['M24 4 42 11v12c0 10-8 17-18 22C14 40 6 33 6 23V11Z','M15 24l6 6 12-13']:kind==='training'?['M24 12C18 7 10 7 5 9v28c6-2 13-2 19 3 6-5 13-5 19-3V9c-5-2-13-2-19 3Z','M24 12v28','M11 16h7M11 23h7M30 16h7M30 23h7']:['M31 37H9V5h30v24','M16 13h16M16 20h12','M24 28l4 4 7-8','M37 29l3 6 6 1-4 5 1 6-6-3-6 3 1-6-4-5 6-1Z'];
 for(const d of shapes){const p=document.createElementNS(svg.namespaceURI,'path');p.setAttribute('d',d);svg.append(p);}return svg;
}
function mainModules(){
 title('Центр обучения сотрудников');document.body.classList.add('module-hub-background');app.classList.add('module-hub');
 const eyebrow=app.querySelector('.eyebrow'),hubLogo=el('img',undefined,'hub-park-logo');hubLogo.src='/park-logo.png';hubLogo.alt='ЦПКиО г. Волгограда';hubLogo.width=180;hubLogo.height=116;eyebrow.replaceChildren(hubLogo);
 app.append(el('p','Выберите модуль для работы','muted hub-intro'));
 const grid=el('div',undefined,'main-module-grid');
 for(const [id,name,description]of [['qualification','Требования к квалификации обслуживающего персонала аттракциона','Квалификационные требования к персоналу'],['training','Обучение','Учебные материалы и подготовка сотрудников'],['attestation','Аттестация','Проверка знаний по вашей должности']]){
  const card=button('',()=>{location.hash=id;},'main-module-card '+id),icon=el('span',undefined,'main-module-icon');
  icon.append(mainModuleIcon(id));card.append(icon,el('strong',name),el('span',description,'main-module-description'),el('span','Открыть модуль →','main-module-link'));grid.append(card);
 }
 app.append(grid,el('p','ООО «Парк». Все права защищены','hub-copyright'));
}
const trainingTopics=[["safe-operation","Требования по безопасной эксплуатации аттракционов"],["emergencies","Действия в нештатных ситуациях, наступивших в момент эксплуатации аттракционов"],["accessibility","Требования к обеспечению доступа инвалидов к аттракционам"]];
function trainingModule(){
 title('Обучение','Учебные материалы и подготовка сотрудников');
 const layout=el('div',undefined,'qualification-layout training-layout'),law=el('section',undefined,'card qualification-content');
 law.append(el('h2','Правовая основа'),el('p','Федеральный закон от 02.11.2026 № 343-ФЗ «Об аттракционах»','qualification-source'),el('h3','Статья 17. Организация обучения и организация аттестации обслуживающего персонала аттракциона'));
 const quote=el('blockquote',undefined,'qualification-law'),points=[[{"text":"1. Квалификация обслуживающего персонала аттракциона должна соответствовать требованиям к квалификации обслуживающего персонала аттракциона, указанным в эксплуатационной документации аттракциона. В случае отсутствия в эксплуатационной документации аттракциона требований к квалификации обслуживающего персонала аттракциона требования к квалификации обслуживающего персонала аттракциона определяются должностными обязанностями на конкретном рабочем месте, а также должностными инструкциями, разработанными эксплуатантом аттракциона. ","bold":false}],[{"text":"2. ","bold":false},{"text":"Обслуживающий персонал аттракциона перед допуском к работе с аттракционом должен быть обучен безопасной эксплуатации аттракциона, действиям в нештатных ситуациях, наступивших в момент эксплуатации аттракциона, действиям по обеспечению доступа инвалидов к аттракционам","bold":true},{"text":" и быть аттестованным. Обязанности по организации обучения и организации аттестации обслуживающего персонала аттракциона лежат на эксплуатанте аттракциона. Аттестация обслуживающего персонала аттракциона может быть проведена эксплуатантом аттракциона. ","bold":false}],[{"text":"3. Эксплуатант аттракциона самостоятельно определяет возможные формы и методы обучения обслуживающего персонала аттракциона, а также место и срок обучения. ","bold":false}],[{"text":"4. Сведения об обучении обслуживающего персонала аттракциона работе с аттракционом и об аттестации обслуживающего персонала аттракциона фиксируются эксплуатантом аттракциона в журнале учета ежедневного допуска аттракциона к эксплуатации. ","bold":false}]];
 for(const runs of points){const paragraph=el('p');for(const run of runs){if(run.bold)paragraph.append(el('strong',run.text));else paragraph.append(document.createTextNode(run.text));}quote.append(paragraph);}
 law.append(quote);
 const materials=el('section',undefined,'card qualification-attractions');materials.append(el('h2','Учебные материалы'));
 const list=el('div',undefined,'training-topic-list');
 for(const [i,[id,name]]of trainingTopics.entries()){const item=button('',()=>{location.hash='training/'+id;},'training-topic-button');item.append(el('span',String(i+1).padStart(2,'0'),'training-topic-number'),el('strong',name),el('span','→','training-topic-arrow'));list.append(item);}materials.append(list);
 layout.append(law,materials);app.append(button('← К выбору модуля',()=>{location.hash='';},'quiet'),layout);
}
async function qualificationModule(){
 const review=await api('/api/qualification-requirements');
 title('Требования к квалификации обслуживающего персонала аттракциона');
 const content=el('section',undefined,'card qualification-content');
 content.append(el('h2','Правовая основа'),el('p',"Федеральный закон от 02.11.2026 № 343-ФЗ «Об аттракционах»",'qualification-source'),el('h3',"Статья 17. Организация обучения и организация аттестации обслуживающего персонала аттракциона"));
 const quote=el('blockquote',undefined,'qualification-law');
 const points=["1. Квалификация обслуживающего персонала аттракциона должна соответствовать требованиям к квалификации обслуживающего персонала аттракциона, указанным в эксплуатационной документации аттракциона. В случае отсутствия в эксплуатационной документации аттракциона требований к квалификации обслуживающего персонала аттракциона требования к квалификации обслуживающего персонала аттракциона определяются должностными обязанностями на конкретном рабочем месте, а также должностными инструкциями, разработанными эксплуатантом аттракциона.","2. Обслуживающий персонал аттракциона перед допуском к работе с аттракционом должен быть обучен безопасной эксплуатации аттракциона, действиям в нештатных ситуациях, наступивших в момент эксплуатации аттракциона, действиям по обеспечению доступа инвалидов к аттракционам и быть аттестованным. Обязанности по организации обучения и организации аттестации обслуживающего персонала аттракциона лежат на эксплуатанте аттракциона. Аттестация обслуживающего персонала аттракциона может быть проведена эксплуатантом аттракциона.","3. Эксплуатант аттракциона самостоятельно определяет возможные формы и методы обучения обслуживающего персонала аттракциона, а также место и срок обучения.","4. Сведения об обучении обслуживающего персонала аттракциона работе с аттракционом и об аттестации обслуживающего персонала аттракциона фиксируются эксплуатантом аттракциона в журнале учета ежедневного допуска аттракциона к эксплуатации."];
 points.forEach((text,i)=>{const paragraph=el('p');if(i===0)paragraph.append(el('strong',text));else paragraph.textContent=text;quote.append(paragraph);});
 content.append(quote);
 const layout=el('div',undefined,'qualification-layout'),attractions=el('section',undefined,'card qualification-attractions');
 attractions.append(el('h2','Информация по аттракционам'));
 const label=el('label','Выберите аттракцион');label.htmlFor='qualification-attraction';
 const select=el('select');select.id=label.htmlFor;
 const placeholder=el('option','Выберите аттракцион');placeholder.value='';select.append(placeholder);for(const attraction of attractionDirectory){const option=el('option',attraction.label);option.value=attraction.id;select.append(option);}select.value='drop-tower';
 const example=el('section',undefined,'qualification-example');
 const roles=[['mechanic','Механик'],['electrician','Электрик'],['operator','Оператор']];
 const instructions={"mechanic":[{"id":"mechanic","title":"Должностная инструкция механика","filename":"ДИ механика ООО Парк+.docx"},{"id":"lead-mechanic","title":"Должностная инструкция ведущего механика","filename":"ДИ ведущего механика ООО Парк+.docx"}],"electrician":[{"id":"technician-electrician","title":"Должностная инструкция техника-электрика","filename":"ДИ техник-электрик ООО Парк+.doc"},{"id":"power-engineer","title":"Должностная инструкция энергетика","filename":"ДИ энергетик ООО Парк+.doc"}],"operator":[{"id":"operator","title":"Должностная инструкция оператора-контролёра","filename":"ДИ оператор-контролер ООО Парк+.docx"},{"id":"senior-operator","title":"Должностная инструкция старшего оператора","filename":"ДИ старший оператор ООО Парк+.docx"}]};
 function entryList(entries){const list=el('ul',undefined,'qualification-requirement-list');for(const entry of entries){const item=el('li');item.append(el('span',entry.text));if(entry.refs?.length)item.append(el('span',' ['+entry.refs.map(ref=>ref.replace('e','')).join(', ')+']','qualification-reference'));list.append(item);}return list;}
 function evidenceBlock(record){
  const details=el('details',undefined,'qualification-evidence');details.append(el('summary','Основания: документ, разделы и страницы'),el('p',record.source,'qualification-source-name'),el('p',record.page_note,'fine'));
  for(const [i,evidence] of record.evidence.entries()){details.append(el('h4','['+(i+1)+'] '+evidence.section+' · стр. '+evidence.pages.join(', ')));for(const excerpt of evidence.excerpts)details.append(el('p','Стр. '+excerpt.page+': «'+excerpt.text+'»','qualification-excerpt'));}
  return details;
 }
 function showAttraction(){
  const selected=attractionDirectory.find(a=>a.id===select.value);example.hidden=!selected;example.replaceChildren();if(!selected)return;
  const record=review.records.find(r=>r.attraction_ids.includes(selected.id));
  const confirmed=record?.status==='confirmed';
  example.append(el('p',confirmed?'Требования подтверждены документом':record?'Источник ограничен — требования не установлены':'Документ не предоставлен или не сопоставлен','qualification-status'+(confirmed?' confirmed':' pending')));
  const table=el('table',undefined,'qualification-table'),head=el('thead'),headRow=el('tr');
  table.append(el('caption','Требования к квалификации обслуживающего персонала аттракциона'));
  for(const text of ['Аттракцион',...roles.map(r=>r[1])]){const th=el('th',text);th.scope='col';headRow.append(th);}head.append(headRow);table.append(head);
  const body=el('tbody'),rows=[];
  if(!confirmed){const row=el('tr'),cell=el('td',record?record.note:'Соответствующая эксплуатационная документация не предоставлена либо её связь с этим объектом не подтверждена. Наличие или отсутствие требований к квалификации не установлено. Формулировка «требования не установлены; определяются должностными инструкциями» без проверки РЭ не применяется.');cell.colSpan=3;row.append(cell);rows.push(row);}
  else{
   if(record.common.length){const row=el('tr'),cell=el('td');cell.colSpan=3;cell.append(el('strong','Общие требования'),entryList(record.common));row.append(cell);rows.push(row);}
   if(roles.some(([role])=>record.roles[role].length)||!record.common.length){
    const row=el('tr');for(const [role,title]of roles){const cell=el('td');if(record.roles[role].length)cell.append(entryList(record.roles[role]));else cell.append(el('p',record.common.length?'Применяются общие требования РЭ. Дополнительные требования отдельно для этой должности в предоставленном документе не выявлены; они определяются должностной инструкцией.':'В предоставленном документе отдельные требования к квалификации этой должности не выявлены; требования определяются должностными обязанностями и должностной инструкцией ООО «Парк».','qualification-role-fallback'));row.append(cell);}rows.push(row);
   }
  }
  const downloads=el('tr');
  for(const [role]of roles){const cell=el('td');for(const doc of instructions[role]){const file=el('div',undefined,'qualification-instruction'),link=el('a','Скачать · '+doc.filename.split('.').pop().toUpperCase(),'button quiet qualification-file');link.href='/api/job-instructions/'+doc.id;link.download=doc.filename;link.title=doc.filename;file.append(el('span',doc.title,'qualification-file-title'),link);cell.append(file);}downloads.append(cell);}rows.push(downloads);
  const name=el('th',selected.name);name.scope='rowgroup';name.rowSpan=rows.length;rows[0].prepend(name);body.append(...rows);table.append(body);
  const scroll=el('div',undefined,'qualification-table-scroll');scroll.append(table);example.append(scroll);
  if(record){if(confirmed&&record.note)example.append(el('p',record.note,'qualification-review-note'));example.append(evidenceBlock(record));}
 }
 const unassigned=review.records.filter(r=>!r.attraction_ids.length),unmatched=el('details',undefined,'qualification-unmatched');
 unmatched.append(el('summary','Документы, требующие сопоставления с перечнем ('+unassigned.length+')'));
 for(const record of unassigned){const section=el('section',undefined,'qualification-unmatched-item');section.append(el('h3',record.source),el('p',record.note,'qualification-review-note'));if(record.common.length)section.append(el('h4','Найдено в документе'),entryList(record.common));for(const [role,title]of roles)if(record.roles[role].length)section.append(el('h4',title),entryList(record.roles[role]));section.append(evidenceBlock(record));unmatched.append(section);}
 select.onchange=showAttraction;showAttraction();
 attractions.append(label,select,example,unmatched);layout.append(content,attractions);
 app.append(button('← К выбору модуля',()=>{location.hash='';},'quiet'),layout);
}
async function trainingTopicModule(id,openAttraction=null){
 const topic=trainingTopics.find(([key])=>key===id);if(!topic)return trainingModule();
 const materials=await api('/api/training-materials');
 title(topic[1],'Обучение сотрудников');
 app.append(button('← К направлениям обучения',()=>{location.hash='training';},'quiet'));
 const content=el('section',undefined,'card');content.append(el('h2','Учебные материалы'),el('p','Выберите аттракцион и раскройте раздел с материалами.','muted'));
 const management=el('section',undefined,'training-management');
 if(auth.role!=='admin'){
  const login=el('form');login.hidden=true;const password=input(login,'Пароль руководителя','password','training-admin-password');password.autocomplete='current-password';
  const submit=el('button','Войти для загрузки','button');submit.type='submit';login.append(submit);
  login.onsubmit=e=>{e.preventDefault();action(async()=>{auth=await api('/api/login',{role:'admin',password:password.value});await trainingTopicModule(id);},submit);};
  management.append(button('Управление материалами',()=>{login.hidden=!login.hidden;},'quiet'),login);
 }else management.append(el('p','Режим руководителя: можно добавлять и удалять материалы.','fine'));
 content.append(management);
 const label=el('label','Поиск аттракциона');label.htmlFor='training-attraction-search';const search=el('input');search.id=label.htmlFor;search.type='search';search.placeholder='Название аттракциона';
 const count=el('p',undefined,'fine'),list=el('div',undefined,'training-materials-list');content.append(label,search,count,list);
 const cards=[];
 for(const attraction of attractionDirectory){
  const section=el('details',undefined,'card training-attraction-section'),files=materials.filter(m=>m.topic===id&&m.attraction===attraction.id);
  section.open=attraction.id===openAttraction;section.append(el('summary',attraction.label+' · '+files.length+' '+(files.length===1?'файл':'файлов')));
  const body=el('div');body.append(el('h3',attraction.name));
  if(!files.length)body.append(el('p','Материалы пока не загружены.','muted'));
  for(const file of files){const row=el('div',undefined,'training-material-file'),link=el('a','Скачать','button quiet');link.href='/api/training-materials/'+file.id;link.download=file.filename;
   row.append(el('h4',file.title),el('p',file.filename+' · '+(file.size/1024/1024<1?Math.ceil(file.size/1024)+' КБ':(file.size/1024/1024).toFixed(1)+' МБ'),'fine'),link);
   if(auth.role==='admin'){const confirm=el('div');confirm.hidden=true;confirm.append(el('p','Удалить файл «'+file.filename+'»?'),button('Да, удалить',async()=>{await api('/api/admin/training-materials/delete',{id:file.id,confirmation:file.id});await trainingTopicModule(id,attraction.id);},'quiet danger-text'),button('Отмена',()=>{confirm.hidden=true;},'quiet'));row.append(button('Удалить',()=>{confirm.hidden=false;},'quiet danger-text'),confirm);}
   body.append(row);
  }
  if(auth.role==='admin'){
   const form=el('form');form.append(el('h4','Загрузить учебный материал'));const name=input(form,'Название материала (необязательно)','text','material-title-'+attraction.id);name.required=false;name.maxLength=200;
   const fileLabel=el('label','Файл'),fileInput=el('input');fileInput.type='file';fileInput.id='material-file-'+attraction.id;fileInput.required=true;fileInput.accept='.pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.jpg,.jpeg,.png,.txt';fileLabel.htmlFor=fileInput.id;
   const submit=el('button','Загрузить файл','button');submit.type='submit';const status=el('p',undefined,'fine');status.setAttribute('role','status');
   form.append(fileLabel,fileInput,el('p','PDF, Word, PowerPoint, Excel, JPG, PNG, TXT · до 20 МБ на файл','fine'),submit,status);
   form.onsubmit=e=>{e.preventDefault();action(async()=>{const file=fileInput.files[0];if(!file)throw Error('Выберите файл');if(file.size>20*1024*1024||!file.size)throw Error('Размер файла: от 1 байта до 20 МБ');status.textContent='Загрузка…';try{const encoded=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(Error('Не удалось прочитать файл'));reader.readAsDataURL(file);});await api('/api/admin/training-materials/upload',{topic:id,attraction:attraction.id,filename:file.name,title:name.value,data:encoded});await trainingTopicModule(id,attraction.id);}catch(error){status.textContent='Файл не загружен. '+error.message;throw error;}},submit);};
   body.append(form);
  }
  section.append(body);list.append(section);cards.push([attraction,section]);
 }
 function filter(){let visible=0;for(const [attraction,section]of cards){section.hidden=!attraction.label.toLocaleLowerCase('ru').includes(search.value.trim().toLocaleLowerCase('ru'));if(!section.hidden)visible++;}count.textContent=visible?'Аттракционов: '+visible+' из '+attractionDirectory.length:'По вашему запросу аттракционы не найдены.';}
 search.value='';search.oninput=filter;filter();app.append(content);
}
async function routeMainModule(){
 if(location.pathname==='/admin')return;
 if(location.hash.startsWith('#training/'))return trainingTopicModule(location.hash.slice('#training/'.length));
 if(location.hash==='#training')return trainingModule();
 if(location.hash==='#qualification')return qualificationModule();
 if(location.hash!=='#attestation')return mainModules();
 if(!auth.role||(auth.role==='employee'&&!auth.employee))login();
 else if(auth.role==='admin')await dashboard();
 else{attempt=await api('/api/current');if(attempt)renderAttempt();else chooseModule();}
 app.prepend(button('← К выбору модуля',()=>{location.hash='';},'quiet module-home'));
}
window.addEventListener('hashchange',()=>action(routeMainModule));
action(async()=>{
 modules=await api('/api/modules');auth=await api('/api/me');document.getElementById('logout').hidden=!auth.role;
 if(location.pathname==='/admin'){
  if(auth.role==='admin')return dashboard();
  if(!auth.role)return legacyLogin();
  title('Раздел руководителя','Для просмотра результатов войдите с паролем руководителя.');
  app.append(button('Сменить пользователя',async()=>{await api('/api/logout',{});auth={};login();}));return;
 }
 await routeMainModule();
});

