import http.client, json, os, tempfile, threading, unittest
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

    def request(self,path,data=None,session=None,csrf=True,extra=None,survey=True):
        if path=='/api/start' and isinstance(data,dict) and survey and 'questionnaire' not in data:
            data=dict(data,questionnaire={k:('1990-01-01' if k=='birth_date' else 'Тест анкеты') for k,_,_ in app.QUESTIONNAIRE_FIELDS})
            data['questionnaire'].update(personal_data_consent=True,consent_version=app.CONSENT_VERSION)
        c=http.client.HTTPConnection('127.0.0.1',self.port);headers={'Content-Type':'application/json'}
        if session:
            headers['Cookie']=session['cookie']
            if csrf:headers['X-CSRF-Token']=session['csrf']
        headers.update(extra or {})
        c.request('GET' if data is None else 'POST',path,None if data is None else json.dumps(data),headers)
        r=c.getresponse();cookie=r.getheader('Set-Cookie');raw=r.read();status=r.status;c.close()
        return status,json.loads(raw),cookie

    def login(self,role='employee'):
        password='test-admin-password' if role=='admin' else 'test-employee-code'
        status,data,cookie=self.request('/api/login',dict(role=role,password=password) if role=='admin' else dict(role=role,employee='Иванов Иван Иванович',position='operator'));self.assertEqual(status,200)
        self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie)
        return dict(cookie=cookie.split(';')[0],csrf=data['csrf'])

    def test_questionnaire_required_and_private(self):
        employee=self.login();admin=self.login('admin')
        with app.db() as c:
            c.execute("UPDATE attempts SET questionnaire='{}'")
            c.execute('DELETE FROM questionnaires')
        for payload in ({}, {'questionnaire':{}}, {'questionnaire':{'birth_date':'1990-01-01'}}):
            self.assertEqual(self.request('/api/start',payload,employee,survey=False)[0],400)
        self.assertIsNone(self.request('/api/current',session=employee)[1])
        status,a,_=self.request('/api/start',{},employee)
        self.assertEqual(status,200)
        aid=a['id']
        self.assertNotIn('questionnaire',a)
        self.assertEqual(self.request('/api/admin/attempt/'+aid,session=employee)[0],403)
        detail=self.request('/api/admin/attempt/'+aid,session=admin)[1]
        self.assertEqual(len(detail['questionnaire']),len(app.QUESTIONNAIRE_FIELDS)+1)
        self.assertEqual(detail['questionnaire']['employee'],'Иванов Иван Иванович')
        self.assertEqual(detail['questionnaire']['position'],'Тест анкеты')
        self.assertNotIn('questionnaire',json.dumps(self.request('/api/current',session=employee)[1]))
        self.assertNotIn('questionnaire',json.dumps(self.request('/api/admin/attempts',session=admin)[1]))
        self.assertEqual(self.request('/api/start',{},employee,survey=False)[1]['id'],aid)

    def test_questionnaire_reuse_and_calendar_expiry(self):
        from datetime import date
        employee=self.login()
        self.request('/api/start',{},employee)
        with app.db() as c:
            c.execute('UPDATE attempts SET finished=started WHERE session=?',(employee['cookie'].split('=',1)[1],))
        other=self.login()
        self.assertFalse(self.request('/api/questionnaire-status',session=other)[1]['required'])
        status,a,_=self.request('/api/start',{'attraction':'laguna'},other,survey=False)
        self.assertEqual(status,200)
        with app.db() as c:
            q=app.recent_questionnaire(c,'  ИВАНОВ   Иван Иванович ')
            self.assertIsNotNone(q)
            original=q['filled_date']
            q['filled_date']='2024-02-29'
            c.execute('UPDATE attempts SET questionnaire=?',(json.dumps(q),))
            self.assertIsNotNone(app.recent_questionnaire(c,'Иванов Иван Иванович',date(2025,2,28)))
            self.assertIsNone(app.recent_questionnaire(c,'Иванов Иван Иванович',date(2025,3,1)))
            self.assertIsNone(app.recent_questionnaire(c,'Другой Сотрудник',date(2025,2,28)))
            q['filled_date']=original
            c.execute('UPDATE attempts SET questionnaire=?',(json.dumps(q),))

    def test_revised_fields_and_legacy_requires_consent(self):
        keys={k for k,_,_ in app.QUESTIONNAIRE_FIELDS}
        self.assertTrue({'registration','passport','phone','pc','strengths','shortcomings','vacancy','weaknesses'}.isdisjoint(keys))
        self.assertNotIn('habits',keys)
        self.assertFalse(any(k.startswith('parent_') for k in keys))
        employee=self.login()
        a=self.request('/api/start',{},employee)[1]
        with app.db() as c:
            legacy={k:'Тест' for k in app.LEGACY_QUESTIONNAIRE_KEYS}
            legacy['filled_date']=app.recent_questionnaire(c,'Иванов Иван Иванович')['filled_date']
            c.execute('DELETE FROM questionnaires')
            c.execute('UPDATE attempts SET questionnaire=?',(json.dumps(legacy),))
            self.assertIsNone(app.recent_questionnaire(c,'Иванов Иван Иванович'))

    def test_questionnaire_saved_before_test(self):
        employee=self.login()
        data={k:('1990-01-01' if k=='birth_date' else 'Тест') for k,_,_ in app.QUESTIONNAIRE_FIELDS}
        data.update(personal_data_consent=True,consent_version=app.CONSENT_VERSION)
        self.assertEqual(self.request('/api/questionnaire',{'questionnaire':{}},employee)[0],400)
        self.assertEqual(self.request('/api/questionnaire',{'questionnaire':data},employee,csrf=False)[0],403)
        self.assertEqual(self.request('/api/questionnaire',{'questionnaire':data},employee)[0],200)
        with app.db() as c:
            c.execute("UPDATE attempts SET questionnaire='{}'")
            self.assertIsNotNone(app.recent_questionnaire(c,'Иванов Иван Иванович'))
        other=self.login()
        self.assertFalse(self.request('/api/questionnaire-status',session=other)[1]['required'])
        self.assertEqual(self.request('/api/start',{},other,survey=False)[0],200)
        with app.db() as c:c.execute('DELETE FROM questionnaires')


    def test_consent_required_versioned_and_optional_description(self):
        import time
        employee=self.login()
        data={k:('1990-01-01' if k=='birth_date' else 'Тест') for k,_,_ in app.QUESTIONNAIRE_FIELDS if k!='additional_info'}
        for flag in (None,False,'true',1):
            value=dict(data,personal_data_consent=flag,consent_version=app.CONSENT_VERSION)
            self.assertEqual(self.request('/api/questionnaire',{'questionnaire':value},employee)[0],400)
        value=dict(data,personal_data_consent=True,consent_version='stale')
        self.assertEqual(self.request('/api/questionnaire',{'questionnaire':value},employee)[0],400)
        value['consent_version']=app.CONSENT_VERSION
        before=int(time.time())
        self.assertEqual(self.request('/api/questionnaire',{'questionnaire':value},employee)[0],200)
        with app.db() as c:
            saved=json.loads(c.execute('SELECT questionnaire FROM questionnaires WHERE employee=?',('иванов иван иванович',)).fetchone()['questionnaire'])
            self.assertIsNotNone(app.recent_questionnaire(c,'Иванов Иван Иванович'))
            self.assertEqual(saved['additional_info'],'')
            self.assertEqual(saved['personal_data_consent']['version'],app.CONSENT_VERSION)
            self.assertTrue(before<=saved['personal_data_consent']['accepted_at']<=int(time.time()))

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
        self.assertEqual(self.request('/api/consent-document',{'questionnaire':{'birth_date':'wrong'}},employee)[0],400)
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
        self.assertIn('02.01.1990',text)
        self.assertNotIn('Подмена ФИО',text)
        self.assertIn('ИИ-агентов',text)

    def test_full_flow_security_and_review(self):
        employee=self.login();other=self.login();admin=self.login('admin')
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

    def test_cleaner_full_test_and_access(self):
        status,data,cookie=self.request('/api/login',dict(role='employee',employee='Уборщик тест',position='cleaner'))
        self.assertEqual(status,200);session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
        self.assertEqual(self.request('/api/start',dict(attraction='mill'),session)[0],400)
        status,a,_=self.request('/api/start',dict(attraction='cleaner-basics'),session)
        self.assertEqual(status,200);self.assertEqual(a['total'],15);self.assertTrue(1799<=a['remaining']<=1800)
        questions={q['id']:q for q in app.CLEANER['questions']}
        self.assertEqual(len(questions),23)
        self.assertGreater(len({q['answer'] for q in questions.values()}),1)
        for i in range(15):
            q=a['question'];self.assertNotIn('answer',q)
            status,a,_=self.request('/api/answer',dict(attempt=a['id'],question=q['id'],answer=questions[q['id']]['answer']),session)
            self.assertEqual(status,200)
        self.assertEqual((a['correct'],a['pending'],a['total']),(15,0,15))
        admin=self.login('admin');data=self.request('/api/admin/analytics',session=admin)[1]
        service=next(s for s in data['services'] if s['id']=='cleaner');self.assertGreaterEqual(service['passed'],1)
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
        self.assertEqual(len(modules),8);self.assertNotIn('answer',str(modules))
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



    def test_passwordless_positions_and_admin_password(self):
        self.assertEqual(self.request('/api/login',dict(role='admin'))[0],403)
        self.assertEqual(self.request('/api/login',dict(role='employee',employee=' ',position='operator'))[0],400)
        self.assertEqual(self.request('/api/login',dict(role='employee',employee='Иванов Иван',position='admin'))[0],400)
        for position in ('operator','mechanic','electrician'):
            status,data,cookie=self.request('/api/login',dict(role='employee',employee='Иванов Иван Иванович',position=position))
            self.assertEqual(status,200);self.assertEqual(data['position'],position)
            session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
            self.assertEqual(self.request('/api/admin/attempts',session=session)[0],403)
            status,current,_=self.request('/api/start',dict(employee='Подмена',position='operator'),session)
            self.assertEqual(status,200)
            self.assertEqual(current['position'],position)
            if position=='operator':
                self.assertEqual(current['employee'],'Иванов Иван Иванович')
                self.assertEqual(current['position'],'operator')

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
            status,data,cookie=self.request('/api/login',dict(role='employee',employee='Технический тест',position=position))
            session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
            self.assertEqual(self.request('/api/start',dict(attraction='unknown-attraction',position='operator'),session)[0],400)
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
