'use strict';
// Self-paced familiarisation. This module never creates a test attempt.
window.LagunaCourse = (() => {
 const route = '#training/operators/laguna-course';
 const version = '2026-11-30-sessions-v1';
 const sessions = ['10:00–12:00', '13:00–15:00', '16:30–18:30', '20:00–22:00'];
 const topics = [
  ['Подготовка катка к открытию','Перед первым сеансом осмотрите все зоны, устраните опасности, подготовьте инвентарь и проверьте аптечку.'],
  ['Прокат: подготовка и выдача коньков','Четыре оператора проверяют коньки, расстановку, сухость и исправность. Дефектные пары убирают в брак с записью в журнале.'],
  ['Один комплект — один номер','Номера коньков, корзины и места на стеллаже должны совпадать. Заточку ежедневно учитывают с подписями механика и ведущего администратора.'],
  ['Камера хранения и раздевалка','Проверьте чистоту ячеек и работоспособность замков. Ключи выдают и принимают в пункте проката.'],
  ['Вход на каток и помощь в очереди','На входе работают два оператора, с очередью — два промоутера. Оплата и проход контролируются через валидаторы и турникеты.'],
  ['Условия допуска на лёд','Дети от 3 до 12 лет посещают каток с законным представителем. Выход на лёд разрешён только в подходящих коньках и при возможности безопасного катания.'],
  ['Контроль посетителей на льду','На ледовом поле постоянно находится не менее одного уполномоченного оператора. Перед каждым сеансом он заполняет и подписывает журнал контроля.'],
  ['Безопасное движение на льду','Направление движения — против часовой стрелки. Оператор контролирует дистанцию, скорость и соблюдение правил.'],
  ['Что оператор обязан пресекать','Пресекайте опасное поведение, повреждение имущества и нарушения правил. Соблюдайте предусмотренное правилами исключение для собаки-проводника.'],
  ['Выдача помощников фигуриста','Оператор подготавливает фигуры, оформляет оплату, фиксирует время и название при выдаче и контролирует окончание аренды.'],
  ['Помощники фигуриста: безопасное использование','Сидеть можно только на сидячих моделях. Запрещены бросание фигур, взбирание на несидячие модели, столкновения и быстрое катание на сидячих помощниках.'],
  ['Уборка и технические перерывы','Сеансы для посетителей: 10:00–12:00, 13:00–15:00, 16:30–18:30, 20:00–22:00. Уборку пешеходных зон проводят перед сеансами, дополнительную — по решению ведущего администратора. При заливке и техническом перерыве гостей на льду быть не должно.'],
  ['Травма или происшествие','Оператор обеспечивает безопасность, оказывает первую помощь в пределах подготовки и сообщает ведущему администратору. Сопровождение в тёплое помещение возможно только при безопасности перемещения.'],
  ['Информация и оплата дополнительных услуг','Помогайте гостям с навигацией, оплатой и выбором инвентаря. Условия возвратов и льгот приведены на слайде.'],
  ['Закрытие катка','Ведущий администратор организует прекращение допуска, проверку освобождения льда и помещений, обход, уборку и устранение опасностей.'],
  ['Что фиксируем и кто отвечает','Журналы охватывают контроль на льду, брак и заточку коньков, выдачу помощников фигуриста и вызовы экстренных служб. Аптечку проверяют ежедневно.'],
  ['Отключение электричества и эвакуация','При аварии и угрозе безопасности катание прекращают. Персонал организует выход, уведомляет ответственных и при необходимости вызывает экстренные службы.']
 ];
 const total = topics.length + 1;
 const make = (tag, text, cls) => {
  const node = document.createElement(tag);
  if(text !== undefined)node.textContent = text;
  if(cls)node.className = cls;
  return node;
 };
 function control(text, fn, cls='quiet') {
  const node=make('button',text,cls);node.type='button';node.addEventListener('click',fn);return node;
 }
 function progressKey(user) {
  const id=user?.id ?? user?.user_id;
  return id === undefined || id === null ? null : 'cpkio-course:laguna:'+version+':'+String(id);
 }
 function read(user) {
  const key=progressKey(user);if(!key)return {index:0,completed:false};
  try{
   const value=JSON.parse(localStorage.getItem(key)||'null');
   if(!value || !Number.isInteger(value.index) || value.index<0 || value.index>=total)return {index:0,completed:false};
   return {index:value.index,completed:value.completed===true};
  }catch{return {index:0,completed:false};}
 }
 function write(user,state) {
  const key=progressKey(user);if(!key)return;
  try{localStorage.setItem(key,JSON.stringify(state));}catch{/* Reading the course also works without storage. */}
 }
 function sessionList() {
  const list=make('ul',undefined,'laguna-sessions');
  sessions.forEach((value,index)=>{
   const item=make('li');item.append(make('span','Сеанс '+(index+1)),make('strong',value));list.append(item);
  });return list;
 }
 function card(user) {
  const saved=read(user),link=make('a',undefined,'laguna-course-card');
  link.href=route;
  const image=make('img');image.src='/course-laguna-cover.jpg';image.alt='Каток «Лагуна»: инструктор помогает посетителю на льду';image.loading='lazy';image.width=1200;image.height=800;
  const body=make('div',undefined,'laguna-course-card-body');
  body.append(make('span','ОЗНАКОМИТЕЛЬНЫЙ КУРС','laguna-course-label'),make('h2','Каток Лагуна'),make('p','Работа оператора, обслуживание гостей и безопасность. '+total+' слайдов, без тестирования.'));
  body.append(make('span',saved.completed?'Просмотр завершён. Открыть курс':saved.index>0?'Продолжить просмотр':'Открыть курс','laguna-course-card-action'));
  link.append(image,body);return link;
 }
 function render(host,user) {
  const state=read(user),root=make('section',undefined,'laguna-course');
  let index=state.index,ready=false,finished=false;
  const back=make('a','К обучению операторов','button quiet');back.href='#training/operators';
  const intro=make('div',undefined,'laguna-course-intro');
  intro.append(make('p','Ознакомительный курс','laguna-course-label'),make('h2','Порядок работы и безопасность'),make('p','Посмотрите слайд и нажмите «Далее». Можно вернуться к предыдущему материалу. В конце курса не будет тестирования.'));
  const status=make('div',undefined,'laguna-course-status'),counter=make('span');counter.setAttribute('role','status');
  const bar=make('progress');bar.max=total;bar.setAttribute('aria-label','Прогресс просмотра курса');status.append(counter,bar);
  const stage=make('article',undefined,'laguna-course-stage');
  const nav=make('nav',undefined,'laguna-course-nav');nav.setAttribute('aria-label','Навигация по слайдам');
  const previous=control('Назад',()=>show(index-1)),zoom=control('Увеличить слайд',openImage),next=control('Далее',()=>{
   if(!ready || finished)return;
   if(index<total-1)show(index+1);else complete();
  },'laguna-course-next');nav.append(previous,zoom,next);
  const dialog=make('dialog',undefined,'laguna-lightbox');dialog.setAttribute('aria-label','Слайд в полном размере');
  const close=control('Закрыть',()=>{if(dialog.open&&typeof dialog.close==='function')dialog.close();else dialog.removeAttribute('open');zoom.focus();});
  const tools=make('div',undefined,'laguna-lightbox-tools');tools.append(make('span','Слайд в полном размере'),close);
  const enlarged=make('img',undefined,'laguna-lightbox-image');dialog.append(tools,enlarged);
  root.append(back,intro,status,stage,nav,make('p','Можно продолжить просмотр с этого устройства.','fine laguna-course-storage'),dialog);host.append(root);
  root.addEventListener('keydown',event=>{
   if(dialog.open||finished||event.altKey||event.ctrlKey||event.metaKey)return;
   if(event.key==='ArrowRight'&&!next.disabled){event.preventDefault();next.click();}
   if(event.key==='ArrowLeft'&&!previous.disabled){event.preventDefault();previous.click();}
  });
  function imagePath(number){return '/course-laguna-'+String(number).padStart(2,'0')+'.jpg';}
  function openImage() {
   if(index===0||!ready||finished)return;
   enlarged.src=imagePath(index);enlarged.alt=topics[index-1][0];
   if(typeof dialog.showModal==='function')dialog.showModal();else dialog.setAttribute('open','');
   close.focus();
  }
  function show(value) {
   index=Math.max(0,Math.min(total-1,value));ready=false;finished=false;nav.hidden=false;stage.replaceChildren();
   previous.disabled=index===0;zoom.hidden=index===0;zoom.disabled=true;next.hidden=false;next.disabled=true;
   next.textContent=index===total-1?'Завершить ознакомление':'Далее';
   counter.textContent='Слайд '+(index+1)+' из '+total;bar.value=index+1;
   const heading=make('h3',index===0?'Расписание и порядок просмотра':topics[index-1][0]);heading.tabIndex=-1;stage.append(heading);
   if(index===0){
    stage.classList.add('laguna-course-schedule');
    stage.append(make('p','Сеансы для посетителей','laguna-course-schedule-label'),sessionList(),make('p','Перед сеансами персонал готовит объект к работе. Во время заливки и технического перерыва посетителей на льду быть не должно.','laguna-course-note'));
    ready=true;next.disabled=false;write(user,{index,completed:state.completed});
   }else{
    stage.classList.remove('laguna-course-schedule');
    const current=index,image=make('img',undefined,'laguna-course-slide'),loading=make('p','Загружаем слайд…','muted');
    image.alt=topics[current-1][0]+'. '+topics[current-1][1];image.decoding='async';image.width=1448;image.height=1086;
    const error=make('div',undefined,'laguna-course-image-error');error.hidden=true;error.setAttribute('role','alert');
    const retry=control('Повторить загрузку',()=>{error.hidden=true;loading.hidden=false;image.src=imagePath(current)+'?retry='+Date.now();});
    error.append(make('p','Не удалось загрузить слайд. Проверьте соединение и повторите попытку.'),retry);
    image.addEventListener('load',()=>{
     if(current!==index||!root.isConnected)return;
     loading.hidden=true;error.hidden=true;ready=true;next.disabled=false;zoom.disabled=false;write(user,{index,completed:state.completed});
    });
    image.addEventListener('error',()=>{if(current!==index)return;loading.hidden=true;error.hidden=false;ready=false;next.disabled=true;zoom.disabled=true;});
    image.addEventListener('click',openImage);
    image.src=imagePath(current);stage.append(loading,image,error);
   }
   heading.focus({preventScroll:true});
  }
  function complete() {
   finished=true;state.completed=true;write(user,{index:0,completed:true});stage.replaceChildren();
   const heading=make('h3','Ознакомление завершено');heading.tabIndex=-1;
   const repeat=control('Посмотреть ещё раз',()=>show(0),'laguna-course-next');
   const returnLink=make('a','К обучению операторов','button quiet');returnLink.href='#training/operators';
   const actions=make('div',undefined,'laguna-course-complete-actions');actions.append(repeat,returnLink);
   stage.append(make('span','✓','laguna-course-complete-icon'),heading,make('p','Вы просмотрели все '+total+' слайдов курса «Каток Лагуна». Материалы остаются доступны для повторного просмотра.'),sessionList(),actions);
   nav.hidden=true;bar.value=total;counter.textContent='Все '+total+' слайдов просмотрены';heading.focus({preventScroll:true});
  }
  show(index);
 }
 return Object.freeze({card,render});
})();
