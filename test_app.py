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

    def request(self,path,data=None,session=None,csrf=True,extra=None):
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
        status,data,cookie=self.request('/api/login',dict(role=role,password=password));self.assertEqual(status,200)
        self.assertIn('HttpOnly',cookie);self.assertIn('SameSite=Strict',cookie)
        return dict(cookie=cookie.split(';')[0],csrf=data['csrf'])

    def test_full_flow_security_and_review(self):
        employee=self.login();other=self.login();admin=self.login('admin')
        self.assertEqual(self.request('/api/admin/attempts',session=employee)[0],403)
        self.assertEqual(self.request('/api/start',dict(employee='Тест 001'),employee,csrf=False)[0],403)
        self.assertEqual(self.request('/api/start',dict(employee='Тест'),employee,extra={'Origin':'https://evil.example'})[0],403)
        status,current,_=self.request('/api/start',dict(employee='Тест 001'),employee);self.assertEqual(status,200)
        aid=current['id'];self.assertNotIn('answer',current['question']);self.assertNotIn('source',current['question'])
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=current['question']['id'],answer='А'),other)[0],403)
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=999,answer='А'),employee)[0],400)
        for i in range(10):
            q=current['question'];self.assertEqual(current['answered'],i)
            answer=app.QUESTIONS[q['id']]['answer'] if q['options'] else 'Ответ для ручной проверки'
            status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),employee)
            self.assertEqual(status,200)
        self.assertTrue(current['finished']);self.assertEqual(current['correct'],6);self.assertEqual(current['pending'],4)
        self.assertEqual(current['evaluated'],6)
        self.assertEqual(self.request('/api/answer',dict(attempt=aid,question=1,answer='А'),employee)[0],400)
        a=self.request('/api/admin/attempt/'+aid,session=admin)[1]
        for q in a['questions']:
            if not q['options']:
                self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено специалистом'),employee)[0],403)
                self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено специалистом'),admin)[0],200)
        app.initialize() # Инициализация после рестарта не уничтожает результаты.
        a=self.request('/api/current',session=employee)[1]
        self.assertEqual((a['correct'],a['evaluated'],a['pending']),(10,10,0))
        self.assertEqual(self.request('/api/logout',{},employee)[0],200)
        self.assertEqual(self.request('/api/current',session=employee)[0],403)

    def test_ticket_and_authoritative_bank(self):
        self.assertEqual(len(app.QUESTIONS),30)
        self.assertIn('закрыть посадочные модули',app.QUESTIONS[19]['options'][0]['text'])
        self.assertIn('на высоте',app.QUESTIONS[20]['question'])
        for _ in range(100):
            ids=app.ticket();self.assertEqual(len(set(ids)),10)
            self.assertEqual(sum(bool(app.QUESTIONS[i]['options']) for i in ids),6)
            self.assertIn(29,ids)

if __name__=='__main__': unittest.main()
