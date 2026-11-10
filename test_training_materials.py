import base64,http.client,json,os,tempfile,threading,unittest
from http.server import ThreadingHTTPServer
import app
class TrainingMaterials(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();app.DB_PATH=cls.tmp.name+'/db.sqlite3';os.environ.update(ADMIN_PASSWORD='training-test-password',COOKIE_SECURE='0');app.initialize();cls.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);cls.port=cls.server.server_port;threading.Thread(target=cls.server.serve_forever,daemon=True).start()
 @classmethod
 def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.tmp.cleanup()
 def request(self,path,payload=None,auth=None,csrf=True):
  c=http.client.HTTPConnection('127.0.0.1',self.port);headers={'Content-Type':'application/json'}
  if auth:
   headers['Cookie']=auth[0]
   if csrf:headers['X-CSRF-Token']=auth[1]
  c.request('GET' if payload is None else 'POST',path,json.dumps(payload) if payload is not None else None,headers);r=c.getresponse();raw=r.read();result=(r.status,dict(r.getheaders()),raw);c.close();return result
 def login(self,admin=True):
  app.LIMITS.clear();status,h,b=self.request('/api/login',{'role':'admin','password':'training-test-password'} if admin else {'role':'employee','employee':'Тестовый Сотрудник','position':'operator'});self.assertEqual(status,200);return h['Set-Cookie'].split(';')[0],json.loads(b)['csrf']
 def payload(self,**kwargs):return dict(topic='safe-operation',attraction='drop-tower',filename='Требования.pdf',title='Безопасная эксплуатация',data=base64.b64encode(b'%PDF-test-content').decode(),**kwargs)
 def test_access_and_csrf(self):
  p=self.payload();url='/api/admin/training-materials/upload';self.assertEqual(self.request(url,p)[0],403);self.assertEqual(self.request(url,p,self.login(False))[0],403);self.assertEqual(self.request(url,p,self.login(),csrf=False)[0],403)
 def test_upload_download_isolation_and_persistence(self):
  auth=self.login();ids=[]
  for topic,attraction in [('safe-operation','drop-tower'),('emergencies','drop-tower'),('accessibility','attraction-025')]:
   p=self.payload();p.update(topic=topic,attraction=attraction);status,_,b=self.request('/api/admin/training-materials/upload',p,auth);self.assertEqual(status,200);ids.append(json.loads(b)['id'])
  app.initialize();status,_,b=self.request('/api/training-materials');self.assertEqual(status,200);rows=[x for x in json.loads(b) if x['id'] in ids];self.assertEqual(len(rows),3);self.assertEqual({(x['topic'],x['attraction']) for x in rows},{('safe-operation','drop-tower'),('emergencies','drop-tower'),('accessibility','attraction-025')});self.assertTrue(all('data' not in x for x in rows))
  status,h,b=self.request('/api/training-materials/'+ids[0]);self.assertEqual(status,200);self.assertEqual(b,b'%PDF-test-content');self.assertIn("filename*=UTF-8''",h['Content-Disposition']);self.assertEqual(h['X-Content-Type-Options'],'nosniff')
 def test_validation(self):
  auth=self.login()
  for changes in [{'topic':'wrong'},{'attraction':'../foo'},{'filename':'../x.pdf'},{'filename':'x.html'},{'filename':'x\r\n.pdf'},{'data':'!!!'},{'data':''},{'title':'x'*201}]:
   p=self.payload();p.update(changes);self.assertEqual(self.request('/api/admin/training-materials/upload',p,auth)[0],400,changes)
  old=app.TRAINING_MAX_BYTES;app.TRAINING_MAX_BYTES=4
  try:self.assertEqual(self.request('/api/admin/training-materials/upload',self.payload(),auth)[0],400)
  finally:app.TRAINING_MAX_BYTES=old
 def test_delete_requires_admin_and_confirmation(self):
  auth=self.login();_,_,b=self.request('/api/admin/training-materials/upload',self.payload(),auth);key=json.loads(b)['id'];p={'id':key,'confirmation':key};url='/api/admin/training-materials/delete';self.assertEqual(self.request(url,p,self.login(False))[0],403);self.assertEqual(self.request(url,{'id':key},auth)[0],400);self.assertEqual(self.request(url,p,auth)[0],200);self.assertEqual(self.request('/api/training-materials/'+key)[0],404)
if __name__=='__main__':unittest.main()
