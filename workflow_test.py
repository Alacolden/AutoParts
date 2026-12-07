from tempfile import TemporaryDirectory
from pathlib import Path
from db import DB
from workflow import Operations
from decimal import Decimal

def reject(fn,typ=Exception):
    try:fn()
    except typ:return
    raise AssertionError('Expected rejection')
with TemporaryDirectory() as td:
    def db(user):return DB(True,'localhost','5432','autoparts_db',user,'Demo2026!',Path(td)/'demo.sqlite3')
    d=db('ivanov');op=Operations(d)
    stock=lambda p:d.query('SELECT COALESCE(SUM(quantity),0) FROM warehouse_placement WHERE id_part=?',(p,))[1][0][0]
    count=lambda t:d.query(f'SELECT count(*) FROM {t}')[1][0][0]
    p=1; initial=stock(p);n=count('orders')
    reject(lambda:op.run('sale',customer=1,worker=1,lines=[(p,1000000)]),ValueError)
    assert stock(p)==initial and count('orders')==n
    oid=op.run('sale',customer=1,worker=1,lines=[(p,2),(2,1)])
    assert stock(p)==initial-2 and op.managed('orders',oid)
    total=d.query('SELECT total_cost FROM orders WHERE id=?',(oid,))[1][0][0];assert total==13600
    assert d.query('SELECT count(*) FROM order_item WHERE id_order=?',(oid,))[1][0][0]==2
    print('PASS 1 atomic sale, multiple positions, sum, insufficient-stock rejection')
    rid=op.run('request',customer=1,lines=[(p,3)]);assert stock(p)==initial-2
    assert op.managed('product_request',rid)
    oid2=op.run('fulfill',request=rid,worker=1);assert stock(p)==initial-5
    assert d.query('SELECT order_id FROM request_sale WHERE request_id=?',(rid,))[1][0][0]==oid2
    assert d.query('SELECT status FROM product_request WHERE id=?',(rid,))[1][0][0]=='Исполнена'
    reject(lambda:op.run('fulfill',request=rid,worker=1),ValueError);assert stock(p)==initial-5
    print('PASS 2 request, fulfillment, persistent linkage, no duplicate')
    r=op.run('request',customer=1,lines=[(p,initial)]);reject(lambda:op.run('sale',customer=1,worker=1,lines=[(p,1)]),ValueError)
    op.run('cancel',request=r);assert d.query('SELECT status FROM product_request WHERE id=?',(r,))[1][0][0]=='Отменена'
    print('PASS 3 request priority and cancellation')
    m=db('sorokina');mo=Operations(m);before=stock(p);s=mo.run('receipt',supplier=1,cell=1,lines=[(p,5)],price='1000.50',delivery='5 дней');assert stock(p)==before+5 and mo.managed('supply',s)
    assert d.query('SELECT total_amount FROM supply WHERE id=?',(s,))[1][0][0]==5002.5
    reject(lambda:mo.run('sale',customer=1,worker=1,lines=[(p,1)]),PermissionError);m.close()
    print('PASS 4 procurement receipt and role separation')
    cl=db('lebedeva');co=Operations(cl);before=stock(p);co.run('sale',customer=1,worker=4,lines=[(p,1)]);assert stock(p)==before-1
    reject(lambda:co.run('receipt',supplier=1,cell=1,lines=[(p,1)],price='10',delivery='1 день'),PermissionError);cl.close()
    ro=db('reader1');rr=Operations(ro);assert not rr.can('sale');reject(lambda:rr.run('request',customer=1,lines=[(p,1)]),PermissionError);ro.close()
    print('PASS 5 client sales and reader restriction')
    before=stock(p);n=count('orders');reject(lambda:op.run('sale',customer=999999,worker=1,lines=[(p,1)]));assert stock(p)==before and count('orders')==n
    reject(lambda:op.run('receipt',supplier=1,cell=999999,lines=[(p,1)],price='1',delivery='1 день'));assert stock(p)==before
    print('PASS 6 invalid foreign keys rollback')
    d.close()
