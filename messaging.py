"""In-app messages and verified email via the existing corporate HTTPS relay."""
import hashlib,hmac,json,os,re,secrets,threading,time
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import Request,urlopen
SENDER='e.strelnikov@centralparkvlg.ru'
_STATUS={'at':0,'ready':False}
_WORKER_LOCK=threading.Lock()
def initialize_messaging(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS notification_preferences(user_id INTEGER PRIMARY KEY,email TEXT NOT NULL DEFAULT '',email_verified INTEGER NOT NULL DEFAULT 0,email_enabled INTEGER NOT NULL DEFAULT 0,token_hash TEXT,token_expires INTEGER,token_sent_at INTEGER);
 CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY,sender INTEGER,recipient INTEGER NOT NULL,request_id TEXT NOT NULL,subject TEXT NOT NULL,body TEXT NOT NULL,created_at INTEGER NOT NULL,deliver_at INTEGER NOT NULL,read_at INTEGER,email_status TEXT NOT NULL,email_attempts INTEGER NOT NULL DEFAULT 0,next_attempt_at INTEGER NOT NULL,leased_until INTEGER,lease_token TEXT,email_error TEXT,UNIQUE(sender,request_id,recipient));
 CREATE INDEX IF NOT EXISTS notifications_recipient ON notifications(recipient,deliver_at);
 CREATE INDEX IF NOT EXISTS notifications_queue ON notifications(email_status,next_attempt_at);''')
def valid_email(value):return isinstance(value,str) and len(value)<=254 and bool(re.fullmatch(r'[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+',value))
def mail_configured():
 url=os.environ.get('MAIL_API_URL','');key=os.environ.get('MAIL_API_KEY','');sender=os.environ.get('MAIL_FROM',SENDER)
 return bool(url and key and urlsplit(url).scheme=='https' and sender==SENDER)
def mail_ready():
 if not mail_configured():return False
 if os.environ.get('MAIL_CHECK_REMOTE','true')!='true':return True
 now=time.time()
 if now-_STATUS['at']<60:return _STATUS['ready']
 try:
  req=Request(os.environ['MAIL_API_URL'],headers={'Authorization':'Bearer '+os.environ['MAIL_API_KEY']})
  with urlopen(req,timeout=10) as r:ready=r.status==200 and json.load(r).get('configured') is True
 except Exception:ready=False
 _STATUS.update(at=now,ready=ready);return ready

def send_email(to,subject,text,key=None):
 if not mail_configured():raise ValueError('Почта не подключена')
 headers={'Authorization':'Bearer '+os.environ['MAIL_API_KEY'],'Content-Type':'application/json'}
 if key:headers['Idempotency-Key']='cpkio-notification-'+str(key)
 payload=json.dumps({'from':SENDER,'to':[to],'subject':subject,'text':text},ensure_ascii=False).encode()
 with urlopen(Request(os.environ['MAIL_API_URL'],data=payload,headers=headers,method='POST'),timeout=40) as r:
  if not 200<=r.status<300:raise ValueError('Письмо не принято')

def process_mail(db,mailer=send_email,ready=mail_ready,now=None):
 if not _WORKER_LOCK.acquire(blocking=False):return {'busy':True}
 try:
  if not ready():return dict(sent=0,failed=0,emailConfigured=False)
  at=int(time.time() if now is None else now);sent=failed=0
  with db() as c:
   c.execute('BEGIN IMMEDIATE');c.execute("UPDATE notifications SET email_status='failed',email_error='Лимит попыток отправки исчерпан',leased_until=NULL,lease_token=NULL WHERE email_status='pending' AND email_attempts>=5 AND (leased_until IS NULL OR leased_until<?)",(at,));rows=c.execute("SELECT id FROM notifications WHERE email_status='pending' AND deliver_at<=? AND next_attempt_at<=? AND (leased_until IS NULL OR leased_until<?) AND email_attempts<5 ORDER BY id LIMIT 20",(at,at,at)).fetchall();ids=[]
   for r in rows:
    lease=secrets.token_hex(16);c.execute('UPDATE notifications SET email_attempts=email_attempts+1,leased_until=?,lease_token=? WHERE id=?',(at+300,lease,r['id']));ids.append((r['id'],lease))
  for uid,lease in ids:
   with db() as c:r=c.execute('SELECT n.*,u.active,p.email,p.email_verified,p.email_enabled FROM notifications n JOIN account_users u ON u.id=n.recipient LEFT JOIN notification_preferences p ON p.user_id=u.id WHERE n.id=?',(uid,)).fetchone()
   if not r or not r['active'] or not r['email_verified'] or not r['email_enabled'] or not valid_email(r['email']):status='skipped';error='Почта не подтверждена, отключена или пользователь заблокирован'
   else:
    try:
     mailer(r['email'],r['subject'],r['body']+'\n\nОткрыть приложение: '+os.environ.get('APP_URL','https://cpkio-testing.onrender.com')+'/#account\n\nООО «Парк». Конфиденциальная информация.',uid);status='sent';error=None;sent+=1
    except Exception:status='failed' if r['email_attempts']>=5 else 'pending';error='Не удалось передать письмо почтовому серверу';failed+=1
   with db() as c:c.execute('UPDATE notifications SET email_status=?,email_error=?,next_attempt_at=?,leased_until=NULL,lease_token=NULL WHERE id=? AND lease_token=?',(status,error,at+min(3600,60*2**(r['email_attempts'] if r else 1)),uid,lease))
  return dict(sent=sent,failed=failed,emailConfigured=True)
 finally:_WORKER_LOCK.release()

def start_mail_worker(db):
 def run():
  while True:
   try:process_mail(db)
   except Exception:pass
   time.sleep(60)
 threading.Thread(target=run,daemon=True,name='notification-mail-worker').start()

def preferences(c,uid):
 row=c.execute('SELECT * FROM notification_preferences WHERE user_id=?',(uid,)).fetchone()
 return dict(row) if row else dict(user_id=uid,email='',email_verified=0,email_enabled=0,token_hash=None,token_expires=None,token_sent_at=None)
class MessagingMixin:
 def messaging_get(self,path):
  if path=='/api/notifications':
   s=self.require();now=int(time.time())
   with self.account_db() as c:
    rows=c.execute('SELECT id,subject,body,deliver_at,read_at FROM notifications WHERE recipient=? AND deliver_at<=? ORDER BY deliver_at DESC,id DESC LIMIT 1000',(s['user_id'],now)).fetchall();unread=c.execute('SELECT count(*) n FROM notifications WHERE recipient=? AND deliver_at<=? AND read_at IS NULL',(s['user_id'],now)).fetchone()['n']
   self.send(dict(items=[dict(r) for r in rows],unread=unread));return True
  if path=='/api/notification-preferences':
   s=self.require()
   with self.account_db() as c:p=preferences(c,s['user_id'])
   self.send(dict(email=p['email'],emailVerified=bool(p['email_verified']),emailEnabled=bool(p['email_enabled']),emailConfigured=mail_ready(),sender=SENDER));return True
  if path=='/api/admin/notifications':
   self.require(admin=True)
   with self.account_db() as c:
    rows=c.execute('SELECT n.id,n.subject,n.body,n.created_at,n.deliver_at,n.read_at,n.email_status,n.email_error,u.name AS recipientName FROM notifications n JOIN account_users u ON u.id=n.recipient ORDER BY n.id DESC LIMIT 1000').fetchall();users=c.execute('SELECT u.id,u.name,u.profile,p.email_verified,p.email_enabled FROM account_users u LEFT JOIN notification_preferences p ON p.user_id=u.id WHERE u.active=1 ORDER BY u.name').fetchall()
   self.send(dict(items=[dict(r) for r in rows],recipients=[dict(id=u['id'],name=u['name'],dept=json.loads(u['profile']).get('dept',''),emailReady=bool(u['email_verified'] and u['email_enabled'])) for u in users],emailConfigured=mail_ready(),sender=SENDER));return True
  return False
 def messaging_post(self,path,p):
  known=path in ('/api/notifications/read-all','/api/notification-preferences','/api/email/request-verification','/api/email/verify','/api/admin/notifications','/api/admin/notifications/process');match=re.fullmatch(r'/api/notifications/(\d+)/read',path)
  if not known and not match:return False
  s=self.require(admin=path.startswith('/api/admin/'),mutation=True);now=int(time.time());uid=s['user_id']
  if path=='/api/admin/notifications/process':self.send(process_mail(self.account_db));return True
  if match or path=='/api/notifications/read-all':
   with self.account_db() as c:
    if match:
     count=c.execute('UPDATE notifications SET read_at=coalesce(read_at,?) WHERE id=? AND recipient=? AND deliver_at<=?',(now,int(match[1]),uid,now)).rowcount
     if not count:raise ValueError('Уведомление не найдено')
    else:c.execute('UPDATE notifications SET read_at=? WHERE recipient=? AND read_at IS NULL AND deliver_at<=?',(now,uid,now))
   self.send({'ok':True});return True
  if path=='/api/notification-preferences':
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');old=preferences(c,uid);email=p.get('email',old['email'])
    if not isinstance(email,str):raise ValueError('Укажите корректную почту')
    email=email.strip().lower()
    if email and not valid_email(email):raise ValueError('Укажите корректную почту')
    verified=old['email_verified'] if email==old['email'] else 0;enabled=p.get('emailEnabled',False)
    if type(enabled) is not bool:raise ValueError('Некорректная настройка')
    if enabled and not verified:raise ValueError('Сначала подтвердите адрес почты')
    c.execute('INSERT INTO notification_preferences(user_id,email,email_verified,email_enabled,token_hash,token_expires,token_sent_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET email=excluded.email,email_verified=excluded.email_verified,email_enabled=excluded.email_enabled,token_hash=excluded.token_hash,token_expires=excluded.token_expires,token_sent_at=excluded.token_sent_at',(uid,email,verified,int(enabled),old['token_hash'] if email==old['email'] else None,old['token_expires'] if email==old['email'] else None,old['token_sent_at'] if email==old['email'] else None))
   self.send({'ok':True});return True
  if path=='/api/email/request-verification':
   if not mail_ready():self.send({'error':'Корпоративная почта ещё не подключена'},409);return True
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');old=preferences(c,uid)
    if not valid_email(old['email']):raise ValueError('Сначала укажите и сохраните адрес почты')
    if old['token_sent_at'] and old['token_sent_at']>now-60:self.send({'error':'Повторное письмо можно запросить через минуту'},429);return True
    token=secrets.token_hex(32);c.execute('UPDATE notification_preferences SET token_hash=?,token_expires=?,token_sent_at=? WHERE user_id=?',(hashlib.sha256(token.encode()).hexdigest(),now+3600,now,uid))
   try:send_email(old['email'],'Подтверждение почты — ООО «Парк»','Для подтверждения адреса войдите в приложение под своей учётной записью и откройте ссылку:\n'+os.environ.get('APP_URL','https://cpkio-testing.onrender.com')+'/?verifyEmail='+token+'\n\nСсылка действительна один час.')
   except Exception:self.send({'error':'Не удалось отправить письмо. Проверьте подключение почты'},503);return True
   self.send({'ok':True});return True
  if path=='/api/email/verify':
   token=p.get('token')
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');old=preferences(c,uid)
    if not isinstance(token,str) or len(token)>128 or not old['token_hash'] or not old['token_expires'] or old['token_expires']<=now or not hmac.compare_digest(hashlib.sha256(token.encode()).hexdigest(),old['token_hash']):raise ValueError('Ссылка недействительна или устарела')
    c.execute('UPDATE notification_preferences SET email_verified=1,email_enabled=1,token_hash=NULL,token_expires=NULL WHERE user_id=?',(uid,))
   self.send({'ok':True});return True
  if path=='/api/admin/notifications':
   subject=p.get('subject');body=p.get('body');target=p.get('target');request_id=p.get('requestId');email=p.get('email',False)
   if not isinstance(subject,str) or not subject.strip() or len(subject)>200 or '\r' in subject or '\n' in subject or not isinstance(body,str) or not body.strip() or len(body)>10000 or target not in ('users','department','all') or not isinstance(request_id,str) or not re.fullmatch(r'[a-zA-Z0-9-]{16,80}',request_id) or type(email) is not bool:raise ValueError('Заполните тему, сообщение и получателей')
   if email and not mail_ready():self.send({'error':'Корпоративная почта ещё не подключена'},409);return True
   deliver=now
   if p.get('deliverAt'):
    try:
     d=datetime.fromisoformat(p['deliverAt'])
     if d.tzinfo is None:raise ValueError()
     deliver=max(now,int(d.timestamp()))
     if deliver>now+366*86400:raise ValueError()
    except (ValueError,TypeError):raise ValueError('Укажите корректную дату отправки')
   ids=p.get('userIds',[])
   if target=='users' and (not isinstance(ids,list) or any(type(i) is not int for i in ids)):raise ValueError('Выберите сотрудников')
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE');users=c.execute('SELECT id,profile FROM account_users WHERE active=1').fetchall();recipients=[u['id'] for u in users if target=='all' or target=='users' and u['id'] in ids or target=='department' and json.loads(u['profile']).get('dept')==p.get('department')]
    if not recipients:raise ValueError('Выберите хотя бы одного получателя')
    created=0
    for recipient in recipients:created+=c.execute('INSERT OR IGNORE INTO notifications(sender,recipient,request_id,subject,body,created_at,deliver_at,email_status,next_attempt_at) VALUES(?,?,?,?,?,?,?,?,?)',(uid,recipient,request_id,subject.strip(),body.strip(),now,deliver,'pending' if email else 'not_requested',deliver)).rowcount
   self.send(dict(created=created,recipients=len(recipients)),201);return True
  return False
