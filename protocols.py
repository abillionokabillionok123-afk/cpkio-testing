"""Administrator-only Word protocols built from immutable attempt snapshots."""
import io,json,zipfile
from appeals import correct_answer
from datetime import datetime,timezone,timedelta
from xml.sax.saxutils import escape

MIME='application/vnd.openxmlformats-officedocument.wordprocessingml.document'

def build_protocol(attempt,module_name,stats,department='',position_name=''):
 if not attempt['finished']:raise ValueError('Протокол доступен после завершения тестирования')
 local=timezone(timedelta(hours=3))
 def date(value,with_time=True):return datetime.fromtimestamp(value,local).strftime('%d.%m.%Y %H:%M:%S' if with_time else '%d.%m.%Y')
 questions=json.loads(attempt['questions']);answers=json.loads(attempt['answers']);reviews=json.loads(attempt['reviews'])
 survey=json.loads(attempt['questionnaire'] or '{}');department=survey.get('dept') or department or 'Не указано'
 elapsed=max(0,attempt['finished']-attempt['started']);minutes,seconds=divmod(elapsed,60)
 paragraphs=[]
 def p(text,style=None,bold=False,keep=False):
  props=('<w:pStyle w:val="'+style+'"/>' if style else '')+('<w:keepNext/>' if keep else '')
  runprops='<w:rPr><w:b/></w:rPr>' if bold else ''
  text='<w:br/>'.join('<w:t xml:space="preserve">'+escape(str(line))+'</w:t>' for line in str(text).split('\n'))
  paragraphs.append('<w:p><w:pPr>'+props+'</w:pPr><w:r>'+runprops+text+'</w:r></w:p>')
 p('Протокол тестирования','Title')
 p(module_name,'Subtitle')
 for label,value in [
  ('Протестирован',attempt['employee']),('Структурное подразделение',department),('Должность',survey.get('position') or position_name or attempt['position']),
  ('Начало тестирования',date(attempt['started'])),('Завершение тестирования',date(attempt['finished'])),('Количество вопросов',stats['total']),
  ('Правильных ответов',stats['correct']),('Неправильных ответов',stats['incorrect']),('Без ответа',stats['unanswered']),
  ('Затраченное время',str(minutes)+' мин '+str(seconds)+' сек'),('Дата формирования протокола',date(attempt['finished'],False))]:
  p(label+': '+str(value))
 if stats.get('pending'):p('Ответов ожидают проверки руководителем: '+str(stats['pending']))
 p('Вопросы и ответы','Heading1')
 for index,q in enumerate(questions,1):
  key=str(q['id']);given=answers.get(key);options=q.get('options',[]);expected=q.get('answer') or q.get('criteria','')
  def answer_text(value):
   if isinstance(value,list):return '; '.join(answer_text(v) for v in value)
   option=next((o for o in options if o['id']==value),None)
   return option['id']+') '+option['text'] if option else str(value or 'Ответ не дан')
  p(str(index)+'. '+q['question'],bold=True,keep=True)
  if q.get('section'):p('Источник: '+q['section'],'Source',keep=True)
  p('Ответ сотрудника: '+answer_text(given),keep=True)
  p(('Правильный ответ: ' if options else 'Критерии правильного ответа: ')+answer_text(expected),keep=True)
  if given is None:outcome='Ответ не дан'
  elif options:outcome='Правильно' if correct_answer(q,given) else 'Неправильно'
  elif key not in reviews:outcome='Ожидает проверки руководителем'
  else:outcome='Оценка руководителя: '+str(reviews[key]['score'])+' из 1'+(' · '+reviews[key]['note'] if reviews[key].get('note') else '')
  p('Результат: '+outcome,'Source')
 p('Идентификатор попытки: '+attempt['id'],'Source')
 document='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join(paragraphs)+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr></w:body></w:document>'
 styles='''<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/><w:sz w:val="22"/><w:color w:val="000000"/><w:lang w:val="ru-RU"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="264" w:lineRule="auto"/><w:widowControl/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:after="180"/><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Subtitle"><w:name w:val="Subtitle"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:jc w:val="center"/><w:spacing w:after="260"/></w:pPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="260" w:after="140"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Source"><w:name w:val="Source"/><w:basedOn w:val="Normal"/><w:rPr><w:sz w:val="19"/></w:rPr></w:style></w:styles>'''
 # Stable dates reflect the testing date, including Word document properties.
 stamp=datetime.fromtimestamp(attempt['finished'],timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
 core='<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>Протокол тестирования</dc:title><dcterms:created xsi:type="dcterms:W3CDTF">'+stamp+'</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">'+stamp+'</dcterms:modified></cp:coreProperties>'
 output=io.BytesIO()
 with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
  z.writestr('[Content_Types].xml','<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>')
  z.writestr('_rels/.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>')
  z.writestr('word/_rels/document.xml.rels','<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
  z.writestr('word/document.xml',document);z.writestr('word/styles.xml',styles);z.writestr('docProps/core.xml',core)
 return output.getvalue()

