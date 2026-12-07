from tempfile import TemporaryDirectory
from pathlib import Path
from db import DB
from workflow import Operations

def reject(f):
    try:f()
    except (ValueError,PermissionError):return
    raise AssertionError('operation should be rejected')
with TemporaryDirectory() as td:
    path=Path(td)/'db.sqlite3';d=DB(True,'localhost','5432','autoparts_db','ivanov','Demo2026!',path);op=Operations(d)
    stock=lambda:d.query('SELECT sum(quantity) FROM warehouse_placement WHERE id_part=1')[1][0][0]
    status=lambda oid:d.query('SELECT status FROM orders WHERE id=?',(oid,))[1][0][0]
    n=stock();a=op.run('sale',customer=1,worker=1,lines=[(1,3)],order_status='В обработке')
    assert stock()==n and status(a)=='В обработке' and op.reserved_orders()[1]==3
    reject(lambda:op.run('sale',customer=1,worker=1,lines=[(1,n-2)]))
    op.change_status(a,'Оплачен');assert stock()==n and status(a)=='Оплачен'
    reject(lambda:op.change_status(a,'Отменен'))
    op.change_status(a,'Выполнен');assert stock()==n-3 and status(a)=='Выполнен' and not op.reserved_orders()
    reject(lambda:op.change_status(a,'Выполнен'));assert stock()==n-3
    b=op.run('sale',customer=1,worker=1,lines=[(1,2)],order_status='В обработке');op.change_status(b,'Отменен');assert stock()==n-3 and not op.reserved_orders()
    c=op.run('sale',customer=1,worker=1,lines=[(1,2)],order_status='Оплачен');assert stock()==n-3
    r=op.run('request',customer=1,lines=[(1,n-4)]);reject(lambda:op.run('fulfill',request=r,worker=1));op.run('cancel',request=r)
    ro=DB(True,'localhost','5432','autoparts_db','reader1','Demo2026!',path);reject(lambda:Operations(ro).change_status(c,'Выполнен'));ro.close()
    op.change_status(c,'Выполнен');assert stock()==n-5
    reject(lambda:op.change_status(1,'Выполнен'))
    d.close()
print('PASS order lifecycle: reservation, payment, fulfillment once, cancellation, request priority, role restriction, legacy protection')
