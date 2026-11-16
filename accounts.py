"""Personal accounts adapted from park-productivity, independent credentials and data."""
import hashlib,hmac,json,os,re,secrets,time,unicodedata
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
from questionnaire import DEPARTMENTS, EDUCATION, QUESTIONNAIRE_FIELDS, validate_questionnaire
from consent import CONSENT_VERSION, template_text, TEMPLATE, MIME, build_document
POSITIONS={'operator','mechanic','electrician','cashier'}
def normalize(value):return ' '.join(unicodedata.normalize('NFKC',value).split()).casefold()
def password_hash(value):
 salt=secrets.token_hex(16);return salt+':'+hashlib.scrypt(value.encode(),salt=salt.encode(),n=16384,r=8,p=1,dklen=64).hex()
def password_matches(value,stored):
 try:
  salt,expected=stored.split(':');actual=hashlib.scrypt(value.encode(),salt=salt.encode(),n=16384,r=8,p=1,dklen=64).hex();return hmac.compare_digest(actual,expected)
 except (ValueError,TypeError):return False
def validate_password(value):
 if not isinstance(value,str) or not 12<=len(value)<=1024:raise ValueError('Пароль должен содержать от 12 до 1024 символов')
def profile_input(value):
 result={}
 for k in ['surname','givenName','patronymic','position','dept']:
  v=value.get(k)
  if not isinstance(v,str) or not v.strip() or len(v)>200:raise ValueError('Заполните ФИО, должность и подразделение')
  result[k]=' '.join(v.split())
 if result['dept'] not in DEPARTMENTS:raise ValueError('Выберите подразделение из списка')
 return result
def director_request(p):
 return normalize(p['surname'])=='еркин' and normalize(p['givenName']).replace('.','') in ('андрей','а') and normalize(p['patronymic']).replace('.','') in ('васильевич','в') and normalize(p['position'])=='генеральный директор' and p['dept']=='Дирекция'
def public_user(u):return dict(id=u['id'],username=u['username'],name=u['name'],role=u['role'],active=bool(u['active']),profile=json.loads(u['profile']))
def event(c,uid,action,actor=None,detail=''):
 c.execute('INSERT INTO account_events(user_id,actor_id,at,action,detail) VALUES(?,?,?,?,?)',(uid,actor,int(time.time()),action,detail))
def initialize_accounts(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS account_users(id INTEGER PRIMARY KEY,username TEXT NOT NULL UNIQUE,name TEXT NOT NULL,role TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,password TEXT NOT NULL,profile TEXT NOT NULL DEFAULT '{}');
 CREATE TABLE IF NOT EXISTS account_events(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,actor_id INTEGER,at INTEGER NOT NULL,action TEXT NOT NULL,detail TEXT NOT NULL DEFAULT '');
 CREATE INDEX IF NOT EXISTS account_events_user ON account_events(user_id,id);
 CREATE TABLE IF NOT EXISTS account_questionnaires(user_id INTEGER PRIMARY KEY,questionnaire TEXT NOT NULL);
 CREATE TABLE IF NOT EXISTS documentation_studies(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,material_id TEXT NOT NULL,attraction TEXT NOT NULL,filename TEXT NOT NULL,title TEXT NOT NULL,content_hash TEXT NOT NULL,employee TEXT NOT NULL,department TEXT NOT NULL,studied_at INTEGER NOT NULL,withdrawn_at INTEGER,topic TEXT NOT NULL DEFAULT 'documentation',audience TEXT NOT NULL DEFAULT 'general',UNIQUE(user_id,material_id,content_hash));
 CREATE INDEX IF NOT EXISTS documentation_studies_user ON documentation_studies(user_id,studied_at);
 CREATE TABLE IF NOT EXISTS technical_assignments(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL,position TEXT NOT NULL,cycle INTEGER NOT NULL,attraction TEXT NOT NULL,attempt_id TEXT NOT NULL UNIQUE,UNIQUE(user_id,position,cycle,attraction));
 CREATE INDEX IF NOT EXISTS technical_assignments_user ON technical_assignments(user_id,position,cycle);
 CREATE TABLE IF NOT EXISTS account_limits(key TEXT PRIMARY KEY,count INTEGER NOT NULL,until INTEGER NOT NULL);''')
 for field,definition in [('topic',"TEXT NOT NULL DEFAULT 'documentation'"),('audience',"TEXT NOT NULL DEFAULT 'general'")]:
  if field not in {r['name'] for r in c.execute('PRAGMA table_info(documentation_studies)')}:c.execute('ALTER TABLE documentation_studies ADD COLUMN '+field+' '+definition)
 for table in ('sessions','attempts'):
  if 'user_id' not in {r['name'] for r in c.execute('PRAGMA table_info('+table+')')}:c.execute('ALTER TABLE '+table+' ADD COLUMN user_id INTEGER')
 c.execute('CREATE INDEX IF NOT EXISTS account_attempts_user ON attempts(user_id,started)')
 # Explicit administrator assignment requested for the existing Strelnikov account.
 targets=[u for u in c.execute('SELECT id,username,name,role FROM account_users')
          if normalize(u['username'])=='стрельников' or normalize(u['name'])=='стрельников евгений иванович']
 if len(targets)==1 and targets[0]['role']!='admin':
  c.execute("UPDATE account_users SET role='admin' WHERE id=?",(targets[0]['id'],))
  event(c,targets[0]['id'],'role_changed',detail='Права администратора предоставлены владельцем приложения: Стрельников')

 admin=os.environ.get('ADMIN_USERNAME','admin');password=os.environ.get('ADMIN_PASSWORD','')
 if password and not c.execute('SELECT 1 FROM account_users WHERE username=?',(normalize(admin),)).fetchone():
  now=int(time.time());c.execute('INSERT INTO account_users(username,name,role,password,profile) VALUES(?,?,?,?,?)',(normalize(admin),'Руководитель','admin',password_hash(password),json.dumps(dict(createdAt=now,passwordChangedAt=now,loginCount=0),ensure_ascii=False)))
class AccountMixin:
 def account_session(self):
  try:token=SimpleCookie(self.headers.get('Cookie',''))['session'].value
  except (KeyError,ValueError):return None
  with self.account_db() as c:
   s=c.execute('SELECT s.*,u.name,u.role AS current_role,u.active,u.username,u.profile FROM sessions s JOIN account_users u ON u.id=s.user_id WHERE s.token=? AND s.expires>? AND u.active=1',(hashlib.sha256(token.encode()).hexdigest(),int(time.time()))).fetchone()
  if not s:return None
  s=dict(s);s['role']=s.pop('current_role');s['employee']=s.pop('name');return s
 def account_view(self,s):
  if not s:return dict(role=None)
  with self.account_db() as c:complete=c.execute('SELECT 1 FROM account_questionnaires WHERE user_id=?',(s['user_id'],)).fetchone() is not None
  return dict(role=s['role'],csrf=s['csrf'],employee=s['employee'],position=s['position'],user=dict(id=s['user_id'],username=s['username'],name=s['employee'],role=s['role'],active=True,profile=json.loads(s['profile']),questionnaireComplete=complete or bool(json.loads(s['profile']).get('guest'))))
 def account_get(self,path):
  if path=='/api/registration-consent.docx':self.send(TEMPLATE,content_type=MIME,download='personal-data-consent-template.docx');return True
  if path=='/api/account-config':self.send(dict(departments=DEPARTMENTS,education=EDUCATION,passwordMinLength=12,fields=[dict(key=k,label=l,type=t,required=k not in ('additional_education','professional_advantages')) for k,l,t in QUESTIONNAIRE_FIELDS],consent=dict(version=CONSENT_VERSION,text=template_text())));return True
  if path in ('/api/account/documentation-studies','/api/admin/documentation-studies'):
   session=self.require(admin=path.startswith('/api/admin/'))
   with self.account_db() as c:
    sql='SELECT s.*,CASE WHEN m.id IS NULL THEN 1 ELSE 0 END AS deleted FROM documentation_studies s LEFT JOIN training_materials m ON m.id=s.material_id WHERE s.withdrawn_at IS NULL'
    rows=c.execute(sql+('' if path.startswith('/api/admin/') else ' AND s.user_id=?')+' ORDER BY s.studied_at,s.id',() if path.startswith('/api/admin/') else (session['user_id'],)).fetchall()
   self.send([dict(**dict(r),ordinal=i) for i,r in enumerate(rows,1)]);return True
  if path=='/api/account/questionnaire':
   session=self.require()
   with self.account_db() as c:r=c.execute('SELECT questionnaire FROM account_questionnaires WHERE user_id=?',(session['user_id'],)).fetchone()
   self.send(json.loads(r['questionnaire']) if r else None);return True
  if path=='/api/account/results':
   s=self.require()
   with self.account_db() as c:rows=c.execute('SELECT * FROM attempts WHERE user_id=? ORDER BY started DESC',(s['user_id'],)).fetchall()
   self.send([self.account_attempt(r) for r in rows]);return True
  if path=='/api/account/events':
   s=self.require()
   with self.account_db() as c:rows=c.execute('SELECT at,action,detail FROM account_events WHERE user_id=? ORDER BY id DESC LIMIT 1000',(s['user_id'],)).fetchall()
   self.send([dict(r) for r in rows]);return True
  if path=='/api/account/users':
   self.require(admin=True)
   with self.account_db() as c:rows=c.execute('SELECT * FROM account_users ORDER BY name,id').fetchall()
   self.send([dict(**public_user(r),passwordSet=True) for r in rows]);return True
  m=re.fullmatch(r'/api/account/users/(\d+)/activity',path)
  if m:
   self.require(admin=True);uid=int(m[1])
   with self.account_db() as c:
    target=c.execute('SELECT * FROM account_users WHERE id=?',(uid,)).fetchone()
    if not target:raise KeyError()
    events=c.execute('SELECT e.at,e.action,e.detail,a.name AS actor FROM account_events e LEFT JOIN account_users a ON a.id=e.actor_id WHERE e.user_id=? ORDER BY e.id DESC LIMIT 1000',(uid,)).fetchall();rows=c.execute('SELECT * FROM attempts WHERE user_id=? ORDER BY started DESC',(uid,)).fetchall()
   self.send(dict(user=public_user(target),events=[dict(r) for r in events],attempts=[self.account_attempt(r) for r in rows]));return True
  return False
 def account_post(self,path,p):
  if path=='/api/guest':
   existing=self.account_session()
   if existing:self.send(self.account_view(existing));return True
   now=int(time.time());raw=secrets.token_urlsafe(32);token=hashlib.sha256(raw.encode()).hexdigest();csrf=secrets.token_urlsafe(24)
   profile=dict(guest=True,dept='Гостевой доступ',position='Посетитель',createdAt=now)
   with self.account_db() as c:
    cur=c.execute('INSERT INTO account_users(username,name,role,password,profile) VALUES(?,?,?,?,?)',('guest-'+secrets.token_hex(16),'Гость','employee',password_hash(secrets.token_urlsafe(32)),json.dumps(profile,ensure_ascii=False)));uid=cur.lastrowid
    c.execute('INSERT INTO sessions(token,role,expires,csrf,employee,position,user_id) VALUES(?,?,?,?,?,?,?)',(token,'employee',now+43200,csrf,'Гость','operator',uid))
   session=dict(token=token,role='employee',csrf=csrf,employee='Гость',position='operator',user_id=uid,username='guest',profile=json.dumps(profile))
   secure='; Secure' if os.environ.get('COOKIE_SECURE','1')=='1' else ''
   self.send(self.account_view(session),cookie=f'session={raw}; Path=/; HttpOnly; SameSite=Strict; Max-Age=43200{secure}');return True
  if path=='/api/registration-consent.docx':
   self.send(build_document(p.get('employee'),{}),content_type=MIME,download='personal-data-consent.docx');return True
  if path=='/api/register':
   profile=profile_input(p);questionnaire=validate_questionnaire(p,{});validate_password(p.get('password'));name=' '.join(profile[k] for k in ('surname','givenName','patronymic'));username=normalize(name);now=int(time.time());ip=hashlib.sha256(('register:'+self.client_address[0]).encode()).hexdigest()
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM account_limits WHERE until<?',(now,));limit=c.execute('SELECT * FROM account_limits WHERE key=?',(ip,)).fetchone()
    if limit and limit['count']>=30:self.send({'error':'Слишком много регистраций. Повторите через минуту'},429);return True
    c.execute('INSERT INTO account_limits VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET count=count+1',(ip,1,now+60))
    if c.execute('SELECT 1 FROM account_users WHERE username=?',(username,)).fetchone():self.send({'error':'Пользователь с таким ФИО уже зарегистрирован. Обратитесь к руководителю'},409);return True
    profile.update(createdAt=now,passwordChangedAt=now,loginCount=0,adminRequested=director_request(profile));cur=c.execute('INSERT INTO account_users(username,name,role,password,profile) VALUES(?,?,?,?,?)',(username,name,'admin' if profile['dept']=='Служба корпоративного развития' else 'employee',password_hash(p['password']),json.dumps(profile,ensure_ascii=False)));uid=cur.lastrowid;c.execute('INSERT INTO account_questionnaires VALUES(?,?)',(uid,json.dumps(questionnaire,ensure_ascii=False)));event(c,uid,'registered',detail='Автоматически предоставлены права администратора: Служба корпоративного развития' if profile['dept']=='Служба корпоративного развития' else 'Самостоятельная регистрация')
   self.send(dict(username=username,adminRequested=profile['adminRequested']),201);return True
  if path=='/api/login':
   username=p.get('username');password=p.get('password')
   if not isinstance(username,str) or not username.strip() or len(username)>600 or not isinstance(password,str) or len(password)>1024:raise ValueError('Введите ФИО или логин и постоянный пароль')
   username=normalize(username);now=int(time.time());key=hashlib.sha256((self.client_address[0]+'|'+username).encode()).hexdigest();success=False
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');c.execute('DELETE FROM account_limits WHERE until<?',(now,));limit=c.execute('SELECT * FROM account_limits WHERE key=?',(key,)).fetchone()
    if limit and limit['count']>=10:self.send({'error':'Слишком много попыток. Повторите через 15 минут'},429);return True
    u=c.execute('SELECT * FROM account_users WHERE username=?',(username,)).fetchone()
    if u is None:
     matches=[row for row in c.execute('SELECT * FROM account_users') if normalize(row['name'])==username]
     if len(matches)==1:u=matches[0]
    valid=password_matches(password,u['password'] if u else '0'*32+':'+'0'*128)
    if not u or not u['active'] or not valid:
     c.execute('INSERT INTO account_limits VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET count=count+1',(key,1,now+900))
    else:
     success=True;c.execute('DELETE FROM account_limits WHERE key=?',(key,));profile=json.loads(u['profile']);profile.update(lastLoginAt=now,loginCount=int(profile.get('loginCount',0))+1);c.execute('UPDATE account_users SET profile=? WHERE id=?',(json.dumps(profile,ensure_ascii=False),u['id']));event(c,u['id'],'login',detail='Вход в приложение')
     raw=secrets.token_urlsafe(32);token=hashlib.sha256(raw.encode()).hexdigest();csrf=secrets.token_urlsafe(24);c.execute('DELETE FROM sessions WHERE expires<?',(now,));c.execute('INSERT INTO sessions(token,role,expires,csrf,employee,position,user_id) VALUES(?,?,?,?,?,?,?)',(token,u['role'],now+43200,csrf,u['name'],'operator',u['id']))
   if not success:raise PermissionError('Неверный логин или пароль')
   secure='; Secure' if os.environ.get('COOKIE_SECURE','1')=='1' else ''
   s=dict(token=token,role=u['role'],csrf=csrf,employee=u['name'],position='operator',user_id=u['id'],username=u['username'],profile=json.dumps(profile));self.send(self.account_view(s),cookie=f'session={raw}; Path=/; HttpOnly; SameSite=Strict; Max-Age=43200{secure}');return True
  if path in ('/api/account/documentation-study','/api/account/materials-study'):
   session=self.require(mutation=True);attraction=p.get('attraction');studied=p.get('studied')
   if not isinstance(attraction,str) or type(studied) is not bool:raise ValueError('Выберите аттракцион и отметку изучения')
   topic='documentation' if path.endswith('/documentation-study') else p.get('topic');audience='general' if topic=='documentation' else p.get('audience')
   if topic not in ('documentation','safe-operation','emergencies','accessibility') or audience not in ('general','technical','operators','cashiers'):raise ValueError('Выберите учебный модуль')
   now=int(time.time())
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE')
    fresh=c.execute('SELECT u.* FROM account_users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>? AND u.active=1',(session['token'],now)).fetchone()
    if not fresh:raise PermissionError('Войдите заново')
    documents=c.execute("SELECT * FROM training_materials WHERE topic=? AND attraction=? AND (audience=? OR audience='general')",(topic,attraction,audience)).fetchall()
    if not documents:raise ValueError('Документация по этому аттракциону пока не загружена')
    expected=p.get('documentIds')
    if not isinstance(expected,list) or any(not isinstance(v,str) for v in expected) or set(expected)!={doc['id'] for doc in documents}:raise ValueError('Список документов изменился. Обновите раздел и изучите актуальные материалы')
    profile=json.loads(fresh['profile'])
    for doc in documents:
     digest=hashlib.sha256(bytes(doc['data'])).hexdigest()
     if studied:c.execute('INSERT INTO documentation_studies(user_id,material_id,attraction,filename,title,content_hash,employee,department,studied_at,topic,audience) VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(user_id,material_id,content_hash) DO UPDATE SET withdrawn_at=NULL,studied_at=excluded.studied_at',(fresh['id'],doc['id'],attraction,doc['filename'],doc['title'],digest,fresh['name'],profile.get('dept',''),now,topic,audience))
     else:c.execute('UPDATE documentation_studies SET withdrawn_at=? WHERE user_id=? AND material_id=?',(now,fresh['id'],doc['id']))
    event(c,fresh['id'],'documentation_studied' if studied else 'documentation_unchecked',fresh['id'],attraction+' · документов: '+str(len(documents)))
   self.send({'ok':True,'documents':len(documents)});return True
  if path not in ('/api/account/profile','/api/account/password','/api/account/test-position','/api/account/users/create','/api/account/users/update'):return False
  s=self.require(mutation=True);now=int(time.time())
  with self.account_db() as c:
   c.execute('BEGIN IMMEDIATE');actor=c.execute('SELECT u.* FROM account_users u JOIN sessions s ON s.user_id=u.id WHERE s.token=? AND s.expires>? AND u.active=1',(s['token'],now)).fetchone()
   if not actor:raise PermissionError('Войдите заново')
   if path=='/api/account/profile':
    updated=profile_input(p);profile=json.loads(actor['profile']);profile.update(updated);profile['adminRequested']=actor['role']!='admin' and director_request(profile);name=' '.join(updated[k] for k in ('surname','givenName','patronymic'));c.execute('UPDATE account_users SET name=?,profile=? WHERE id=?',(name,json.dumps(profile,ensure_ascii=False),actor['id']));c.execute('UPDATE sessions SET employee=? WHERE user_id=?',(name,actor['id']));event(c,actor['id'],'profile_updated',actor['id'])
   elif path=='/api/account/test-position':
    position=p.get('position')
    if position not in POSITIONS:raise ValueError('Выберите должность для тестирования')
    c.execute('UPDATE sessions SET position=? WHERE token=?',(position,s['token']))
   elif path=='/api/account/password':
    validate_password(p.get('password'))
    if not isinstance(p.get('currentPassword'),str) or len(p['currentPassword'])>1024 or not password_matches(p['currentPassword'],actor['password']):raise ValueError('Текущий пароль указан неверно')
    profile=json.loads(actor['profile']);profile['passwordChangedAt']=now;c.execute('UPDATE account_users SET password=?,profile=? WHERE id=?',(password_hash(p['password']),json.dumps(profile,ensure_ascii=False),actor['id']));c.execute('DELETE FROM sessions WHERE user_id=?',(actor['id'],));event(c,actor['id'],'password_changed',actor['id'])
   else:
    if actor['role']!='admin':raise PermissionError('Только для руководителя')
    if path.endswith('/create'):
     username=p.get('username');name=p.get('name');role=p.get('role','employee');validate_password(p.get('password'))
     if not isinstance(username,str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{3,80}',username) or not isinstance(name,str) or not 1<=len(name.strip())<=200 or role not in ('employee','admin'):raise ValueError('Укажите имя, логин от 3 символов и роль')
     if c.execute('SELECT 1 FROM account_users WHERE username=?',(normalize(username),)).fetchone():raise ValueError('Логин уже используется')
     profile=dict(createdAt=now,passwordChangedAt=now,loginCount=0);cur=c.execute('INSERT INTO account_users(username,name,role,password,profile) VALUES(?,?,?,?,?)',(normalize(username),name.strip(),role,password_hash(p['password']),json.dumps(profile)));event(c,cur.lastrowid,'created',actor['id'])
    else:
     uid=p.get('id')
     if type(uid) is not int:raise ValueError('Выберите пользователя')
     target=c.execute('SELECT * FROM account_users WHERE id=?',(uid,)).fetchone()
     if not target:raise ValueError('Пользователь не найден')
     profile=json.loads(target['profile']);changes={};actions=[]
     if 'active' in p:
      if type(p['active']) is not bool:raise ValueError('Некорректная блокировка')
      if uid==actor['id'] and not p['active']:raise ValueError('Нельзя заблокировать себя')
      changes['active']=int(p['active']);actions.append('unblocked' if p['active'] else 'blocked')
     if 'role' in p:
      if p['role'] not in ('employee','admin'):raise ValueError('Некорректная роль')
      if uid==actor['id']:raise ValueError('Собственную роль изменять нельзя')
      changes['role']=p['role'];profile['adminRequested']=False;actions.append('role_changed')
     if 'password' in p:
      validate_password(p['password']);changes['password']=password_hash(p['password']);profile['passwordChangedAt']=now;actions.append('password_reset')
     if not changes:raise ValueError('Нет изменений')
     changes['profile']=json.dumps(profile,ensure_ascii=False);c.execute('UPDATE account_users SET '+','.join(k+'=?' for k in changes)+' WHERE id=?',(*changes.values(),uid));c.execute('DELETE FROM sessions WHERE user_id=?',(uid,))
     for action in actions:event(c,uid,action,actor['id'],('Роль: '+p['role']) if action=='role_changed' else '')
  if path in ('/api/account/profile','/api/account/test-position'):self.send(self.account_view(self.account_session()))
  else:self.send({'ok':True})
  return True


