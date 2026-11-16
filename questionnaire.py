"""One-time employee registration questionnaire."""
import time
import re
from datetime import date,datetime,timezone,timedelta
from consent import CONSENT_VERSION
DEPARTMENTS=['Дирекция','Служба эксплуатации','Служба энергетики','Служба сервиса','Служба кассиров','Служба корпоративного развития']
EDUCATION=['Среднее специальное','Высшее']
QUESTIONNAIRE_FIELDS=[
 ('surname','Фамилия','text'),('givenName','Имя','text'),('patronymic','Отчество','text'),
 ('dept','Структурное подразделение','select'),('position','Должность','text'),
 ('birth_date','Дата рождения','date'),('address','Город/муниципальное образование текущего проживания','textarea'),
 ('phone','Контактный телефон для связи','tel'),
 ('email','Адрес электронной почты для связи','email'),
 ('education','Образование','select'),
 ('diploma_specialty','Специальность/профессия/квалификация (по диплому об образовании)','textarea'),
 ('additional_education','Дополнительное образование','textarea'),
 ('professional_advantages','Навыки и личные качества, которые я считаю своими профессиональными преимуществами','textarea')]
def validate_questionnaire(value,session):
 if not isinstance(value,dict):raise ValueError('Заполните анкету при регистрации')
 if value.get('personal_data_consent') is not True or value.get('consent_version')!=CONSENT_VERSION:raise ValueError('Ознакомьтесь с согласием на обработку персональных данных и поставьте галочку')
 result={}
 for key,label,kind in QUESTIONNAIRE_FIELDS:
  v=value.get(key,'');limit=4000 if kind=='textarea' else 200
  if not isinstance(v,str) or len(v)>limit or (key not in ('additional_education','professional_advantages') and not v.strip()):raise ValueError('Заполните поле «'+label+'» (до '+str(limit)+' символов)')
  result[key]=v.strip()
 if result['dept'] not in DEPARTMENTS:raise ValueError('Выберите структурное подразделение из списка')
 if result['education'] not in EDUCATION:raise ValueError('Выберите образование из списка')
 if not re.fullmatch(r'[+\d\s().-]+',result['phone']) or not 7<=len(re.sub(r'\D','',result['phone']))<=15:raise ValueError('Укажите корректный контактный телефон')
 if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',result['email']):raise ValueError('Укажите корректный адрес электронной почты')
 today=datetime.now(timezone(timedelta(hours=4))).date()
 try:
  born=date.fromisoformat(result['birth_date'])
  if not date(1900,1,1)<=born<=today:raise ValueError()
 except ValueError:raise ValueError('Укажите корректную дату рождения')
 name=' '.join(result[k] for k in ('surname','givenName','patronymic'))
 if len(name)>600:raise ValueError('ФИО слишком длинное')
 result.update(employee=name,filled_date=today.isoformat(),questionnaire_version='registration-2026-11-15',personal_data_consent=dict(accepted=True,accepted_at=int(time.time()),version=CONSENT_VERSION,employee=name))
 return result

