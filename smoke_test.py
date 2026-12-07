import tempfile,os,sys
from pathlib import Path
from db import DB
from model import TABLES
from reports import REPORTS,CHARTS
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp)/'demo.sqlite3'
 def get(login,pw='Demo2026!'):return DB(True,'127.0.0.1','5432','autoparts_db',login,pw,p)
 def reject(fn):
  try:fn()
  except Exception:return
  raise AssertionError('Ожидался отказ')
 reject(lambda:get('ivanov','wrong'));print('PASS 01 неверный пароль')
 x=get('ivanov');assert len(TABLES)==25 and all(len(x.rows(t))>=10 for t in TABLES if t!='deleted_parts');print('PASS 02 24 предметные таблицы и журнал созданы')
 x.save('country',['Тестовая страна']);i=x.query("SELECT id FROM country WHERE name='Тестовая страна'")[1][0][0];x.save('country',['Тестовая страна 2'],i);x.delete('country',i);assert not x.query('SELECT id FROM country WHERE id=?',(i,))[1];print('PASS 03 добавление, изменение, удаление')
 reject(lambda:x.save('country',['']));reject(lambda:x.save('country',['Россия']));print('PASS 04 пустое поле, уникальность')
 reject(lambda:x.save('part',['T','Test','X','-1','2','1']));print('PASS 05 отрицательная цена')
 for n,(d,q) in REPORTS.items():
  if 'PostgreSQL' not in n:x.query(q,('2022-01-01','2026-12-31') if '?' in q else ())
 for n,(d,q,k) in CHARTS.items():x.query(q,('2022-01-01','2026-12-31') if '?' in q else ())
 print('PASS 06 15 отчетов и 6 аналитических запросов')
 assert x.manual('SELECT * FROM country')[1];reject(lambda:x.manual('DELETE FROM country'));reject(lambda:x.manual('SELECT * FROM demo_users'));print('PASS 07 ручной SELECT и блокировка запрещенных запросов')
 reject(lambda:x.password('wrong','NewDemo2026!'));x.password('Demo2026!','NewDemo2026!');x.close();reject(lambda:get('ivanov'));get('ivanov','NewDemo2026!').close();print('PASS 08 смена пароля')
 for u,t,bad in [('sorokina','supplier','worker'),('lebedeva','orders','supplier'),('orlova','worker','supplier'),('reader1','country','')]:
  x=get(u);assert x.allowed(t,'R');assert x.allowed(t,'C')==(u!='reader1');
  if bad:reject(lambda:x.rows(bad))
  if u=='lebedeva':reject(lambda:x.delete('order_item',1))
  if u=='reader1':reject(lambda:x.save('country',['Запрет']))
  x.close()
 print('PASS 09 4 ограниченные роли, запрет удаления позиции заказа')

 x=get('ivanov','NewDemo2026!');assert x.menu_allowed('dashboard');assert x.allowed('deleted_parts','R') and not x.allowed('deleted_parts','D');x.query("UPDATE app_role_menu SET w=0 WHERE role_name='director' AND menu_key='table:country'");assert not x.allowed('country','C');x.close();print('PASS 10 меню и права из БД, журнал только чтение')
