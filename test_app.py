import http.client, json, os, tempfile, threading, unittest
from contextlib import nullcontext
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import app

class TestingSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();app.DB_PATH=cls.tmp.name+'/test.db'
        os.environ.update(ADMIN_PASSWORD='test-admin-password',EMPLOYEE_ACCESS_CODE='test-employee-code',COOKIE_SECURE='0')
        app.initialize();cls.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
        cls.port=cls.server.server_port;threading.Thread(target=cls.server.serve_forever,daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.tmp.cleanup()

    def setUp(self):
        app.LIMITS.clear()
        with app.db() as c:
            for table in ('account_questionnaires','account_events','account_limits','sessions','attempts','questionnaires','audit','training_materials','documentation_studies','technical_assignments','notification_preferences','notifications'):c.execute('DELETE FROM '+table)
            c.execute("DELETE FROM account_users WHERE username!='admin'")

    def request(self,path,data=None,session=None,csrf=True,extra=None,survey=True):
        if path=='/api/start' and isinstance(data,dict) and survey and 'questionnaire' not in data:
            data=dict(data,questionnaire={k:('1990-01-01' if k=='birth_date' else 'Тест анкеты') for k,_,_ in app.QUESTIONNAIRE_FIELDS})
            data['questionnaire'].update(personal_data_consent=True,consent_version=app.CONSENT_VERSION)
        c=http.client.HTTPConnection('127.0.0.1',self.port);headers={'Content-Type':'application/json'}
        if session:
            headers['Cookie']=session['cookie']
            if csrf:headers['X-CSRF-Token']=session['csrf']
        headers.update(extra or {})
        forced=None
        if path=='/api/start' and isinstance(data,dict) and data.get('attraction') in app.TECHNICAL_BY_ATTRACTION:
            # Bank tests pin the server RNG; clients cannot select technical modules.
            forced=data['attraction']
        with patch('app.secrets.choice',return_value=forced) if forced else nullcontext():
            c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers)
            r=c.getresponse();cookie=r.getheader('Set-Cookie');raw=r.read();status=r.status;c.close()
        return status,json.loads(raw),cookie

    def employee_login(self,employee='Иванов Иван Иванович',position='operator'):
        parts=employee.split();profile=dict(surname=parts[0],givenName=parts[1] if len(parts)>1 else 'Иван',patronymic=(' '.join(parts[2:]) if len(parts)>2 else 'Тестовый')+(' '+position if position!='operator' else ''),dept='Служба эксплуатации',position='Тестовая должность',birth_date='1990-01-01',address='Волгоград',education='Высшее',diploma_specialty='Инженер',additional_education='',professional_advantages='Профессиональные навыки',personal_data_consent=True,consent_version=app.CONSENT_VERSION,password='employee-test-password')
        status,created,_=self.request('/api/register',profile)
        self.assertIn(status,(201,409))
        username=' '.join(profile[k] for k in ('surname','givenName','patronymic')).casefold()
        status,data,cookie=self.request('/api/login',dict(username=username,password=profile['password']))
        if status==200:
            session=dict(cookie=cookie.split(';')[0],csrf=data['csrf']);status,data,_=self.request('/api/account/test-position',dict(position=position),session)
        return status,data,cookie

    def login(self,role='employee'):
        if role=='admin':status,data,cookie=self.request('/api/login',dict(username='admin',password='test-admin-password'))
        else:status,data,cookie=self.employee_login()
        self.assertEqual(status,200);self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie)
        return dict(cookie=cookie.split(';')[0],csrf=data['csrf'])

    def test_consent_template_and_download(self):
        import io,zipfile
        import xml.etree.ElementTree as ET
        employee=self.login()
        self.assertEqual(self.request('/api/consent-template')[0],403)
        status,template,_=self.request('/api/consent-template',session=employee)
        self.assertEqual(status,200)
        self.assertIn('ИИ-агентов',template['text'])
        self.assertEqual(template['version'],app.CONSENT_VERSION)
        self.assertEqual(self.request('/api/consent-document',{'questionnaire':{}},employee,csrf=False)[0],403)
        # Saved registration data takes precedence over client-supplied fields.
        c=http.client.HTTPConnection('127.0.0.1',self.port)
        c.request('POST','/api/consent-document',json.dumps({'questionnaire':{'employee':'Подмена ФИО','birth_date':'1990-01-02'}}),{'Content-Type':'application/json','Cookie':employee['cookie'],'X-CSRF-Token':employee['csrf']})
        response=c.getresponse();raw=response.read()
        self.assertEqual(response.status,200)
        self.assertIn('attachment',response.getheader('Content-Disposition'))
        self.assertEqual(response.getheader('Cache-Control'),'no-store')
        c.close()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            root=ET.fromstring(z.read('word/document.xml'))
        text=''.join(root.itertext())
        self.assertIn('Иванов Иван Иванович',text)
        self.assertIn('01.01.1990',text)
        self.assertNotIn('Подмена ФИО',text)
        self.assertIn('ИИ-агентов',text)

    def test_full_flow_security_and_review(self):
        employee=self.login();_,other_data,other_cookie=self.employee_login('Петров Пётр Петрович');other=dict(cookie=other_cookie.split(';')[0],csrf=other_data['csrf']);admin=self.login('admin')
        self.assertEqual(self.request('/api/admin/attempts',session=employee)[0],403)
        self.assertEqual(self.request('/api/start',dict(employee='Тест 001'),employee,csrf=False)[0],403)
        self.assertEqual(self.request('/api/start',dict(employee='Тест'),employee,extra={'Origin':'https://evil.example'})[0],403)
        status,current,_=self.request('/api/start',dict(employee='Тест 001'),employee);self.assertEqual(status,200)
        aid=current['id'];self.assertNotIn('answer',current['question']);self.assertNotIn('source',current['question'])
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=current['question']['id'],answer='А'),other)[0],403)
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=999,answer='А'),employee)[0],400)
        for i in range(15):
            q=current['question'];self.assertEqual(current['answered'],i)
            answer=app.QUESTIONS[q['id']]['answer'] if q['options'] else 'Ответ для ручной проверки'
            status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),employee)
            self.assertEqual(status,200)
        self.assertTrue(current['finished']);self.assertEqual(current['correct'],13);self.assertEqual(current['pending'],2)
        self.assertEqual(current['evaluated'],13)
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=1,answer='А'),employee)[0],400)
        a=self.request('/api/admin/attempt/'+aid,session=admin)[1]
        for q in a['questions']:
            if not q['options']:
                self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено специалистом'),employee)[0],403)
                self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено специалистом'),admin)[0],200)
        app.initialize() # Инициализация после рестарта не уничтожает результаты.
        a=self.request('/api/current',session=employee)[1]
        self.assertEqual((a['correct'],a['evaluated'],a['pending']),(15,15,0))
        self.assertEqual(self.request('/api/logout',{},employee)[0],200)
        self.assertEqual(self.request('/api/current',session=employee)[0],403)

    def test_analytics_access_and_review_updates(self):
        employee=self.login();admin=self.login('admin')
        self.assertEqual(self.request('/api/admin/analytics')[0],403)
        self.assertEqual(self.request('/api/admin/analytics',session=employee)[0],403)
        status,data,_=self.request('/api/admin/analytics',session=admin)
        self.assertEqual(status,200);self.assertEqual(len(data['services']),5)
        self.assertEqual(data['pass_percent'],80)
        self.assertEqual(data['overall']['completed'],data['overall']['passed']+data['overall']['failed']+data['overall']['pending'])

    def test_cleaner_removed_from_attestation(self):
        modules=self.request('/api/modules')[1];self.assertNotIn('cleaner-basics',[m['id'] for m in modules])
        self.assertEqual(self.request('/api/start',dict(attraction='cleaner-basics'),self.login())[0],400)

    def test_delete_result_security_and_consistency(self):
        employee=self.login();admin=self.login('admin')
        active=self.request('/api/start',dict(attraction='initial-operator'),employee)[1]
        aid=active['id'];payload=dict(attempt=aid,confirmation=aid)
        self.assertEqual(self.request('/api/admin/delete-attempt',payload,employee)[0],403)
        self.assertEqual(self.request('/api/admin/delete-attempt',payload,admin,csrf=False)[0],403)
        self.assertEqual(self.request('/api/admin/delete-attempt',payload,admin)[0],400)
        for i in range(15):
            q=active['question'];active=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=q['options'][0]['id']),employee)[1]
        other=self.request('/api/start',dict(attraction='mill'),employee)[1]
        with app.db() as c:c.execute('INSERT INTO audit VALUES(?,?,?,?,?)',(1,aid,1,0,'Тестовая запись'))
        before=self.request('/api/admin/analytics',session=admin)[1]['overall']['completed']
        self.assertEqual(self.request('/api/admin/delete-attempt',dict(attempt=aid,confirmation='wrong'),admin)[0],400)
        self.assertEqual(self.request('/api/admin/delete-attempt',payload,admin)[0],200)
        self.assertEqual(self.request('/api/admin/attempt/'+aid,session=admin)[0],404)
        self.assertEqual(self.request('/api/admin/delete-attempt',payload,admin)[0],400)
        after=self.request('/api/admin/analytics',session=admin)[1]['overall']['completed'];self.assertEqual(after,before-1)
        with app.db() as c:
            self.assertEqual(c.execute('SELECT count(*) FROM audit WHERE attempt=?',(aid,)).fetchone()[0],0)
            self.assertIsNotNone(c.execute('SELECT id FROM attempts WHERE id=?',(other['id'],)).fetchone())

    def test_laguna_twenty_questions_and_access(self):
        operator=self.login();admin=self.login('admin')
        qs={q['id']:q for q in app.LAGUNA['questions']}
        self.assertEqual(len(qs),20)
        for _ in range(30):
            ids=app.ticket('laguna','operator');self.assertEqual(len(ids),20);self.assertEqual(len(set(ids)),20)
            self.assertEqual(sum(bool(qs[i]['options']) for i in ids),18)
        status,a,_=self.request('/api/start',dict(attraction='laguna'),operator)
        self.assertEqual(status,200);self.assertEqual(a['total'],20);self.assertTrue(599<=a['remaining']<=600)
        aid=a['id']
        for _ in range(20):
            q=a['question'];self.assertNotIn('answer',q)
            status,a,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=qs[q['id']]['answer'] if q['options'] else 'Ответ по ситуации'),operator)
            self.assertEqual(status,200)
        self.assertEqual((a['correct'],a['pending']),(18,2))
        saved=self.request('/api/admin/attempt/'+aid,session=admin)[1]
        for q in saved['questions']:
            if not q['options']:self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Все критерии выполнены'),admin)[0],200)
        final=self.request('/api/current',session=operator)[1];self.assertEqual((final['correct'],final['pending'],final['percent']),(20,0,100))
        for role in ('mechanic','electrician','cashier','cleaner'):
            with self.assertRaises(ValueError):app.bank_for('laguna',role)

    def test_ticket_and_authoritative_bank(self):
        self.assertEqual(len(app.QUESTIONS),30)
        self.assertIn('закрыть посадочные модули',app.QUESTIONS[19]['options'][0]['text'])
        self.assertIn('на высоте',app.QUESTIONS[20]['question'])
        for _ in range(100):
            ids=app.ticket();self.assertEqual(len(set(ids)),15)
            self.assertEqual(sum(bool(app.QUESTIONS[i]['options']) for i in ids),13)
            self.assertIn(29,ids)

    def test_coaster_separation_and_user_edits(self):
        questions={q['id']:q for q in app.COASTER['questions']}
        self.assertEqual(len(questions),28)
        self.assertNotIn(2,questions);self.assertNotIn(19,questions)
        self.assertIn('вызвать главного механика',questions[28]['criteria'])
        self.assertIn('300 кг',questions[3]['options'][0]['text'])
        for _ in range(100):
            ids=app.ticket('russian-coaster');self.assertEqual(len(set(ids)),15)
            self.assertEqual(sum(bool(questions[i]['options']) for i in ids),13)
            self.assertIn(3,ids)
        employee=self.login()
        status,modules,_=self.request('/api/modules');self.assertEqual(status,200)
        self.assertEqual(len(modules),7);self.assertNotIn('answer',str(modules))
        self.assertEqual(self.request('/api/start',dict(employee='Тест',attraction='wrong'),employee)[0],400)
        status,current,_=self.request('/api/start',dict(employee='Горки тест',attraction='russian-coaster'),employee)
        self.assertEqual(status,200);self.assertEqual(current['attraction_name'],'Русские горки')
        aid=current['id']
        # Нельзя заменить банк посреди незавершённой попытки.
        resumed=self.request('/api/start',dict(employee='Горки тест',attraction='seventh-heaven'),employee)[1]
        self.assertEqual(resumed['id'],aid);self.assertEqual(resumed['attraction'],'russian-coaster')
        for _ in range(15):
            q=current['question'];answer=questions[q['id']]['answer'] if q['options'] else 'Практический ответ'
            status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),employee)
            self.assertEqual(status,200)
        self.assertEqual((current['correct'],current['pending']),(13,2))
        self.assertEqual(current['version'],app.COASTER['version'])
        with app.db() as c:
            a=c.execute('SELECT * FROM attempts WHERE id=?',(aid,)).fetchone()
        self.assertEqual(json.loads(a['questions'])[0]['question'],questions[1]['question'])

    def test_legacy_migration_preserves_snapshot(self):
        import sqlite3
        previous=app.DB_PATH
        try:
            app.DB_PATH=self.tmp.name+'/legacy.db'
            with sqlite3.connect(app.DB_PATH) as c:
                c.execute('CREATE TABLE attempts(id TEXT PRIMARY KEY,session TEXT,employee TEXT,started INTEGER,finished INTEGER,version TEXT,questions TEXT,answers TEXT,reviews TEXT)')
                c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?,?)',('old','old-session','Старая попытка',1,2,'original-version','[{"id":1,"question":"original"}]','{"1":"Б"}','{}'))
            app.initialize();app.initialize()
            with app.db() as c:a=c.execute('SELECT * FROM attempts WHERE id=?',('old',)).fetchone()
            self.assertEqual(a['attraction'],'seventh-heaven')
            self.assertEqual(a['version'],'original-version')
            self.assertEqual(json.loads(a['questions'])[0]['question'],'original')
            self.assertEqual(json.loads(a['answers']),{'1':'Б'})
        finally:app.DB_PATH=previous

    def test_mill_flow_and_approved_key(self):
        questions={q['id']:q for q in app.MILL['questions']}
        self.assertEqual(len(questions),28)
        self.assertNotIn(6,questions);self.assertNotIn(23,questions)
        self.assertEqual(questions[17]['answer'],'Г')
        self.assertIn('Вызов главного механика',questions[30]['criteria'])
        for _ in range(100):
            ids=app.ticket('mill');self.assertEqual(len(set(ids)),15)
            self.assertEqual(sum(bool(questions[i]['options']) for i in ids),13)
        employee=self.login()
        status,current,_=self.request('/api/start',dict(employee='Мельница тест',attraction='mill'),employee)
        self.assertEqual(status,200);self.assertEqual(current['attraction_name'],'Мельница')
        aid=current['id']
        for _ in range(15):
            q=current['question'];answer=questions[q['id']]['answer'] if q['options'] else 'Ответ для проверки'
            status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),employee)
            self.assertEqual(status,200)
        self.assertEqual((current['correct'],current['pending']),(13,2))
        self.assertEqual(current['version'],app.MILL['version'])



    def test_registered_positions_and_admin_access(self):
        self.assertEqual(self.request('/api/login',dict(role='employee',employee='Иванов Иван',position='operator'))[0],400)
        for position in ('operator','mechanic','electrician'):
            status,data,cookie=self.employee_login(position=position);self.assertEqual(status,200)
            session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
            self.assertEqual(self.request('/api/admin/attempts',session=session)[0],403)
            status,current,_=self.request('/api/start',{},session);self.assertEqual(status,200);self.assertEqual(current['position'],position)

    def test_technical_banks_authorization_scoring_and_review(self):
        admin=self.login('admin')
        for position,prefix in [('mechanic','M'),('electrician','E')]:
            bank=app.TECHNICAL_BANKS[position];questions={q['id']:q for q in bank['questions']}
            self.assertEqual(len(questions),26)
            self.assertEqual(sum(bool(q['options']) for q in questions.values()),17)
            for _ in range(30):
                ids=app.ticket('seventh-heaven',position)
                self.assertEqual(len(set(ids)),15)
                self.assertEqual(sum(bool(questions[i]['options']) for i in ids),13)
                self.assertTrue(all(i.startswith(prefix) for i in ids))
            status,data,cookie=self.employee_login('Технический тест',position)
            session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
            status,current,_=self.request('/api/start',dict(attraction='seventh-heaven'),session)
            self.assertEqual(status,200);self.assertEqual(current['version'],bank['version'])
            self.assertTrue(599<=current['remaining']<=600)
            aid=current['id'];self.assertNotIn('answer',current['question'])
            for _ in range(15):
                q=current['question'];self.assertTrue(q['id'].startswith(prefix))
                answer=questions[q['id']]['answer'] if q['options'] else 'Ответ специалиста'
                status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),session)
                self.assertEqual(status,200)
            self.assertEqual((current['correct'],current['pending']),(13,2))
            for detail in current['details']:self.assertTrue(detail['expected'])
            saved=self.request('/api/admin/attempt/'+aid,session=admin)[1]
            for q in saved['questions']:
                if not q['options']:
                    self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено'),admin)[0],200)
            app.initialize()
            result=self.request('/api/current',session=session)[1]
            self.assertEqual((result['correct'],result['evaluated'],result['pending']),(15,15,0))
            self.assertEqual(result['position'],position)
        status,modules,_=self.request('/api/modules')
        seventh=next(m for m in modules if m['id']=='seventh-heaven')
        self.assertEqual(seventh['questions_by_position'],dict(operator=30,mechanic=26,electrician=26))
        self.assertEqual(next(m for m in modules if m['id']=='mill')['questions_by_position'],dict(operator=len(app.MILL["questions"]),mechanic=30,electrician=30))

    def test_timer_survives_reload_and_expiry(self):
        employee=self.login();admin=self.login('admin')
        status,current,_=self.request('/api/start',{},employee);self.assertEqual(status,200)
        aid=current['id'];deadline=current['deadline'];self.assertTrue(599<=current['remaining']<=600)
        resumed=self.request('/api/start',dict(deadline=deadline+600),employee)[1]
        self.assertEqual(resumed['deadline'],deadline);self.assertEqual(resumed['id'],aid)
        self.assertEqual(self.request('/api/current',session=employee)[1]['deadline'],deadline)
        q=current['question'];answer=app.QUESTIONS[q['id']]['answer']
        current=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),employee)[1]
        import time
        expired=int(time.time())-1
        with app.db() as c:c.execute('UPDATE attempts SET started=?,deadline=? WHERE id=?',(expired-600,expired,aid))
        q=current['question']
        status,late,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=app.QUESTIONS[q['id']]['answer']),employee)
        self.assertEqual(status,200);self.assertTrue(late['finished']);self.assertTrue(late['timed_out'])
        self.assertEqual((late['answered'],late['correct'],late['pending'],late['evaluated'],late['duration']),(1,1,0,15,600))
        with app.db() as c:
            a=c.execute('SELECT * FROM attempts WHERE id=?',(aid,)).fetchone()
            self.assertEqual(a['finished'],expired);self.assertEqual(len(json.loads(a['answers'])),1)
            opened=next(q for q in json.loads(a['questions']) if not q['options'])
        self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=opened['id'],score=1,note='Нельзя начислить балл без ответа'),admin)[0],400)
        # Отправленный свободный ответ ждёт проверки; пропущенные получают 0.
        snapshot=[dict(id=1,options=[],answer=None),dict(id=2,options=[],answer=None)]
        z=app.summary(dict(questions=json.dumps(snapshot),answers=json.dumps({'1':'Отправлен'}),reviews='{}'))
        self.assertEqual((z['pending'],z['evaluated'],z['correct']),(1,1,0))
        # Чтение руководителем также завершает попытку, даже если вкладка сотрудника закрыта.
        another=self.request('/api/start',dict(attraction='mill'),employee)[1]
        self.assertNotEqual(another['id'],aid);self.assertTrue(599 <= another['remaining'] <= 600)
        with app.db() as c:c.execute('UPDATE attempts SET deadline=? WHERE id=?',(expired,another['id']))
        rows=self.request('/api/admin/attempts',session=admin)[1]
        self.assertTrue(next(a for a in rows if a['id']==another['id'])['timed_out'])

if __name__=='__main__': unittest.main()
