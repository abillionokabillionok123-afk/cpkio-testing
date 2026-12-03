import json,sqlite3,unittest
from contextlib import contextmanager
from appeals import AppealsMixin,initialize_appeals,error_review

class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.c.row_factory=sqlite3.Row
  self.c.execute('CREATE TABLE attempts(id TEXT PRIMARY KEY,user_id INTEGER,employee TEXT,attraction TEXT,questions TEXT,answers TEXT,reviews TEXT,finished INTEGER)')
  initialize_appeals(self.c)
  self.qs=[dict(id='q1',question='Wrong?',options=[dict(id='А',text='No'),dict(id='Б',text='Yes')],answer='Б',source='Source'),dict(id='q2',question='Right?',options=[dict(id='А',text='Yes')],answer='А'),dict(id='q3',question='Missing?',options=[dict(id='А',text='Yes')],answer='А'),dict(id='q4',question='Pending?',options=[],criteria='Expected'),dict(id='q5',question='Reviewed?',options=[],criteria='Expected')]
  self.c.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?)',('a',1,'Employee','operator-primary',json.dumps(self.qs),json.dumps({'q1':'А','q2':'А','q4':'text','q5':'wrong'}),json.dumps({'q5':{'score':0,'note':'Explain'}}),100));self.c.commit()
  parent=self
  class H(AppealsMixin):
   admin=False;uid=1
   def require(self,admin=False,mutation=False):
    if admin and not self.admin:raise PermissionError()
    return {'user_id':self.uid}
   @contextmanager
   def account_db(self):
    try:yield parent.c;parent.c.commit()
    except:parent.c.rollback();raise
   def send(self,value):self.result=value
  self.h=H()
 def row(self):return self.c.execute('SELECT * FROM attempts WHERE id=?',('a',)).fetchone()
 def test_errors_only_finished(self):
  self.assertEqual([x['id'] for x in error_review(self.row())],['q1','q3','q5'])
  self.assertEqual(error_review(self.row())[0]['correct_answer'],'Б) Yes')
  self.assertTrue(error_review(self.row())[1]['unanswered'])
  self.c.execute('UPDATE attempts SET finished=NULL');self.assertEqual(error_review(self.row()),[])
 def test_attempt_api_hides_keys_until_finished(self):
  import app
  from unittest.mock import patch
  a=dict(self.row());a.update(position='operator',timed_out=0,deadline=200,started=10,version='test')
  with patch('app.db',self.h.account_db):
   finished=app.Handler.attempt_view(self.h,a)
   self.assertEqual(len(finished['errors']),3)
   self.post();finished=app.Handler.attempt_view(self.h,a)
   self.assertEqual(finished['appeals']['q1']['status'],'pending')
   a['finished']=None
   active=app.Handler.attempt_view(self.h,a)
   self.assertNotIn('errors',active)
   self.assertNotIn('appeals',active)
   self.assertNotIn('answer',active['question'])
   self.assertNotIn('criteria',active['question'])
 def post(self,q='q1',reason='Disagree'):return self.h.appeals_post('/api/test-appeals',{'attempt':'a','question':q,'reason':reason})
 def test_duplicate_is_idempotent(self):
  self.post();first=self.h.result;self.post();self.assertEqual(first,self.h.result)
  self.assertEqual(self.c.execute('SELECT count(*) FROM test_appeals').fetchone()[0],1)
 def test_owner_and_completion(self):
  self.h.uid=2
  with self.assertRaises(PermissionError):self.post()
  self.h.uid=1;self.c.execute('UPDATE attempts SET finished=NULL');self.c.commit()
  with self.assertRaises(PermissionError):self.post()
 def test_correct_unknown_and_pending_rejected(self):
  for q in ['q2','unknown','q4']:
   with self.assertRaises(ValueError):self.post(q)
 def test_reason_validation(self):
  for reason in ['', ' ', 'x'*3001,None]:
   with self.assertRaises(ValueError):self.post(reason=reason)
 def test_admin_reply_and_access(self):
  self.post();key=self.h.result['id']
  with self.assertRaises(PermissionError):self.h.appeals_get('/api/admin/test-appeals')
  with self.assertRaises(PermissionError):self.h.appeals_post('/api/admin/test-appeals/reply',{'id':key,'reply':'Reply'})
  self.h.admin=True;self.h.appeals_get('/api/admin/test-appeals');self.assertEqual(self.h.result[0]['correct_answer'],'Б) Yes')
  self.h.appeals_post('/api/admin/test-appeals/reply',{'id':key,'reply':'Reviewed'})
  self.assertEqual(self.c.execute('SELECT status,reply FROM test_appeals').fetchone()['reply'],'Reviewed')
  self.assertEqual(json.loads(self.row()['answers'])['q1'],'А')
if __name__=='__main__':unittest.main()

class OperatorCorrections(unittest.TestCase):
 def test_five_corrections_and_multi_choice(self):
  import app
  from appeals import correct_answer,validate_answer,error_review
  bank=app.OPERATOR_BANKS['primary'];qs={q['id'].rsplit('-',1)[-1]:q for q in bank['questions']}
  for n,a in [('053','А'),('040','Б'),('071','Г'),('072','Б')]:self.assertEqual(qs[n]['answer'],a)
  self.assertEqual(qs['072']['options'][1]['text'],'Отказать, так как сопровождение до 10 лет')
  q=qs['012'];self.assertTrue(q['multiple']);self.assertEqual(q['answer'],['А','Б'])
  self.assertEqual(app.public_question(q)['multiple'],True);self.assertNotIn('answer',app.public_question(q))
  self.assertTrue(correct_answer(q,['Б','А']))
  for given in [['А'],['Б'],['А','Б','В'],['А','А'],None,'А']:
   self.assertFalse(correct_answer(q,given))
  for bad in [[],['unknown'],['А','А'],'А',None,[{}]]:
   with self.assertRaises(ValueError):validate_answer(q,bad)
  self.assertEqual(validate_answer(q,['Б','А']),['Б','А'])
  row=dict(finished=100,questions=json.dumps([q]),answers=json.dumps({q['id']:['А']}),reviews='{}')
  self.assertEqual(app.summary(row)['correct'],0)
  review=error_review(row)[0];self.assertIn('шлеме',review['correct_answer']);self.assertIn('закрытой обуви',review['correct_answer'])
  row['answers']=json.dumps({q['id']:['Б','А']});self.assertEqual(app.summary(row)['correct'],1);self.assertEqual(error_review(row),[])
 def test_word_export_multiple_answers(self):
  import app,io,zipfile
  from testbanks import export_docx
  q=next(q for q in app.OPERATOR_BANKS['primary']['questions'] if q.get('multiple'))
  with zipfile.ZipFile(io.BytesIO(export_docx('Test',{'questions':[q]}))) as z:
   self.assertEqual(z.read('word/document.xml').count(b'w:highlight'),2)
