"""Regression checks run by the Docker build before this version can go live."""
import ast
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import app
from testbanks import configure_department_bank, question_count, select_questions, ELECTRICAL_SUPPLEMENT

class TechnicalTickets(unittest.TestCase):
 def check_ticket(self, bank, expected, topic=None):
  questions = {q['id']: q for q in bank['questions']}
  history = []
  for _ in range(10):
   chosen = select_questions(bank, history)
   self.assertEqual(len(chosen), expected)
   self.assertEqual(len(set(chosen)), expected)
   self.assertTrue(set(chosen) <= set(questions))
   if topic:
    self.assertEqual(sum(topic in questions[qid].get('section', '').upper() for qid in chosen), 5)
    available = {q['section'] for q in bank['questions'] if topic not in q.get('section', '').upper()}
    selected = {questions[qid]['section'] for qid in chosen if topic not in questions[qid].get('section', '').upper()}
    self.assertEqual(available, selected)
   history.insert(0, {'questions': json.dumps([questions[qid] for qid in chosen])})
 def test_mechanics_70(self):
  self.assertEqual(len(app.MECHANIC['questions']), 119)
  self.check_ticket(app.MECHANIC, 70, 'ГОСТ')
 def test_electricians_70_and_supplement(self):
  self.assertEqual(len(app.ELECTRICIAN['questions']), 183)
  self.check_ticket(app.ELECTRICIAN, 70, 'ЭЛЕКТРОБЕЗОПАСНОСТ')
  self.assertEqual(len(ELECTRICAL_SUPPLEMENT['questions']), 73)
  self.assertEqual([q['source_question_number'] for q in ELECTRICAL_SUPPLEMENT['questions']], list(range(1,74)))
  for q in ELECTRICAL_SUPPLEMENT['questions']:
   self.assertTrue(q['source'])
   self.assertIn(q['answer'], [o['id'] for o in q['options']])
   self.assertEqual(next(x for x in app.ELECTRICIAN['questions'] if x['id']==q['id']), q)
 def test_unchanged_builtin_questions(self):
  for filename, bank in [('electrician-combined.json', app.ELECTRICIAN), ('mechanic-combined.json', app.MECHANIC)]:
   original=json.loads(Path(filename).read_text())
   self.assertEqual(bank['questions'][:len(original['questions'])], original['questions'])
 def test_configure_idempotent_non_mutating(self):
  raw=json.loads(Path('electrician-combined.json').read_text())
  before=copy.deepcopy(raw)
  first=configure_department_bank(raw, 'Служба энергетики')
  second=configure_department_bank(first, 'Служба энергетики')
  self.assertEqual(raw,before)
  self.assertEqual(first,second)
  duplicate=copy.deepcopy(raw)
  duplicate['questions'].append(copy.deepcopy(ELECTRICAL_SUPPLEMENT['questions'][0]))
  self.assertEqual(len(configure_department_bank(duplicate,'Служба энергетики')['questions']),183)
 def test_uploaded_bank_policy(self):
  raw=json.loads(Path('mechanic-combined.json').read_text())
  configured=configure_department_bank(raw,'Служба эксплуатации')
  self.assertEqual(question_count(configured),70)
  self.check_ticket(configured,70,'ГОСТ')
  raw=json.loads(Path('electrician-combined.json').read_text())
  configured=configure_department_bank(raw,'Служба энергетики')
  self.assertEqual(question_count(configured),70)
  self.check_ticket(configured,70,'ЭЛЕКТРОБЕЗОПАСНОСТ')
 def test_other_roles_unchanged(self):
  self.assertEqual(question_count(app.CASHIER),20)
  self.assertEqual(question_count(app.OPERATOR_BANKS['primary']),38)
  self.assertEqual(question_count(app.OPERATOR_BANKS['secondary']),16)
  self.check_ticket(app.CASHIER,20)
  self.check_ticket(app.OPERATOR_BANKS['primary'],38)
  self.check_ticket(app.OPERATOR_BANKS['secondary'],16)
 def modules(self, session=None, loaded=None):
  class Request:
   path='/api/modules'
   account_get=lambda self,path: False
   messaging_get=lambda self,path: False
   def session(self): return session
   def send(self,value,*args,**kwargs): self.result=value
  request=Request()
  with patch('app.db'), patch('app.active_bank',return_value=loaded):
   app.Handler.get(request)
  return request.result
 def test_public_module_counts(self):
  modules={m['id']:m for m in self.modules()}
  self.assertEqual((modules['electrician-combined']['questions'],modules['electrician-combined']['ticket_count']), (183,70))
  self.assertEqual((modules['mechanic-combined']['questions'],modules['mechanic-combined']['ticket_count']), (119,70))
  self.assertEqual(modules['cashier-basics']['ticket_count'],20)
 def test_uploaded_module_counts(self):
  loaded=dict(id='uploaded-test',name='Test',department='Служба энергетики',bank=app.ELECTRICIAN)
  modules=self.modules({'profile':json.dumps({'dept':'Служба энергетики'})},loaded)
  self.assertEqual(modules[0]['ticket_count'],70)
  self.assertEqual(modules[0]['questions'],183)
 def test_technical_duration(self):
  for position,bank in [('mechanic',app.MECHANIC),('electrician',app.ELECTRICIAN)]:
   self.assertEqual(app.test_duration(bank,position),2700)
   self.assertEqual(bank['test_seconds'],2700)
  self.assertEqual(app.test_duration(app.CASHIER,'cashier'),1200)
  self.assertEqual(app.test_duration(app.OPERATOR_BANKS['primary'],'operator'),1800)
  self.assertEqual(app.test_duration(app.OPERATOR_BANKS['secondary'],'operator'),1200)
 def test_public_technical_timer(self):
  modules={m['id']:m for m in self.modules()}
  for name in ['mechanic-combined','electrician-combined']:
   self.assertEqual(modules[name]['test_seconds'],2700)
   self.assertEqual(modules[name]['ticket_count'],70)
  self.assertEqual(modules['cashier-basics']['test_seconds'],1200)
 def test_uploaded_technical_timer(self):
  for dept,bank in [('Служба энергетики',app.ELECTRICIAN),('Служба эксплуатации',app.MECHANIC)]:
   loaded=dict(id='uploaded-test',name='Test',department=dept,bank=bank)
   module=self.modules({'profile':json.dumps({'dept':dept})},loaded)[0]
   self.assertEqual(module['test_seconds'],2700)
   self.assertEqual(module['ticket_count'],70)
 def test_no_answer_leak(self):
  q=ELECTRICAL_SUPPLEMENT['questions'][0]
  public=app.public_question(q)
  self.assertNotIn('answer',public)
  self.assertNotIn('source',public)
 def test_modified_python_syntax(self):
  for filename in ['app.py','testbanks.py']:
   ast.parse(Path(filename).read_text(), filename=filename)

if __name__=='__main__':
 unittest.main()
