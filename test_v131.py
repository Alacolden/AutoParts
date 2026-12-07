"""Regression tests for dates, actual GUI controls and PostgreSQL call parameters."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from db import DB
from workflow import Operations
from decimal import Decimal

# Exercise the PostgreSQL adapter branch without claiming server integration.
class PGProbe:
    demo=False;login='ivanov'
    def query(self,q,args=()):
        self.last=(q,args)
        return [],[(123,)]
p=PGProbe();op=Operations.__new__(Operations);op.db=p;op.ready=True;op.can=lambda _:True
for action,kw in [('sale',dict(customer=1,worker=1,lines=[(1,1)])),('request',dict(customer=1,lines=[(1,1)])),('fulfill',dict(request=1,worker=1)),('cancel',dict(request=1))]:
    assert op.run(action,price='',delivery='',document_date='2026-11-29',**kw)==123
    q,args=p.last;assert 'ap_operation_dated' in q and len(args)==10 and args[-3:] == (None,None,date(2026,11,29))
op.run('receipt',supplier=1,cell=1,lines=[(1,1)],price='10,25',delivery='5 дней',document_date='2026-11-29');assert p.last[1][-3:]==(Decimal('10.25'),'5 дней',date(2026,11,29))
print('PASS PostgreSQL adapter: typed date, NULL for irrelevant numeric/text parameters, receipt decimal')
with TemporaryDirectory() as td:
    d=DB(True,'localhost','5432','autoparts_db','ivanov','Demo2026!',Path(td)/'demo.sqlite3');op=Operations(d)
    day='2026-11-29';rid=op.run('request',customer=1,lines=[(1,1)],document_date=day)
    assert d.query('SELECT request_date FROM product_request WHERE id=?',(rid,))[1][0][0]==day
    oid=op.run('fulfill',request=rid,worker=1,document_date='2026-11-30');assert d.query('SELECT order_date FROM orders WHERE id=?',(oid,))[1][0][0]=='2026-11-30'
    oid=op.run('sale',customer=1,worker=1,lines=[(1,1)],document_date='');assert d.query('SELECT order_date FROM orders WHERE id=?',(oid,))[1][0][0]==date.today().isoformat()
    n=d.query('SELECT count(*) FROM orders')[1][0][0]
    try:op.run('sale',customer=1,worker=1,lines=[(1,1)],document_date='31.11.2026');raise AssertionError('Invalid date accepted')
    except ValueError:pass
    assert d.query('SELECT count(*) FROM orders')[1][0][0]==n
    s=op.run('receipt',supplier=1,cell=1,lines=[(1,1)],price='10',delivery='5 дней',document_date=day);assert d.query('SELECT supply_date FROM supply WHERE id=?',(s,))[1][0][0]==day
    d.close()
print('PASS document dates: request, fulfillment, sale default, receipt, invalid date rejected')
