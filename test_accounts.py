import base64,hashlib,http.client,json,os,tempfile,threading,unittest
from http.server import ThreadingHTTPServer
import app
from accounts import password_matches
from questionnaire import DEPARTMENTS,EDUCATION,QUESTIONNAIRE_FIELDS
class Accounts(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();app.DB_PATH=self.tmp.name+'/testing.sqlite';os.environ.update(ADMIN_PASSWORD='initial-admin-password',COOKIE_SECURE='0');app.initialize();self.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);threading.Thread(target=self.server.serve_forever,daemon=True).start()
 def tearDown(self):self.server.shutdown();self.server.server_close();self.tmp.cleanup()
 def req(self,path,p=None,session=None,csrf=True):
  c=http.client.HTTPConnection('127.0.0.1',self.server.server_port);h={'Content-Type':'application/json'}
  if session:
   h['Cookie']=session['cookie']
   if csrf:h['X-CSRF-Token']=session['csrf']
  c.request('GET' if p is None else 'POST',path,None if p is None else json.dumps(p),h);r=c.getresponse();raw=r.read();headers=dict(r.getheaders());status=r.status;c.close();data=json.loads(raw) if headers['Content-Type'].startswith('application/json') else raw;return status,data,headers
 def data(self,surname='Иванов'):
  return dict(surname=surname,givenName='Иван',patronymic='Иванович',dept=DEPARTMENTS[0],position='Механик',birth_date='1990-01-01',address='Волгоград, улица Тестовая, 1',education='Высшее',diploma_specialty='Инженер-механик',additional_education='',professional_advantages='Внимательность, технические навыки',password='employee-password-123',personal_data_consent=True,consent_version=app.CONSENT_VERSION)
 def register(self,surname='Иванов'):
  d=self.data(surname);status,user,_=self.req('/api/register',d);self.assertEqual(status,201,user);return user['username']
 def login(self,username='admin',password='initial-admin-password'):
  status,result,h=self.req('/api/login',dict(username=username,password=password));self.assertEqual(status,200,result);return dict(cookie=h['Set-Cookie'].split(';')[0],csrf=result['csrf'],user=result['user'])
 def employee(self,surname='Иванов'):return self.login(self.register(surname),'employee-password-123')
 def position(self,s,p='operator'):self.assertEqual(self.req('/api/account/test-position',dict(position=p),s)[0],200)
 def test_registration_fields_and_options(self):
  status,config,_=self.req('/api/account-config');self.assertEqual(status,200);self.assertEqual(config['departments'],['Служба эксплуатации','Служба энергетики','Служба сервиса','Служба кассиров','Служба корпоративного развития']);self.assertEqual(config['education'],['Среднее','Среднее специальное','Высшее']);self.assertEqual([r['key'] for r in config['fields']],[k for k,_,_ in QUESTIONNAIRE_FIELDS]);self.assertEqual(next(f for f in config['fields'] if f['key']=='birth_date')['type'],'date')
 def test_registration_validation_atomicity_and_consent(self):
  for patch in [{'personal_data_consent':False},{'personal_data_consent':'true'},{'consent_version':'old'},{'dept':'Дирекция'},{'education':'Другое'},{'birth_date':'2099-01-01'},{'birth_date':'1990-99-99'},{'password':'short'},{'diploma_specialty':''}]:
   d=self.data();d.update(patch);self.assertEqual(self.req('/api/register',d)[0],400,patch)
  with app.db() as c:self.assertEqual(c.execute('SELECT count(*) n FROM account_users').fetchone()['n'],1);self.assertEqual(c.execute('SELECT count(*) n FROM account_questionnaires').fetchone()['n'],0)
 def test_registration_hashes_and_complete_account(self):
  s=self.employee();self.assertTrue(s['user']['questionnaireComplete']);self.assertEqual(s['user']['role'],'employee');self.assertNotIn('password',s['user']);self.assertNotIn('csrf',s['user']);self.assertEqual(self.req('/api/account/questionnaire',session=s)[1]['diploma_specialty'],'Инженер-механик')
  with app.db() as c:u=c.execute('SELECT * FROM account_users WHERE id=?',(s['user']['id'],)).fetchone();self.assertNotEqual(u['password'],'employee-password-123');self.assertTrue(password_matches('employee-password-123',u['password']))
  self.assertEqual(self.req('/api/register',self.data())[0],409)
 def test_corporate_development_registration_grants_admin(self):
  d=self.data('Корпоративный');d['dept']='Служба корпоративного развития';self.assertEqual(self.req('/api/register',d)[0],201);s=self.login('корпоративный иван иванович',d['password']);self.assertEqual(s['user']['role'],'admin');self.assertTrue(s['user']['questionnaireComplete']);self.assertEqual(self.req('/api/account/users',session=s)[0],200);self.assertEqual(self.req('/api/admin/attempts',session=s)[0],200)
 def test_other_departments_remain_employee_and_profile_edit_does_not_regrant(self):
  for i,dept in enumerate(DEPARTMENTS[:-1]):
   d=self.data('Сотрудник'+str(i));d.update(dept=dept,role='admin');self.assertEqual(self.req('/api/register',d)[0],201);s=self.login('сотрудник'+str(i)+' иван иванович',d['password']);self.assertEqual(s['user']['role'],'employee');self.assertEqual(self.req('/api/account/users',session=s)[0],403)
  self.assertEqual(self.req('/api/account/profile',dict(surname='Сотрудник3',givenName='Иван',patronymic='Иванович',position='Специалист',dept='Служба корпоративного развития'),s)[0],200);self.assertEqual(self.req('/api/me',session=s)[1]['role'],'employee')
 def test_no_passwordless_login_and_legacy_session(self):
  self.assertEqual(self.req('/api/login',dict(role='employee',employee='Иванов Иван Иванович',position='operator'))[0],400)
  with app.db() as c:c.execute('INSERT INTO sessions(token,role,expires,csrf,employee,position) VALUES(?,?,?,?,?,?)',(hashlib.sha256(b'legacy').hexdigest(),'admin',9999999999,'x','','operator'))
  self.assertEqual(self.req('/api/me',session=dict(cookie='session=legacy',csrf='x'))[1],{'role':None})
 def test_roles_csrf_and_no_self_elevation(self):
  d=self.data();d['role']='admin';self.assertEqual(self.req('/api/register',d)[0],201);s=self.login('иванов иван иванович','employee-password-123');self.assertEqual(s['user']['role'],'employee');self.assertEqual(self.req('/api/account/users',session=s)[0],403);self.assertEqual(self.req('/api/account/users/update',dict(id=s['user']['id'],role='admin'),s)[0],403);a=self.login();self.assertEqual(self.req('/api/account/users/update',dict(id=s['user']['id'],role='admin'),a,csrf=False)[0],403)
 def test_role_and_block_revoke_sessions(self):
  a=self.login();s=self.employee();uid=s['user']['id'];self.assertEqual(self.req('/api/account/users/update',dict(id=uid,role='admin'),a)[0],200);self.assertIsNone(self.req('/api/me',session=s)[1]['role']);s=self.login('иванов иван иванович','employee-password-123');self.assertEqual(s['user']['role'],'admin');self.assertEqual(self.req('/api/account/users/update',dict(id=uid,active=False),a)[0],200);self.assertEqual(self.req('/api/account/users',session=s)[0],403);self.assertEqual(self.req('/api/login',dict(username='иванов иван иванович',password='employee-password-123'))[0],403);self.assertEqual(self.req('/api/account/users/update',dict(id=uid,active=True),a)[0],200)
  for patch in [dict(active=False),dict(role='employee')]:self.assertEqual(self.req('/api/account/users/update',dict(id=a['user']['id'],**patch),a)[0],400)
 def test_password_reset_and_change_revoke_sessions(self):
  a=self.login();s=self.employee();uid=s['user']['id'];self.assertEqual(self.req('/api/account/password',dict(currentPassword='wrong',password='new-password-1234'),s)[0],400);self.assertEqual(self.req('/api/account/password',dict(currentPassword='employee-password-123',password='new-password-1234'),s)[0],200);self.assertIsNone(self.req('/api/me',session=s)[1]['role']);s=self.login('иванов иван иванович','new-password-1234');self.assertEqual(self.req('/api/account/users/update',dict(id=uid,password='reset-password-1234'),a)[0],200);self.assertIsNone(self.req('/api/me',session=s)[1]['role']);self.login('иванов иван иванович','reset-password-1234')
 def test_history_logins_and_private_profile(self):
  s=self.employee();a=self.login();data=self.req('/api/account/users/'+str(s['user']['id'])+'/activity',session=a)[1];self.assertEqual([e['action'] for e in data['events']],['login','registered']);users=self.req('/api/account/users',session=a)[1];u=next(u for u in users if u['id']==s['user']['id']);self.assertEqual(u['profile']['loginCount'],1);self.assertNotIn('password',u);self.assertNotIn('birth_date',u['profile']);self.assertEqual(self.req('/api/account/users/'+str(a['user']['id'])+'/activity',session=s)[0],403)
 def test_questionnaire_saved_once_without_expiry(self):
  s=self.employee();q=self.req('/api/account/questionnaire',session=s)[1];self.assertEqual(self.req('/api/questionnaire',dict(questionnaire={**self.data(), 'address':'Подмена'}),s)[0],200);self.assertEqual(self.req('/api/account/questionnaire',session=s)[1],q)
  with app.db() as c:q['filled_date']='2000-01-01';c.execute('UPDATE account_questionnaires SET questionnaire=? WHERE user_id=?',(json.dumps(q),s['user']['id']))
  self.assertEqual(self.req('/api/questionnaire-status',session=s)[1],{'required':False});self.assertEqual(self.req('/api/start',dict(attraction='initial-operator'),s)[0],200)
 def test_attempt_owner_resume_and_personal_results(self):
  s=self.employee();other=self.employee('Петров');status,attempt,_=self.req('/api/start',dict(attraction='initial-operator'),s);self.assertEqual(status,200);again=self.login('иванов иван иванович','employee-password-123');self.assertEqual(self.req('/api/current',session=again)[1]['id'],attempt['id']);self.assertIsNone(self.req('/api/current',session=other)[1]);self.assertEqual(self.req('/api/account/results',session=other)[1],[]);payload=dict(attempt=attempt['id'],question=attempt['question']['id'],answer=attempt['question']['options'][0]['id']);self.assertEqual(self.req('/api/answer',payload,other)[0],403);self.assertEqual(self.req('/api/answer',payload,again)[0],200)
 def test_legacy_records_not_claimed_or_deleted(self):
  with app.db() as c:c.execute("INSERT INTO attempts(id,employee,started,version,questions,answers,attraction,position,questionnaire) VALUES('legacy','Иванов Иван Иванович',1,'legacy','[]','{}','initial-operator','operator','{}')")
  s=self.employee();self.assertEqual(self.req('/api/account/results',session=s)[1],[]);a=self.login();self.assertTrue(any(r['id']=='legacy' for r in self.req('/api/admin/attempts',session=a)[1]));app.initialize()
  with app.db() as c:self.assertEqual(c.execute("SELECT count(*) n FROM attempts WHERE id='legacy'").fetchone()['n'],1)
 def test_cleaner_hidden_and_new_attempts_rejected(self):
  s=self.employee();modules=self.req('/api/modules')[1];self.assertNotIn('cleaner-basics',[m['id'] for m in modules]);self.assertEqual(self.req('/api/start',dict(attraction='cleaner-basics'),s)[0],400);self.assertEqual(self.req('/api/account/test-position',dict(position='cleaner'),s)[0],400)
 def test_material_audience_isolation_and_download_authorization(self):
  a=self.login();s=self.employee();p=dict(topic='safe-operation',audience='operators',attraction='drop-tower',filename='Материал.pdf',title='Материал',data=base64.b64encode(b'%PDF-material').decode());status,r,_=self.req('/api/admin/training-materials/upload',p,a);self.assertEqual(status,200);key=r['id'];self.assertEqual(self.req('/api/training-materials/'+key)[0],403);self.assertEqual(self.req('/api/training-materials/'+key,session=s)[1],b'%PDF-material');files=self.req('/api/training-materials',session=s)[1];self.assertEqual(files[0]['audience'],'operators');self.assertEqual(self.req('/api/admin/training-materials/upload',p,s)[0],403)
 def test_login_lockout_and_reinitialize_does_not_reset_password(self):
  self.employee()
  for _ in range(10):self.assertEqual(self.req('/api/login',dict(username='missing',password='invalid-password'))[0],403)
  self.assertEqual(self.req('/api/login',dict(username='missing',password='invalid-password'))[0],429)
  a=self.login();self.assertEqual(self.req('/api/account/password',dict(currentPassword='initial-admin-password',password='changed-admin-password'),a)[0],200);app.initialize();self.login('admin','changed-admin-password')
 def upload(self,a,topic='documentation',attraction='drop-tower',audience='general',filename='Документ.pdf'):
  p=dict(topic=topic,attraction=attraction,audience=audience,filename=filename,title=filename,data=base64.b64encode(b'%PDF-learning-material').decode());status,r,_=self.req('/api/admin/training-materials/upload',p,a);self.assertEqual(status,200,r);return r['id']
 def completed(self,s,key,finished,module='initial-operator',pending=False):
  q=dict(id=1,question='Вопрос',options=[] if pending else [dict(id='A',text='Да')],answer=None if pending else 'A',criteria='Критерий',source='Источник');name=s['user']['name'];uid=s['user']['id']
  with app.db() as c:c.execute('INSERT INTO attempts(id,employee,started,finished,version,questions,answers,reviews,attraction,position,user_id) VALUES(?,?,?,?,?,?,?,?,?,?,?)',(key,name,finished-120,finished,'test',json.dumps([q]),json.dumps({'1':'Ответ' if pending else 'A'}),'{}',module,'operator',uid))
 def test_technical_random_rotation_without_repeats_and_resume(self):
  import time
  s=self.employee();self.position(s,'mechanic');expected={k for k in app.MODULES if 'mechanic' in app.available_positions(k)};seen=[]
  for i in range(len(expected)+1):
   status,a,_=self.req('/api/start',{'attraction':'cashier-basics'},s);self.assertEqual(status,200);seen.append(a['attraction']);self.assertEqual(self.req('/api/start',{},s)[1]['id'],a['id'])
   if i==0:
    app.initialize();again=self.login('иванов иван иванович','employee-password-123');self.assertEqual(self.req('/api/current',session=again)[1]['id'],a['id'])
   with app.db() as c:c.execute('UPDATE attempts SET finished=? WHERE id=?',(int(time.time()),a['id']))
  self.assertEqual(set(seen[:len(expected)]),expected);self.assertEqual(len(set(seen[:len(expected)])),len(expected));self.assertNotEqual(seen[-1],seen[-2]);self.position(s,'electrician');self.assertEqual(self.req('/api/start',{},s)[0],200)
  with app.db() as c:self.assertEqual(c.execute('SELECT count(*) n FROM technical_assignments WHERE user_id=? AND position=?',(s['user']['id'],'electrician')).fetchone()['n'],1)
 def test_attestation_register_personal_results_and_regrade(self):
  a=self.login();s=self.employee();other=self.employee('Петров');self.completed(s,'earlier',1700000000);self.completed(s,'repeat',1700086400,module='mill');self.completed(other,'pending',1700172800,pending=True)
  self.assertEqual(self.req('/api/admin/attestation-register',session=s)[0],403);status,r,_=self.req('/api/admin/attestation-register',session=a);self.assertEqual(status,200);self.assertEqual(r['total'],3);self.assertEqual([x['ordinal'] for x in r['rows']],[1,2,3]);self.assertEqual(r['daily'][-1]['total'],3);self.assertEqual(r['rows'][0]['duration'],120);self.assertIn('100%',r['rows'][0]['grade']);self.assertIn('Ожидает проверки',r['rows'][2]['grade']);mine=self.req('/api/account/results',session=s)[1];self.assertEqual({x['id'] for x in mine},{'earlier','repeat'});self.assertEqual({x['duration'] for x in mine},{120})
  self.assertEqual(self.req('/api/admin/review',dict(attempt='pending',question=1,score=1,note='Проверено'),a)[0],200);r=self.req('/api/admin/attestation-register',session=a)[1];self.assertIn('100%',r['rows'][2]['grade']);status,csv,h=self.req('/api/admin/attestation-register.csv',session=a);self.assertEqual(status,200);self.assertIn('Время прохождения',csv.decode('utf-8-sig'));self.assertIn('Волгоград',csv.decode('utf-8-sig'))
 def test_documentation_acknowledgements_versions_and_deletion(self):
  a=self.login();s=self.employee();other=self.employee('Петров');first=self.upload(a);p=dict(attraction='drop-tower',studied=True,documentIds=[first]);self.assertEqual(self.req('/api/account/documentation-study',p,s)[0],200);rows=self.req('/api/account/documentation-studies',session=s)[1];self.assertEqual([r['material_id'] for r in rows],[first]);self.assertEqual(self.req('/api/account/documentation-studies',session=other)[1],[]);self.assertEqual(self.req('/api/admin/documentation-studies',session=s)[0],403)
  second=self.upload(a,filename='Новая инструкция.pdf');p['documentIds']=[first,second];self.assertEqual(len(self.req('/api/account/documentation-studies',session=s)[1]),1);self.assertEqual(self.req('/api/account/documentation-study',p,s)[0],200);self.assertEqual(len(self.req('/api/account/documentation-studies',session=s)[1]),2);self.assertEqual(self.req('/api/admin/training-materials/delete',dict(id=first,confirmation=first),a)[0],200);rows=self.req('/api/admin/documentation-studies',session=a)[1];self.assertEqual(len(rows),2);self.assertTrue(next(r for r in rows if r['material_id']==first)['deleted']);self.assertEqual(self.req('/api/account/documentation-study',dict(attraction='drop-tower',studied=False,documentIds=[second]),s)[0],200);self.assertEqual(len(self.req('/api/account/documentation-studies',session=s)[1]),1)
 def test_organizational_upload_replace_and_scope_validation(self):
  a=self.login();s=self.employee();key=self.upload(a,topic='organizational',attraction='organization');p=dict(id=key,filename='Редакция.docx',title='Новая редакция',data=base64.b64encode(b'updated-file').decode());self.assertEqual(self.req('/api/admin/training-materials/replace',p,s)[0],403);status,result,_=self.req('/api/admin/training-materials/replace',p,a);self.assertEqual(status,200);self.assertEqual(self.req('/api/training-materials/'+key,session=s)[0],404);self.assertEqual(self.req('/api/training-materials/'+result['id'],session=s)[1],b'updated-file');files=self.req('/api/training-materials',session=s)[1];self.assertEqual(files[0]['topic'],'organizational');self.assertEqual(files[0]['attraction'],'organization')
 def test_learning_leaderboard_uses_confirmed_study_and_graded_tests(self):
  a=self.login();s=self.employee();other=self.employee('Петров');material=self.upload(a,topic='safe-operation',audience='technical');self.assertEqual(self.req('/api/account/materials-study',dict(topic='safe-operation',audience='technical',attraction='drop-tower',studied=True,documentIds=[material]),s)[0],200);self.completed(s,'test-score',1700000000);self.completed(other,'ungraded',1700000100,pending=True);self.assertEqual(self.req('/api/learning-leaderboard')[0],403);rows=self.req('/api/learning-leaderboard',session=s)[1]['rows'];mine=next(r for r in rows if r['id']==s['user']['id']);self.assertEqual((mine['studiedModules'],mine['studiedDocuments'],mine['completedTests'],mine['averageScore']),(1,1,1,100));otherrow=next(r for r in rows if r['id']==other['user']['id']);self.assertEqual(otherrow['completedTests'],0);self.assertIsNone(otherrow['averageScore']);self.assertEqual(otherrow['pendingTests'],1)
 def test_in_app_messages_targets_deduplication_and_read_privacy(self):
  a=self.login();s=self.employee();other=self.employee('Петров');p=dict(target='users',userIds=[s['user']['id']],subject='Обучение',body='Изучите материалы',email=False,requestId='test-request-123456789');self.assertEqual(self.req('/api/admin/notifications',p,s)[0],403);status,r,_=self.req('/api/admin/notifications',p,a);self.assertEqual(status,201);self.assertEqual(r['created'],1);self.assertEqual(self.req('/api/admin/notifications',p,a)[1]['created'],0);own=self.req('/api/notifications',session=s)[1];self.assertEqual(own['unread'],1);self.assertEqual(self.req('/api/notifications',session=other)[1]['items'],[]);key=own['items'][0]['id'];self.assertEqual(self.req('/api/notifications/'+str(key)+'/read',{},other)[0],400);self.assertEqual(self.req('/api/notifications/'+str(key)+'/read',{},s)[0],200);self.assertEqual(self.req('/api/notifications',session=s)[1]['unread'],0);history=self.req('/api/admin/notifications',session=a)[1];self.assertIsNotNone(history['items'][0]['read_at'])
 def test_email_confirmation_and_relay_queue_without_real_emails(self):
  from unittest.mock import patch
  import messaging,re
  a=self.login();s=self.employee();other=self.employee('Петров');self.assertEqual(self.req('/api/notification-preferences',dict(email='employee@example.com',emailEnabled=True),s)[0],400);self.assertEqual(self.req('/api/notification-preferences',dict(email='employee@example.com',emailEnabled=False),s)[0],200)
  with patch('messaging.mail_ready',return_value=True),patch('messaging.send_email') as sender:
   self.assertEqual(self.req('/api/email/request-verification',{},s)[0],200);text=sender.call_args.args[2];token=re.search('verifyEmail=([a-f0-9]+)',text)[1];self.assertEqual(self.req('/api/email/verify',dict(token=token),other)[0],400);self.assertEqual(self.req('/api/email/verify',dict(token=token),s)[0],200);self.assertEqual(self.req('/api/email/verify',dict(token=token),s)[0],400);self.assertEqual(self.req('/api/email/request-verification',{},s)[0],429)
   p=dict(target='users',userIds=[s['user']['id']],subject='Письмо',body='Тестовое сообщение',email=True,requestId='mail-test-request-123456');self.assertEqual(self.req('/api/admin/notifications',p,a)[0],201)
  sent=[];result=messaging.process_mail(app.db,mailer=lambda *args:sent.append(args),ready=lambda:True);self.assertEqual(result['sent'],1);self.assertEqual(sent[0][0],'employee@example.com');self.assertEqual(messaging.SENDER,'e.strelnikov@centralparkvlg.ru');self.assertEqual(messaging.process_mail(app.db,mailer=lambda *args:sent.append(args),ready=lambda:True)['sent'],0);prefs=self.req('/api/notification-preferences',session=s)[1];self.assertTrue(prefs['emailVerified']);self.assertNotIn('token_hash',prefs)
  self.assertEqual(self.req('/api/notification-preferences',dict(email='new@example.com',emailEnabled=False),s)[0],200);self.assertFalse(self.req('/api/notification-preferences',session=s)[1]['emailVerified'])
 def test_email_failures_retry_limit_and_scheduled_in_app_messages(self):
  import messaging,time
  from unittest.mock import patch
  a=self.login();s=self.employee();uid=s['user']['id']
  with app.db() as c:c.execute('INSERT INTO notification_preferences(user_id,email,email_verified,email_enabled) VALUES(?,?,1,1)',(uid,'verified@example.com'))
  p=dict(target='users',userIds=[uid],subject='Расписание',body='Будущее сообщение',email=True,requestId='schedule-request-123456',deliverAt='2090-01-01T12:00:00+04:00')
  with patch('messaging.mail_ready',return_value=True):self.assertEqual(self.req('/api/admin/notifications',p,a)[0],400);p.pop('deliverAt');self.assertEqual(self.req('/api/admin/notifications',p,a)[0],201)
  def failed(*args):raise RuntimeError('fake relay failure')
  for i in range(6):messaging.process_mail(app.db,mailer=failed,ready=lambda:True,now=int(time.time())+i*4000)
  with app.db() as c:r=c.execute('SELECT email_attempts,email_status FROM notifications').fetchone();self.assertEqual((r['email_attempts'],r['email_status']),(5,'failed'))

if __name__=='__main__':unittest.main()
