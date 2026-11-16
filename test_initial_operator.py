import http.client
from test_app import TestingSite
import app

class InitialOperatorTests(TestingSite):
 def test_initial_operator_bank_and_full_flow(self):
  bank=app.INITIAL_OPERATOR;qs={q['id']:q for q in bank['questions']}
  self.assertEqual(len(qs),92);self.assertFalse({'IO-047','IO-099','IO-100'}&qs.keys())
  self.assertTrue(all(q['options'] and q['answer'] in {o['id'] for o in q['options']} for q in qs.values()))
  self.assertEqual(sum(bool(q.get('image')) for q in qs.values()),37)
  for q in qs.values():
   if q.get('image'):
    c=http.client.HTTPConnection('127.0.0.1',self.port);c.request('GET',q['image']);r=c.getresponse();self.assertEqual(r.status,200);self.assertEqual(r.getheader('Content-Type'),'image/jpeg');self.assertTrue(r.read().startswith(b'\xff\xd8'));c.close()
  for role in ['mechanic','electrician','cashier']:
   _,data,cookie=self.employee_login('Проверка доступа',role);session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
   status,result,_=self.request('/api/start',dict(attraction='initial-operator',position='operator'),session)
   if role in ('mechanic','electrician'):self.assertEqual(status,200);self.assertNotEqual(result['attraction'],'initial-operator')
   else:self.assertEqual(status,400)
  session=self.login();status,current,_=self.request('/api/start',dict(attraction='initial-operator'),session)
  self.assertEqual(status,200);self.assertEqual(current['version'],bank['version']);self.assertTrue(599<=current['remaining']<=600)
  aid=current['id'];saved=self.request('/api/current',session=session)[1];self.assertEqual(saved['id'],aid);self.assertEqual(saved['deadline'],current['deadline'])
  for i in range(15):
   q=current['question'];self.assertNotIn('answer',q);self.assertNotIn('criteria',q);self.assertNotIn('source',q)
   answer=qs[q['id']]['answer'] if i<14 else next(o['id'] for o in q['options'] if o['id']!=qs[q['id']]['answer'])
   status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=answer),session);self.assertEqual(status,200)
  self.assertTrue(current['finished']);self.assertEqual((current['correct'],current['evaluated'],current['pending'],current['percent']),(14,15,0,93))
  for _ in range(50):self.assertEqual(len(set(app.ticket('initial-operator'))),15)
