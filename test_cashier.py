import base64,hashlib,http.client,json,os,tempfile,threading,time,unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
import app

class CashierTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();app.DB_PATH=self.tmp.name+'/test.sqlite'
  self.env=patch.dict(os.environ,{'ADMIN_PASSWORD':'test-admin-password','COOKIE_SECURE':'0','DATABASE_URL':''});self.env.start();app.initialize()
  self.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);threading.Thread(target=self.server.serve_forever,daemon=True).start()
 def tearDown(self):self.server.shutdown();self.server.server_close();self.env.stop();self.tmp.cleanup()
 def req(self,path,p=None,session=None):
  c=http.client.HTTPConnection('127.0.0.1',self.server.server_port);headers={'Content-Type':'application/json'}
  if session:headers.update(Cookie=session['cookie'],**{'X-CSRF-Token':session['csrf']})
  c.request('GET' if p is None else 'POST',path,None if p is None else json.dumps(p),headers);r=c.getresponse();raw=r.read();status=r.status;h=dict(r.getheaders());c.close();data=json.loads(raw) if h['Content-Type'].startswith('application/json') else raw;return status,data,h
 def employee(self,surname='Проверка',position='cashier',department='Дирекция'):
  p=dict(surname=surname,givenName='Тест',patronymic='Тестович',dept=department,position='Кассир',birth_date='1990-01-01',address='Волгоград',phone='+79991234567',email='test@example.invalid',education='Высшее',diploma_specialty='Специалист',password='test-employee-password',personal_data_consent=True,consent_version=app.CONSENT_VERSION)
  status,u,_=self.req('/api/register',p);self.assertEqual(status,201,u)
  status,login,h=self.req('/api/login',dict(username=u['username'],password=p['password']));self.assertEqual(status,200,login)
  session=dict(cookie=h['Set-Cookie'].split(';')[0],csrf=login['csrf'],uid=login['user']['id']);self.assertEqual(self.req('/api/account/test-position',dict(position=position),session)[0],200);return session
 def start(self,s):
  status,a,_=self.req('/api/start',dict(attraction='cashier-basics'),s);self.assertEqual(status,200,a);return a
 def ids(self,aid):
  with app.db() as c:row=c.execute('SELECT questions FROM attempts WHERE id=?',(aid,)).fetchone();return [q['id'] for q in json.loads(row['questions'])]
 def test_bank_exact_and_public_metadata(self):
  self.assertEqual(len(app.CASHIER['questions']),29)
  self.assertTrue(all(len(q['options'])==4 and q['answer'] in [o['id'] for o in q['options']] for q in app.CASHIER['questions']))
  status,modules,_=self.req('/api/modules');m=next(m for m in modules if m['id']=='cashier-basics');self.assertEqual((m['ticket_count'],m['questions'],m['price_questions']),(20,29,0))
  self.assertTrue(all(q['id'].startswith('CASH-DOC-') for q in app.CASHIER['questions']))
 def test_twenty_and_fresh_question_priority(self):
  history=[];all_ids={q['id'] for q in app.CASHIER['questions']};seen=set()
  for i in range(8):
   ids=app.ticket('cashier-basics','cashier',history);self.assertEqual((len(ids),len(set(ids))),(20,20));self.assertTrue(set(ids)<=all_ids)
   if history:self.assertEqual(len(set(ids)-{q['id'] for q in json.loads(history[0]['questions'])}),9)
   if i==1:self.assertEqual(set(ids)|seen,all_ids)
   history.insert(0,{'questions':json.dumps([{'id':qid} for qid in ids])});seen.update(ids)
 def test_full_result_history_and_repeat(self):
  s=self.employee();a=self.start(s);aid=a['id'];first=set(self.ids(aid));bank={q['id']:q for q in app.CASHIER['questions']}
  self.assertEqual(self.start(s)['id'],aid)
  with app.db() as c:c.execute('UPDATE attempts SET started=? WHERE id=?',(int(time.time())-65,aid))
  for index in range(20):
   q=a['question'];self.assertNotIn('answer',q);answer=bank[q['id']]['answer']
   if index>=18:answer=next(o['id'] for o in q['options'] if o['id']!=answer)
   status,a,_=self.req('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),s);self.assertEqual(status,200,a)
  self.assertTrue(a['finished']);self.assertEqual([a[k] for k in ['total','answered','correct','incorrect','unanswered','pending']],[20,20,18,2,0,0]);self.assertGreaterEqual(a['duration'],65)
  rows=self.req('/api/account/results',session=s)[1];self.assertEqual(rows[0]['answered'],20);self.assertEqual(rows[0]['incorrect'],2)
  b=self.start(s);self.assertNotEqual(b['id'],aid);self.assertEqual(len(set(self.ids(b['id']))-first),9)
  old=self.req('/api/account/attempt/'+aid,session=s)[1];self.assertEqual(old['id'],aid);self.assertEqual(old['correct'],18)
  other=self.employee('Другой');self.assertEqual(self.req('/api/account/attempt/'+aid,session=other)[0],403);self.assertEqual(self.req('/api/finish',dict(attempt=aid),other)[0],403)
 def test_partial_and_timeout_counts(self):
  s=self.employee();a=self.start(s);aid=a['id'];bank={q['id']:q for q in app.CASHIER['questions']}
  for i in range(3):
   q=a['question'];answer=bank[q['id']]['answer'] if i<2 else next(o['id'] for o in q['options'] if o['id']!=bank[q['id']]['answer'])
   status,a,_=self.req('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),s);self.assertEqual(status,200)
  status,a,_=self.req('/api/finish',dict(attempt=aid),s);self.assertEqual(status,200);self.assertEqual([a[k] for k in ['answered','correct','incorrect','unanswered']],[3,2,1,17])
  self.assertEqual(self.req('/api/finish',dict(attempt=aid),s)[1]['duration'],a['duration'])
  b=self.start(s)
  with app.db() as c:c.execute('UPDATE attempts SET deadline=? WHERE id=?',(int(time.time())-1,b['id']))
  a=self.req('/api/current',session=s)[1];self.assertTrue(a['timed_out']);self.assertEqual((a['answered'],a['incorrect'],a['unanswered']),(0,0,20))
 def test_source_protection_and_persistence(self):
  s=self.employee();self.assertEqual(self.req('/api/admin/cashier-source',session=s)[0],403)
  admin=self.employee('Стрельников')
  self.assertEqual(self.req('/api/admin/cashier-source',session=admin)[1],(app.ROOT/'sources'/'cashier-test.docx').read_bytes())
  a=self.start(s);self.req('/api/finish',dict(attempt=a['id']),s);first=set(self.ids(a['id']));app.initialize();b=self.start(s);self.assertEqual(len(set(self.ids(b['id']))-first),9)
 def test_named_administrators_and_leaderboard_privacy(self):
  people=[]
  for surname in ['СТРЕЛЬНИКОВ','Петросян','Исалиева','Зиборова','Еркин','Петров']:
   session=self.employee(surname);profile=self.req('/api/me',session=session)[1]['user'];people.append(session)
   self.assertEqual(profile['role'],'employee' if surname=='Петров' else 'admin')
   with app.db() as c:c.execute('INSERT INTO documentation_studies(user_id,material_id,attraction,filename,title,content_hash,employee,department,studied_at) VALUES(?,?,?,?,?,?,?,?,?)',(session['uid'],'test-doc','drop-tower','test.pdf','Тест','hash',profile['name'],'Дирекция',int(time.time())))
  rows=self.req('/api/learning-leaderboard',session=people[-1])[1]['rows'];self.assertEqual([r['employee'] for r in rows],['Петров Тест Тестович'])
 def test_existing_named_account_is_promoted(self):
  session=self.employee('Зиборова')
  with app.db() as c:c.execute("UPDATE account_users SET role='employee' WHERE id=?",(session['uid'],))
  app.initialize();self.assertEqual(self.req('/api/me',session=session)[1]['role'],'admin')
 def test_uploaded_department_test_and_file_permissions(self):
  manager=self.employee('Стрельников');staff=self.employee('Кассир',department='Служба кассиров');other=self.employee('Оператор',position='operator',department='Служба сервиса');ordinary_admin=self.employee('Руководитель',department='Служба корпоративного развития')
  raw=(app.ROOT/'sources'/'cashier-test.docx').read_bytes();payload=dict(department='Служба кассиров',filename='Тест_Кассиры.docx',name='Назначенный тест кассиров',data=base64.b64encode(raw).decode())
  for session in [staff,other,ordinary_admin]:
   self.assertEqual(self.req('/api/admin/test-banks/upload',payload,session)[0],403)
   self.assertEqual(self.req('/api/admin/training-materials/upload',{},session)[0],403)
   self.assertEqual(self.req('/api/admin/test-banks',session=session)[0],403)
  status,uploaded,_=self.req('/api/admin/test-banks/upload',payload,manager);self.assertEqual(status,201,uploaded);self.assertEqual((uploaded['questions'],uploaded['ticket_count']),(29,20))
  modules=self.req('/api/modules',session=staff)[1];self.assertEqual([m['id'] for m in modules],[uploaded['id']]);self.assertEqual(self.req('/api/admin/test-banks',session=manager)[1]['banks'][0]['active'],True)
  self.assertEqual(self.req('/api/admin/test-banks/source/'+uploaded['id'],session=staff)[0],403)
  self.assertEqual(self.req('/api/admin/test-banks/source/'+uploaded['id'],session=manager)[1],raw)
  self.assertEqual(self.req('/api/start',dict(attraction=uploaded['id']),other)[0],400)
  a=self.start(staff);self.assertEqual(a['attraction'],uploaded['id']);self.assertEqual(a['total'],20);self.assertNotIn('answer',a['question']);self.assertTrue(a['question']['id'].startswith('UP-'))
  first=set(self.ids(a['id']));self.assertEqual(self.req('/api/finish',dict(attempt=a['id']),staff)[0],200);b=self.start(staff);self.assertEqual(len(set(self.ids(b['id']))-first),9)
  # Replacing removes the old source and unfinished attempt, preserving finished results.
  status,replacement,_=self.req('/api/admin/test-banks/upload',{**payload,'name':'Новая версия'},manager);self.assertEqual(status,201);self.assertNotEqual(self.start(staff)['id'],b['id'])
  self.assertEqual(self.req('/api/admin/test-banks/source/'+uploaded['id'],session=manager)[0],404)
  self.assertEqual(self.req('/api/account/attempt/'+b['id'],session=staff)[0],403)
  self.assertEqual(self.req('/api/account/attempt/'+a['id'],session=staff)[1]['attraction_name'],'Назначенный тест кассиров')
  self.assertEqual(self.req('/api/admin/protocol/'+a['id'],session=manager)[0],200)
  self.assertEqual(self.req('/api/admin/cashier-source',session=manager)[0],404)
  self.assertEqual(self.req('/api/admin/test-banks/builtin/cashier-basics--cashier',session=manager)[0],404)
  self.assertFalse(any(r['department']=='Служба кассиров' for r in self.req('/api/admin/test-banks',session=manager)[1]['builtins']))
  new=self.start(staff);self.assertEqual(new['attraction'],replacement['id'])
  status,error,_=self.req('/api/admin/test-banks/upload',{**payload,'data':base64.b64encode(b'bad').decode()},manager);self.assertEqual(status,400)
  active=[m for m in self.req('/api/admin/test-banks',session=manager)[1]['banks'] if m['active']];self.assertEqual([m['id'] for m in active],[replacement['id']])
  for topic,attraction in [('organizational','organization'),('safe-operation','drop-tower')]:
   data=dict(topic=topic,attraction=attraction,audience='general',filename='test.pdf',title='Документ',data=base64.b64encode(b'%PDF-test').decode());self.assertEqual(self.req('/api/admin/training-materials/upload',data,manager)[0],200)
 def test_service_files_are_private_and_downloadable(self):
  manager=self.employee('Еркин');staff=self.employee('Сотрудник')
  status,data,_=self.req('/api/admin/test-banks',session=manager);self.assertEqual(status,200)
  self.assertEqual(data['departments'],list(app.TEST_SERVICES))
  self.assertEqual({r['department'] for r in data['builtins']},set(app.TEST_SERVICES))
  import io,zipfile,xml.etree.ElementTree as ET
  for file in data['builtins']:
   self.assertEqual(self.req(file['download'],session=staff)[0],403)
   status,raw,headers=self.req(file['download'],session=manager);self.assertEqual(status,200)
   with zipfile.ZipFile(io.BytesIO(raw)) as archive:ET.fromstring(archive.read('word/document.xml'))
  self.assertEqual(self.req('/api/admin/test-banks/builtin/unknown',session=manager)[0],404)
 def test_combined_mechanic_bank_source_and_section_quota(self):
  from testbanks import parse_docx
  raw=(app.ROOT/'sources'/'mechanic-test.docx').read_bytes();imported=parse_docx(raw,'ТЕСТ_Эксплуатация.docx')
  self.assertEqual(imported['questions'],app.MECHANIC['questions']);self.assertEqual(len(imported['questions']),119)
  self.assertNotIn('Акт технического состояния оформляется:',[q['question'] for q in imported['questions']])
  self.assertEqual(len({q['section'] for q in imported['questions']}),7)
  s=self.employee('Механик',position='mechanic',department='Служба эксплуатации')
  modules=self.req('/api/modules',session=s)[1];self.assertEqual([m['id'] for m in modules if 'mechanic' in m['positions']],['mechanic-combined'])
  a=self.req('/api/start',{},s)[1];self.assertEqual((a['attraction'],a['total'],a['position']),('mechanic-combined',20,'mechanic'));self.assertLessEqual(a['remaining'],1200);self.assertGreater(a['remaining'],1190)
  self.assertTrue(a['question']['test_source']);self.assertNotIn('answer',a['question'])
  with app.db() as c:qs=json.loads(c.execute('SELECT questions FROM attempts WHERE id=?',(a['id'],)).fetchone()['questions'])
  self.assertEqual(sum('ГОСТ' in q['section'].upper() for q in qs),5);self.assertEqual(len({q['section'] for q in qs}),7)
  first={q['id'] for q in qs};self.assertEqual(self.req('/api/finish',{'attempt':a['id']},s)[0],200)
  b=self.req('/api/start',{},s)[1];self.assertFalse(first.intersection(self.ids(b['id'])))
  manager=self.employee('Стрельников');files=self.req('/api/admin/test-banks',session=manager)[1]['builtins'];self.assertEqual(len([f for f in files if f['department']=='Служба эксплуатации']),1)
  file=next(f for f in files if f['department']=='Служба эксплуатации');self.assertEqual(self.req(file['download'],session=manager)[1],raw)
 def test_mechanic_selection_rotation_and_replacement_validation(self):
  from testbanks import select_questions
  history=[];previous=set()
  for i in range(20):
   ids=select_questions(app.MECHANIC,history);qs=[q for q in app.MECHANIC['questions'] if q['id'] in ids]
   self.assertEqual((len(ids),len(set(ids))),(20,20));self.assertEqual(sum('ГОСТ' in q['section'].upper() for q in qs),5);self.assertEqual(len({q['section'] for q in qs}),7)
   if i<5:self.assertFalse(previous.intersection(ids))
   previous=set(ids);history.insert(0,{'questions':json.dumps(qs)})
  manager=self.employee('Еркин');payload=dict(department='Служба эксплуатации',filename='ТЕСТ.docx',name='Механики',data=base64.b64encode((app.ROOT/'sources'/'cashier-test.docx').read_bytes()).decode())
  self.assertEqual(self.req('/api/admin/test-banks/upload',payload,manager)[0],400)
  payload['data']=base64.b64encode((app.ROOT/'sources'/'mechanic-test.docx').read_bytes()).decode();status,bank,_=self.req('/api/admin/test-banks/upload',payload,manager);self.assertEqual(status,201)
  staff=self.employee('Механик',position='mechanic',department='Служба эксплуатации');a=self.req('/api/start',{},staff)[1];self.assertEqual(a['attraction'],bank['id'])
  with app.db() as c:qs=json.loads(c.execute('SELECT questions FROM attempts WHERE id=?',(a['id'],)).fetchone()['questions'])
  self.assertEqual(sum('ГОСТ' in q['section'].upper() for q in qs),5)
 def test_word_protocol_permissions_snapshot_and_date(self):
  import io,zipfile,xml.etree.ElementTree as ET
  staff=self.employee('Протокол',position='cashier',department='Служба кассиров');manager=self.employee('Стрельников');a=self.start(staff);url='/api/admin/protocol/'+a['id']
  self.assertEqual(self.req(url,session=staff)[0],403);self.assertEqual(self.req(url)[0],403);self.assertEqual(self.req(url,session=manager)[0],400)
  bank={q['id']:q for q in app.CASHIER['questions']};q=a['question'];self.req('/api/answer',dict(attempt=a['id'],question=q['id'],answer=bank[q['id']]['answer']),staff)
  self.req('/api/finish',dict(attempt=a['id']),staff)
  with app.db() as c:
   c.execute('UPDATE attempts SET started=?,finished=? WHERE id=?',(1794891600,1794891743,a['id']))
   c.execute('UPDATE account_users SET profile=? WHERE id=?',(json.dumps({'dept':'Дирекция'}),staff['uid']))
  status,raw,headers=self.req(url,session=manager);self.assertEqual(status,200);self.assertIn('application/vnd.openxmlformats',headers['Content-Type']);self.assertIn('attachment;',headers['Content-Disposition'])
  with zipfile.ZipFile(io.BytesIO(raw)) as archive:
   root=ET.fromstring(archive.read('word/document.xml'));text='\n'.join(n.text or '' for n in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
   self.assertIn('Структурное подразделение: Служба кассиров',text);self.assertNotIn('Дирекция',text)
   for expected in ['Протокол Тест Тестович','Количество вопросов: 20','Правильных ответов: 1','Неправильных ответов: 0','Без ответа: 19','Затраченное время: 2 мин 23 сек','Дата формирования протокола: 17.11.2026','Ответ сотрудника:','Правильный ответ:']:self.assertIn(expected,text)
   self.assertEqual(text.count('Правильный ответ:'),20)
   from datetime import datetime,timezone
   stamp=datetime.fromtimestamp(1794891743,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ');self.assertIn(stamp,archive.read('docProps/core.xml').decode())
  self.assertEqual(self.req('/api/admin/protocol/missing',session=manager)[0],404)
 def test_electrician_combined_ticket_rotation_and_source(self):
  from testbanks import parse_docx,select_questions
  raw=(app.ROOT/'sources'/'electrician-test.docx').read_bytes();parsed=parse_docx(raw,'ТЕСТ_Энергетики.docx');self.assertEqual(parsed['questions'],app.ELECTRICIAN['questions']);self.assertEqual(len(parsed['questions']),110)
  self.assertTrue(all('✔' not in o['text'] for q in parsed['questions'] for o in q['options']))
  staff=self.employee('Электрик',position='electrician',department='Служба энергетики');modules=self.req('/api/modules',session=staff)[1];self.assertEqual([m['id'] for m in modules if 'electrician' in m['positions']],['electrician-combined'])
  history=[];previous=set()
  for index in range(12):
   ids=select_questions(app.ELECTRICIAN,history);qs=[q for q in parsed['questions'] if q['id'] in ids];self.assertEqual((len(ids),len(set(ids))),(20,20));self.assertEqual(sum('ЭЛЕКТРОБЕЗОПАСНОСТ' in q['section'].upper() for q in qs),5);self.assertEqual(len({q['section'] for q in qs}),7)
   if index<4:self.assertFalse(previous.intersection(ids))
   previous=set(ids);history.insert(0,{'questions':json.dumps(qs)})
  status,a,_=self.req('/api/start',{},staff);self.assertEqual(status,200,a);self.assertEqual((a['attraction'],a['total']),('electrician-combined',20));self.assertTrue(a['question']['test_source']);self.assertGreater(a['remaining'],1190)
  first=set(self.ids(a['id']));self.assertEqual(self.req('/api/finish',{'attempt':a['id']},staff)[0],200);b=self.req('/api/start',{},staff)[1];self.assertFalse(first.intersection(self.ids(b['id'])))
  manager=self.employee('Еркин');files=self.req('/api/admin/test-banks',session=manager)[1]['builtins'];files=[f for f in files if f['department']=='Служба энергетики'];self.assertEqual(len(files),1);self.assertEqual(self.req(files[0]['download'],session=manager)[1],raw)
 def test_operator_two_banks_half_ticket_and_rotation(self):
  manager=self.employee('Еркин');staff=self.employee('Оператор',position='operator',department='Служба сервиса')
  modules=self.req('/api/modules',session=staff)[1];self.assertEqual([m['id'] for m in modules if m['positions']],['operator-primary','operator-secondary','electrician-combined','mechanic-combined','cashier-basics'])
  for kind,total,count in [('primary',77,38),('secondary',32,16)]:
   module='operator-'+kind;bank=app.OPERATOR_BANKS[kind];self.assertEqual(len(bank['questions']),total)
   status,a,_=self.req('/api/start',{'attraction':module},staff);self.assertEqual(status,200,a);self.assertEqual(a['total'],count);self.assertGreater(a['remaining'],1790 if kind=='primary' else 1190);self.assertLessEqual(a['remaining'],1800 if kind=='primary' else 1200);first=set(self.ids(a['id']))
   self.req('/api/finish',{'attempt':a['id']},staff);b=self.req('/api/start',{'attraction':module},staff)[1];self.assertFalse(first.intersection(self.ids(b['id'])));self.req('/api/finish',{'attempt':b['id']},staff)
   result=self.req('/api/account/attempt/'+a['id'],session=staff)[1];self.assertNotIn('details',result)
  files=self.req('/api/admin/test-banks',session=manager)[1]['builtins'];self.assertEqual(len([f for f in files if f['department']=='Служба сервиса']),2)
 def test_highlighted_import_matches_supplied_answers(self):
  from testbanks import parse_docx
  imported=parse_docx((app.ROOT/'sources'/'cashier-test.docx').read_bytes(),'Тест_Кассиры.docx')
  self.assertEqual([(q['question'],q['options'],q['answer']) for q in imported['questions']],[(q['question'],q['options'],q['answer']) for q in app.CASHIER['questions']])
 def test_other_roles_cannot_take_cashier_bank(self):
  s=self.employee(position='operator');self.assertEqual(self.req('/api/start',dict(attraction='cashier-basics'),s)[0],400)

if __name__=='__main__':unittest.main()
