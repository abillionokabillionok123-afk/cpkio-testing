import http.client
from test_app import TestingSite
import app

class CoasterTests(TestingSite):
 def test_coaster_roles_and_images(self):
  deleted={'RG-M15','RG-M16','RG-M19','RG-M24'}
  for role,count in [('mechanic',26),('electrician',30)]:
   bank=app.bank_for('russian-coaster',role);qs={q['id']:q for q in bank['questions']}
   self.assertEqual(len(qs),count);self.assertFalse(deleted.intersection(qs))
   status,data,cookie=self.request('/api/login',dict(role='employee',employee='Проверка банка',position=role))
   session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
   status,current,_=self.request('/api/start',dict(attraction='russian-coaster'),session)
   self.assertEqual(status,200);self.assertTrue(599 <= current['remaining'] <= 600)
   for _ in range(15):
    q=current['question'];self.assertNotIn('answer',q);self.assertNotIn('criteria',q)
    if q.get('image'):
     c=http.client.HTTPConnection('127.0.0.1',self.port);c.request('GET',q['image']);r=c.getresponse();self.assertEqual(r.status,200);self.assertEqual(r.getheader('Content-Type'),'image/jpeg');self.assertTrue(r.read().startswith(b'\xff\xd8'));c.close()
    status,current,_=self.request('/api/answer',dict(attempt=current['id'],question=q['id'],answer=qs[q['id']]['answer'] if q['options'] else 'Ответ специалиста'),session)
    self.assertEqual(status,200)
   self.assertEqual((current['correct'],current['pending']),(13,2))
   self.assertEqual(len(current['details']),15)
  c=http.client.HTTPConnection('127.0.0.1',self.port);c.request('GET','/question-images/../../app.py');r=c.getresponse();self.assertEqual(r.status,404);r.read();c.close()
