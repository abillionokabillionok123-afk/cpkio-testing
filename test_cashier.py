from test_app import TestingSite
import app

class CashierTests(TestingSite):
 def test_cashier_access_and_scoring(self):
  status,modules,_=self.request('/api/modules');self.assertEqual(status,200)
  counts={p:sum(p in m['positions'] for m in modules) for p in app.POSITIONS}
  self.assertEqual(counts,dict(operator=6,mechanic=4,electrician=4,cashier=1,cleaner=0))
  for role in (p for p in app.POSITIONS if p!='cleaner'):
   status,data,cookie=self.employee_login('Проверка раздела кассиров',role)
   session=dict(cookie=cookie.split(';')[0],csrf=data['csrf'])
   if role!='cashier':
    status,result,_=self.request('/api/start',dict(attraction='cashier-basics'),session)
    if role in ('mechanic','electrician'):self.assertEqual(status,200);self.assertNotEqual(result['attraction'],'cashier-basics')
    else:self.assertEqual(status,400)
    continue
   self.assertEqual(self.request('/api/start',dict(attraction='mill',position='operator'),session)[0],400)
   status,current,_=self.request('/api/start',dict(attraction='cashier-basics'),session);self.assertEqual(status,200)
   self.assertEqual(current['position'],'cashier');self.assertTrue(599<=current['remaining']<=600)
   qs={q['id']:q for q in app.CASHIER_FULL['questions']};self.assertEqual(len(app.CASHIER['questions']),47)
   aid=current['id']
   for _ in range(30):
    q=current['question'];self.assertNotIn('answer',q);self.assertTrue(q['id'].startswith(('CA-','PRICE-')))
    status,current,_=self.request('/api/answer',dict(attempt=aid,question=q['id'],answer=qs[q['id']]['answer'] if q['options'] else 'Ответ кассира'),session);self.assertEqual(status,200)
   self.assertEqual((current['correct'],current['pending']),(28,2))
   admin=self.login('admin');saved=self.request('/api/admin/attempt/'+aid,session=admin)[1]
   for q in saved['questions']:
    if not q['options']:self.assertEqual(self.request('/api/admin/review',dict(attempt=aid,question=q['id'],score=1,note='Проверено'),admin)[0],200)
   result=self.request('/api/current',session=session)[1];self.assertEqual((result['correct'],result['pending']),(30,0))

 def test_price_composition_and_authoritative_values(self):
  for _ in range(100):
   ids=app.ticket('cashier-basics','cashier')
   self.assertEqual(len(ids),30);self.assertEqual(len(set(ids)),30)
   self.assertEqual(sum(i.startswith('PRICE-') for i in ids),15)
   self.assertEqual(sum(i.startswith('CA-') for i in ids),15)
  items={i['id']:i for i in app.CASHIER_PRICES['items']}
  self.assertEqual(len(items),53)
  for q in app.PRICE_QUESTIONS:
   self.assertEqual(len(q['options']),3)
   correct=next(o['text'] for o in q['options'] if o['id']==q['answer'])
   self.assertEqual(correct,str(items[q['id']]['price'])+' руб.')
   self.assertEqual(len({o['text'] for o in q['options']}),3)
  self.assertEqual(next(i['price'] for i in items.values() if i['name']=='Русские горки'),900)
  self.assertFalse(any('Лагуна' in i['name'] for i in items.values()))
