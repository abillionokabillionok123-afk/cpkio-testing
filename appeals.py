"""Completed-test error review and employee appeals. No answer keys for active tests."""
import json,secrets,time

def correct_answer(q,value):
 expected=q.get('answer')
 if isinstance(expected,list):
  return isinstance(value,list) and all(isinstance(v,str) for v in value) and len(value)==len(set(value)) and set(value)==set(expected)
 return value==expected

def answer_text(q,value):
 if isinstance(value,list):return '; '.join(answer_text(q,v) for v in value)
 return next((o['id']+') '+o['text'] for o in q.get('options',[]) if o['id']==value),'Ответ не дан' if value is None else str(value))

def validate_answer(q,value):
 if q.get('multiple'):
  if not isinstance(value,list) or not value or len(value)>len(q['options']) or not all(isinstance(v,str) for v in value) or len(value)!=len(set(value)) or not set(value)<=set(o['id'] for o in q['options']):raise ValueError('Выберите один или несколько вариантов ответа')
  return value
 if not isinstance(value,str) or not value.strip() or len(value)>4000:raise ValueError('Введите ответ длиной до 4000 символов')
 if q['options'] and value not in [o['id'] for o in q['options']]:raise ValueError('Выберите вариант ответа')
 return value.strip()

def initialize_appeals(c):
 c.executescript('''CREATE TABLE IF NOT EXISTS test_appeals(id TEXT PRIMARY KEY,attempt_id TEXT NOT NULL,question_id TEXT NOT NULL,user_id INTEGER NOT NULL,reason TEXT NOT NULL,created INTEGER NOT NULL,status TEXT NOT NULL DEFAULT 'pending',reply TEXT NOT NULL DEFAULT '',reviewed INTEGER,reviewer INTEGER,UNIQUE(attempt_id,question_id,user_id));
 CREATE INDEX IF NOT EXISTS test_appeals_created ON test_appeals(created);''')

def error_review(a):
 if not a['finished']:return []
 answers=json.loads(a['answers']);reviews=json.loads(a['reviews']);items=[]
 for n,q in enumerate(json.loads(a['questions']),1):
  key=str(q['id']);value=answers.get(key);review=reviews.get(key)
  if q.get('options'):
   if correct_answer(q,value):continue
   correct=answer_text(q,q['answer']);own=answer_text(q,value)
  else:
   if value is not None and (review is None or review.get('score',0)>0):continue
   correct=q.get('criteria') or 'Эталон не указан. Обратитесь к руководителю.';own=value or 'Ответ не дан'
  items.append(dict(id=key,number=n,question=q['question'],employee_answer=own,correct_answer=correct,source=q.get('source',''),image=q.get('image'),review_note=(review or {}).get('note',''),unanswered=value is None))
 return items

class AppealsMixin:
 def appeals_get(self,path):
  if path!='/api/admin/test-appeals':return False
  self.require(admin=True)
  with self.account_db() as c:
   rows=c.execute('SELECT p.*,a.employee,a.attraction,a.questions,a.answers,a.reviews,a.finished FROM test_appeals p JOIN attempts a ON a.id=p.attempt_id ORDER BY p.created DESC,p.id').fetchall()
  items=[]
  for row in rows:
   q=next((q for q in json.loads(row['questions']) if str(q['id'])==row['question_id']),None)
   if not q:continue
   error=next((q for q in error_review(row) if q['id']==row['question_id']),None)
   items.append(dict(id=row['id'],attempt_id=row['attempt_id'],employee=row['employee'],attraction=row['attraction'],question=q['question'],reason=row['reason'],created=row['created'],status=row['status'],reply=row['reply'],reviewed=row['reviewed'],employee_answer=error['employee_answer'] if error else 'Оценка пересмотрена',correct_answer=error['correct_answer'] if error else 'Оценка пересмотрена'))
  self.send(items);return True
 def appeals_post(self,path,p):
  if path not in ('/api/test-appeals','/api/admin/test-appeals/reply'):return False
  s=self.require(admin=path.startswith('/api/admin/'),mutation=True);now=int(time.time())
  if path=='/api/test-appeals':
   aid=p.get('attempt');qid=p.get('question');reason=p.get('reason')
   if not isinstance(aid,str) or not isinstance(qid,str) or not isinstance(reason,str) or not 1<=len(reason.strip())<=3000:raise ValueError('Укажите вопрос и пояснение (до 3000 символов)')
   with self.account_db() as c:
    c.execute('BEGIN IMMEDIATE')
    a=c.execute('SELECT * FROM attempts WHERE id=? AND user_id=?',(aid,s['user_id'])).fetchone()
    if not a or not a['finished']:raise PermissionError('Оспаривание доступно только после завершения своего теста')
    if not any(q['id']==qid for q in error_review(a)):raise ValueError('Вопрос отсутствует в списке ошибок этой попытки')
    c.execute('INSERT INTO test_appeals(id,attempt_id,question_id,user_id,reason,created) VALUES(?,?,?,?,?,?) ON CONFLICT(attempt_id,question_id,user_id) DO NOTHING',(secrets.token_urlsafe(16),aid,qid,s['user_id'],reason.strip(),now))
    row=c.execute('SELECT id,status,reply FROM test_appeals WHERE attempt_id=? AND question_id=? AND user_id=?',(aid,qid,s['user_id'])).fetchone()
   self.send(dict(row));return True
  reply=p.get('reply');key=p.get('id')
  if not isinstance(key,str) or not isinstance(reply,str) or not 1<=len(reply.strip())<=3000:raise ValueError('Введите ответ сотруднику (до 3000 символов)')
  with self.account_db() as c:
   row=c.execute('SELECT id FROM test_appeals WHERE id=?',(key,)).fetchone()
   if not row:raise KeyError('Обращение не найдено')
   c.execute("UPDATE test_appeals SET status='reviewed',reply=?,reviewed=?,reviewer=? WHERE id=?",(reply.strip(),now,s['user_id'],key))
  self.send({'ok':True});return True

