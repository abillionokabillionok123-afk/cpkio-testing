from test_app import TestingSite
import app

class CashierTests(TestingSite):
 def test_cashier_access_and_scoring(self):
  status,modules,_=self.request('/api/modules');self.assertEqual(status,200)
  counts={p:sum(p in m['positions'] for m in modules) for p in app.POSITIONS}
  self.assertEqual(counts,dict(operator=5,mechanic=4,electrician=4,cashier=1,cleaner=1))
  for role in app.POSITIONS:
   status,data,cookie=self.request('/api/login',dict(role='employee',employee='Проверка раздела кассиров',position=role))
   session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
   if role!='cashier':
    self.assertEqual(self.request('/api/start',dict(attraction='cashier-basics'),session)[0],400);continue
   self.assertEqual(self.request('/api/start',dict(attraction='mill',position='operator'),session)[0],400)
   status,current,_=self.request('/api/start',dict(attraction='cashier-basics'),session);self.assertEqual(status,200)
   self.assertEqual(current['position'],'cashier');self.assertTrue(599<=current['remaining']<=600)
   qs={q['id']:q for q in app.CASHIER['questions']};self.assertEqual(len(qs),47)
   aid=current['id']
   for _ in range(15):
    q=current['question'];self.assertNotIn('answer',q);self.assertTrue(q['id'].startswith('CA-'))
    status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=qs[q['id']]['answer'] if q['options'] else 'Ответ кассира'),session);self.assertEqual(status,200)
   self.assertEqual((current['correct'],current['pending']),(13,2))
   admin=self.login('admin');saved=self.request('/api/admin/attempt/'+aid,session=admin)[1]
   for q in saved['questions']:
    if not q['options']:self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено'),admin)[0],200)
   result=self.request('/api/current',session=session)[1];self.assertEqual((result['correct'],result['pending']),(15,0))
