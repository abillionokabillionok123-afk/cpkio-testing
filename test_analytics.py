import json, unittest
import app
class AnalyticsTests(unittest.TestCase):
 def row(self,aid,name='Иванов Иван',score=8,position='operator',module='mill',started=1,finished=2,pending=False):
  qs=[dict(id=i,options=[{'id':'А'}],answer='А') for i in range(10)]
  answers={str(i):'А' if i<score else 'Б' for i in range(10)}
  if pending:qs[-1]['options']=[];answers['9']='Ситуация'
  return dict(id=aid,employee=name,position=position,attraction=module,started=started,finished=finished,questions=json.dumps(qs),answers=json.dumps(answers),reviews='{}')
 def test_counts_pending_threshold_and_latest_ranking(self):
  rows=[self.row('old',score=10),self.row('new',name=' иванов   ИВАН ',score=7,started=3),self.row('pending',pending=True,started=5),self.row('active',finished=None),self.row('mechanic',name='Петров Пётр',position='mechanic',score=8),self.row('other-test',score=9,module='russian-coaster')]
  data=app.analytics(rows);a=data['overall']
  self.assertEqual((a['completed'],a['verified'],a['passed'],a['failed'],a['pending'],a['active']),(5,4,3,1,1,1));self.assertEqual(a['employees'],2)
  person=next(p for p in a['strong'] if p['position']=='operator');self.assertEqual((person['tests'],person['percent'],person['passed_tests']),(2,80,1))
  self.assertEqual(data['services'][1]['passed'],1);self.assertEqual(data['services'][2]['completed'],0);self.assertIsNone(data['services'][2]['average'])
  self.assertEqual(app.analytics([self.row('low',score=0)])['overall']['weak'][0]['percent'],0)
 def test_all_history_not_recent_thousand(self):
  a=app.analytics([self.row(str(i),name='Тест '+str(i),score=8) for i in range(1002)])['overall'];self.assertEqual((a['passed'],a['employees']),(1002,1002));self.assertEqual(len(a['strong']),5)
 def test_empty(self):
  a=app.analytics([])['overall'];self.assertEqual(a['completed'],0);self.assertIsNone(a['pass_rate']);self.assertEqual(a['strong'],[])
