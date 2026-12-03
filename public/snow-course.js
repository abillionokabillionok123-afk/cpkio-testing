'use strict';
// Self-paced familiarisation. This module never creates a test attempt.
window.SnowCourse = (() => {
 const route = '#training/operators/snow-course';
 const version = '2026-12-03-v1';
 const topics = [["Работа оператора на снежных горках", "Безопасность гостей, прокат тюбингов, обслуживание и действия при происшествиях. Объект работает ежедневно с 10:00 до 22:00."], ["Открытие объекта", "Осмотр территории, проверка тюбингов и шлемов, подготовка связи и аптечки."], ["Подготовка и выдача тюбингов", "Оператор выдаёт инвентарь, проводит инструктаж и фиксирует выдачу в журнале. Детям до 14 лет необходим шлем."], ["Безопасное использование тюбинга", "Контроль очередности, свободной трассы и зоны выката, посадки и соблюдения запретов."], ["Травма или происшествие", "Обеспечение безопасности, первая помощь в пределах подготовки и уведомление ведущего администратора."], ["Информация и оплата дополнительных услуг", "Оплата, льготы, возрастные и весовые ограничения, помощь гостям."], ["Закрытие объекта", "Прекращение допуска, обход территории, сбор и учёт инвентаря, подготовка следующего дня."], ["Отключение электропитания и эвакуация", "Прекращение катания, организованный выход и уведомление ответственных."]];
 const total = topics.length;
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
  return id === undefined || id === null ? null : 'cpkio-course:snow:'+version+':'+String(id);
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
 function card(user) {
  const saved=read(user),link=make('a',undefined,'laguna-course-card');
  link.href=route;
  const image=make('img');image.src='/course-snow-cover.webp';image.alt='Снежные горки ЦПКиО Волгограда вечером';image.loading='lazy';image.width=1200;image.height=800;
  const body=make('div',undefined,'laguna-course-card-body');
  body.append(make('span','ОЗНАКОМИТЕЛЬНЫЙ КУРС','laguna-course-label'),make('h2','Снежные горки'),make('p','Работа оператора, прокат тюбингов и безопасность. '+total+' слайдов, без тестирования.'));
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
  function imagePath(number){return '/course-snow-'+String(number+1).padStart(2,'0')+'.webp';}
  function openImage() {
   if(!ready||finished)return;
   enlarged.src=imagePath(index);enlarged.alt=topics[index][0];
   if(typeof dialog.showModal==='function')dialog.showModal();else dialog.setAttribute('open','');
   close.focus();
  }
  function show(value) {
   index=Math.max(0,Math.min(total-1,value));ready=false;finished=false;nav.hidden=false;stage.replaceChildren();
   previous.disabled=index===0;zoom.hidden=false;zoom.disabled=true;next.hidden=false;next.disabled=true;
   next.textContent=index===total-1?'Завершить ознакомление':'Далее';
   counter.textContent='Слайд '+(index+1)+' из '+total;bar.value=index+1;
   const heading=make('h3',topics[index][0]);heading.tabIndex=-1;stage.append(heading);
   const current=index,image=make('img',undefined,'laguna-course-slide'),loading=make('p','Загружаем слайд…','muted');
   image.alt=topics[current][0]+'. '+topics[current][1];image.decoding='async';image.width=1448;image.height=1086;
   const error=make('div',undefined,'laguna-course-image-error');error.hidden=true;error.setAttribute('role','alert');
   const retry=control('Повторить загрузку',()=>{error.hidden=true;loading.hidden=false;image.src=imagePath(current)+'?retry='+Date.now();});
   error.append(make('p','Не удалось загрузить слайд. Проверьте соединение и повторите попытку.'),retry);
   image.addEventListener('load',()=>{
    if(current!==index||!root.isConnected)return;
    loading.hidden=true;error.hidden=true;ready=true;next.disabled=false;zoom.disabled=false;write(user,{index,completed:state.completed});
   });
   image.addEventListener('error',()=>{if(current!==index)return;loading.hidden=true;error.hidden=false;ready=false;next.disabled=true;zoom.disabled=true;});
   image.addEventListener('click',openImage);image.src=imagePath(current);stage.append(loading,image,error);
   heading.focus({preventScroll:true});
  }
  function complete() {
   finished=true;state.completed=true;write(user,{index:0,completed:true});stage.replaceChildren();
   const heading=make('h3','Ознакомление завершено');heading.tabIndex=-1;
   const repeat=control('Посмотреть ещё раз',()=>show(0),'laguna-course-next');
   const returnLink=make('a','К обучению операторов','button quiet');returnLink.href='#training/operators';
   const actions=make('div',undefined,'laguna-course-complete-actions');actions.append(repeat,returnLink);
   stage.append(make('span','✓','laguna-course-complete-icon'),heading,make('p','Вы просмотрели все '+total+' слайдов курса «Снежные горки». Материалы остаются доступны для повторного просмотра.'),actions);
   nav.hidden=true;bar.value=total;counter.textContent='Все '+total+' слайдов просмотрены';heading.focus({preventScroll:true});
  }
  show(index);
 }
 return Object.freeze({card,render});
})();
