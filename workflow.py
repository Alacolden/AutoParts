"""Business operations. PostgreSQL executes one atomic, role-checked server function.
SQLite is an isolated demonstration implementation, not the production security boundary.
"""
import json, logging
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from uuid import uuid4

class Operations:
    def __init__(self,db):
        self.db=db
        if db.demo:
            db.c.execute('CREATE TABLE IF NOT EXISTS workflow_record(kind TEXT,record_id INTEGER,PRIMARY KEY(kind,record_id))')
            db.c.execute('CREATE TABLE IF NOT EXISTS request_sale(request_id INTEGER PRIMARY KEY REFERENCES product_request(id),order_id INTEGER UNIQUE REFERENCES orders(id))')
            for i,(action,title,parent) in enumerate([('sale','Оформить продажу','group:2'),('request','Создать заявку','group:2'),('fulfill','Выдать по заявке','group:2'),('cancel','Отменить заявку','group:2'),('receipt','Принять поставку','group:1')]):
                key='op:'+action
                # Only initialise defaults when the item is genuinely new; retain changed rights.
                if db.c.execute('INSERT OR IGNORE INTO app_menu VALUES (?,?,?,?,?,?)',(key,parent,title,'workflow','operation',50+i)).rowcount:
                    roles=('director','procurement_manager') if action=='receipt' else ('director','client_manager')
                    db.c.executemany('INSERT INTO app_role_menu VALUES (?,?,?,?,?,?)',[(r,key,1,1,0,0) for r in roles])
            db.c.commit()
        self.ready=db.demo or bool(db.query("SELECT to_regprocedure('app_meta.ap_operation_dated(text,integer,integer,integer,integer,integer,jsonb,numeric,text,date)') IS NOT NULL")[1][0][0])
        self.status_ready=db.demo or bool(db.query("SELECT to_regprocedure('app_meta.ap_order_status(integer,text)') IS NOT NULL")[1][0][0])
    def can(self,action):
        d=self.db
        rules={'sale':('orders:C order_item:C customer:R part:R warehouse_placement:R',('director','client_manager')),
               'request':('product_request:C request_item:C customer:R part:R',('director','client_manager')),
               'receipt':('supply:C supplier:R part:R warehouse_placement:C warehouse_placement:U cell:R',('director','procurement_manager')),
               'cancel':('product_request:U request_item:R',('director','client_manager')),
               'fulfill':('product_request:U request_item:R orders:C order_item:C customer:R part:R warehouse_placement:R',('director','client_manager'))}
        perms,roles=rules[action]
        return self.ready and d.role in roles and any(r[0]=='op:'+action and r[6] and r[7] for r in d.menu_rows()) and all(d.allowed(*p.split(':')) for p in perms.split())
    def managed(self,t,id):
        if not self.ready:return False
        if t in ('order_item','request_item'):
            key='id_order' if t=='order_item' else 'id_request'
            rows=self.db.query(f'SELECT {key} FROM {t} WHERE id=?',(id,))[1]
            if not rows:return False
            t='orders' if t=='order_item' else 'product_request';id=rows[0][0]
        if t not in ('orders','product_request','supply'):return False
        table='workflow_record' if self.db.demo else 'app_meta.workflow_record'
        return bool(self.db.query(f'SELECT 1 FROM {table} WHERE kind=? AND record_id=?',(t,id))[1])
    def parts(self):
        d=self.db
        if not d.allowed('part','R'):raise PermissionError('Нет доступа')
        q='SELECT p.id,p.article,p.name,p.retail_price,p.purchase_price,COALESCE((SELECT SUM(w.quantity) FROM warehouse_placement w WHERE w.id_part=p.id),0) FROM part p ORDER BY p.name'
        return d.query(q)[1]
    def reserved_orders(self):
        if not getattr(self,'status_ready',False) or not self.db.allowed('orders','R') or not self.db.allowed('order_item','R'):return {}
        table='workflow_record' if self.db.demo else 'app_meta.workflow_record'
        return dict(self.db.query(f"SELECT i.id_part,SUM(i.quantity) FROM order_item i JOIN orders o ON o.id=i.id_order JOIN {table} w ON w.kind='orders' AND w.record_id=o.id WHERE o.status IN ('В обработке','Оплачен') GROUP BY i.id_part")[1])
    def pending(self):
        if not self.db.allowed('product_request','R') or not self.db.allowed('request_item','R'):return {}
        return dict(self.db.query("SELECT i.id_part,SUM(i.quantity) FROM request_item i JOIN product_request r ON r.id=i.id_request WHERE r.status IN ('Новая','В ожидании поставки') GROUP BY i.id_part")[1])
    def run(self,action,customer=None,worker=None,request=None,supplier=None,cell=None,lines=None,price=None,delivery=None,document_date=None,order_status='Выполнен'):
        if not self.ready:raise ValueError('Сначала выполните workflow_dates_v131.sql в DBeaver от имени владельца базы.')
        if not self.can(action):raise PermissionError('Нет права на рабочую операцию')
        if action in ('sale','request') and not customer:raise ValueError('Выберите покупателя')
        if action in ('sale','fulfill') and not worker:raise ValueError('Выберите сотрудника')
        if action in ('cancel','fulfill') and not request:raise ValueError('Выберите заявку')
        lines=lines or []
        if action not in ('fulfill','cancel'):
            if not 1<=len(lines)<=200 or len({p for p,q in lines})!=len(lines) or any(type(p)!=int or type(q)!=int or p<=0 or not 1<=q<=1000000 for p,q in lines):raise ValueError('Добавьте от 1 до 200 разных запчастей с положительным количеством')
        try:
            day=date.today() if document_date is None or str(document_date).strip()=='' else date.fromisoformat(str(document_date).strip())
        except ValueError:
            raise ValueError('Дата документа: введите дату в формате ГГГГ-ММ-ДД, например 2026-12-04.') from None
        if action=='sale' and order_status not in ('В обработке','Оплачен','Выполнен'):raise ValueError('Выберите статус заказа')
        if action=='sale' and order_status!='Выполнен' and not getattr(self,'status_ready',False):raise ValueError('Выполните order_status_v141.sql')
        if action!='receipt':
            price=None;delivery=None
        if action=='receipt':
            if not supplier or not cell or len(lines)!=1:raise ValueError('Выберите поставщика, ячейку и одну запчасть')
            try:price=Decimal(str(price).replace(',','.'))
            except InvalidOperation:raise ValueError('Укажите закупочную цену')
            if not price.is_finite() or price<=0 or price!=price.quantize(Decimal('.01')):raise ValueError('Цена должна быть положительной, не более двух знаков после запятой')
            if not delivery or not delivery.strip() or len(delivery)>50:raise ValueError('Укажите срок доставки (до 50 символов)')
        if not self.db.demo:
            try:
                args=(action,customer,worker,request,supplier,cell,json.dumps([{'part':p,'qty':q} for p,q in lines]),price,delivery,day)
                if getattr(self,'status_ready',False): result=self.db.query('SELECT app_meta.ap_operation_status(?,?,?,?,?,?,CAST(? AS jsonb),CAST(? AS numeric),?,CAST(? AS date),?)',args+(order_status,))[1][0][0]
                else: result=self.db.query('SELECT app_meta.ap_operation_dated(?,?,?,?,?,?,CAST(? AS jsonb),CAST(? AS numeric),?,CAST(? AS date))',args)[1][0][0]
                logging.info('%s workflow %s id=%s',self.db.login,action,result);return result
            except Exception as e:
                if getattr(e,'sqlstate',None)=='P0001':raise ValueError(e.diag.message_primary) from e
                raise
        result=self._demo(action,customer,worker,request,supplier,cell,lines,price,delivery,day,order_status)
        logging.info('%s workflow %s id=%s',self.db.login,action,result);return result
    def _demo(self,action,customer,worker,request,supplier,cell,lines,price,delivery,day,order_status):
        c=self.db.c;today=day.isoformat()
        def mark(kind,id):c.execute('INSERT OR IGNORE INTO workflow_record VALUES (?,?)',(kind,id))
        def number(prefix):return prefix+datetime.now().strftime('%Y%m%d%H%M%S')+'-'+uuid4().hex[:8]
        c.execute('BEGIN IMMEDIATE')
        try:
            req=None
            if action in ('fulfill','cancel'):
                req=c.execute('SELECT id_customer,status,request_date FROM product_request WHERE id=?',(request,)).fetchone()
                if not req or req[1] not in ('Новая','В ожидании поставки'):raise ValueError('Заявка уже закрыта или не найдена')
                if c.execute('SELECT 1 FROM request_sale WHERE request_id=?',(request,)).fetchone():raise ValueError('Заказ по заявке уже создан')
                if action=='cancel':
                    c.execute("UPDATE product_request SET status='Отменена' WHERE id=?",(request,));mark('product_request',request);c.commit();return request
                if today<req[2]:raise ValueError('Дата выдачи не может быть раньше даты заявки')
                customer=req[0];lines=c.execute('SELECT id_part,quantity FROM request_item WHERE id_request=?',(request,)).fetchall()
            if not lines:raise ValueError('Нет позиций')
            total=Decimal(0);prices={}
            for p,q in lines:
                r=c.execute('SELECT retail_price,name FROM part WHERE id=?',(p,)).fetchone()
                if not r or q<=0:raise ValueError('Некорректная позиция')
                prices[p]=Decimal(str(r[0]));total+=prices[p]*q
                if action in ('sale','fulfill'):
                    stock=c.execute('SELECT COALESCE(SUM(quantity),0) FROM warehouse_placement WHERE id_part=?',(p,)).fetchone()[0]
                    sql="SELECT COALESCE(SUM(i.quantity),0) FROM request_item i JOIN product_request r ON r.id=i.id_request WHERE i.id_part=? AND r.status IN ('Новая','В ожидании поставки')"
                    args=(p,)
                    if req:sql+=' AND (r.request_date<? OR (r.request_date=? AND r.id<?))';args+=(req[2],req[2],request)
                    reserved=c.execute(sql,args).fetchone()[0]+self.reserved_orders().get(p,0)
                    if stock-reserved<q:raise ValueError(f'Недостаточно свободного товара: {r[1]}. Остаток {stock}, для ожидающих заявок {reserved}, требуется {q}.')
            if action=='request':
                id=c.execute('INSERT INTO product_request(request_number,request_date,total_amount,status,id_customer) VALUES (?,?,?,?,?)',(number('ЗВ-'),today,str(total),'В ожидании поставки',customer)).lastrowid
                c.executemany('INSERT INTO request_item(quantity,id_request,id_part) VALUES (?,?,?)',[(q,id,p) for p,q in lines]);mark('product_request',id)
            elif action=='receipt':
                p,q=lines[0];id=c.execute('INSERT INTO supply(supply_date,purchase_price,quantity,total_amount,delivery_time,id_supplier,id_part) VALUES (?,?,?,?,?,?,?)',(today,str(price),q,str(price*q),delivery,supplier,p)).lastrowid
                c.execute('INSERT INTO warehouse_placement(quantity,id_cell,id_part) VALUES (?,?,?) ON CONFLICT(id_cell,id_part) DO UPDATE SET quantity=warehouse_placement.quantity+excluded.quantity',(q,cell,p));c.execute("UPDATE cell SET status='занята' WHERE id=? AND status='пуста'",(cell,));mark('supply',id)
            else:
                id=c.execute('INSERT INTO orders(order_number,order_date,total_cost,status,id_worker,id_customer) VALUES (?,?,?,?,?,?)',(number('ЗК-'),today,str(total),order_status if action=='sale' else 'Выполнен',worker,customer)).lastrowid
                for p,q in lines:
                    c.execute('INSERT INTO order_item(quantity,sale_price,id_order,id_part) VALUES (?,?,?,?)',(q,str(prices[p]),id,p))
                    if action=='sale' and order_status!='Выполнен':continue
                    remain=q
                    for k,qty,cellid in c.execute('SELECT id,quantity,id_cell FROM warehouse_placement WHERE id_part=? AND quantity>0 ORDER BY id',(p,)).fetchall():
                        if not remain:break
                        delta=min(remain,qty);c.execute('UPDATE warehouse_placement SET quantity=quantity-? WHERE id=?',(delta,k));remain-=delta
                        c.execute("UPDATE cell SET status='пуста' WHERE id=? AND NOT EXISTS(SELECT 1 FROM warehouse_placement WHERE id_cell=? AND quantity>0)",(cellid,cellid))
                    if remain:raise ValueError('Остаток изменился')
                mark('orders',id)
                if req:
                    c.execute("UPDATE product_request SET status='Исполнена',total_amount=? WHERE id=?",(str(total),request));mark('product_request',request);c.execute('INSERT INTO request_sale VALUES (?,?)',(request,id))
            c.commit();return id
        except Exception:c.rollback();raise

    def change_status(self,order_id,target):
        if not self.status_ready:raise ValueError('Выполните order_status_v141.sql')
        if not self.can('sale') or not self.db.allowed('orders','U') or not self.db.allowed('order_item','R'):raise PermissionError('Нет доступа')
        if not self.db.demo:
            try:return self.db.query('SELECT app_meta.ap_order_status(?,?)',(order_id,target))[1][0][0]
            except Exception as e:
                if getattr(e,'sqlstate',None)=='P0001':raise ValueError(e.diag.message_primary) from e
                raise
        c=self.db.c;c.execute('BEGIN IMMEDIATE')
        try:
            r=c.execute('SELECT status FROM orders WHERE id=?',(order_id,)).fetchone()
            if not r or not self.managed('orders',order_id):raise ValueError('Заказ архивный или не найден')
            allowed={'В обработке':('Оплачен','Выполнен','Отменен'),'Оплачен':('Выполнен',)}
            if target not in allowed.get(r[0],()):raise ValueError('Этот переход статуса запрещен')
            if target=='Выполнен':
                lines=c.execute('SELECT id_part,quantity FROM order_item WHERE id_order=?',(order_id,)).fetchall()
                if not lines:raise ValueError('В заказе нет позиций')
                reservations=self.reserved_orders()
                for p,q in lines:
                    stock=c.execute('SELECT COALESCE(SUM(quantity),0) FROM warehouse_placement WHERE id_part=?',(p,)).fetchone()[0]
                    if stock<reservations.get(p,q):raise ValueError('Недостаточно товара для выдачи заказа')
                    remain=q
                    for k,qty,cellid in c.execute('SELECT id,quantity,id_cell FROM warehouse_placement WHERE id_part=? AND quantity>0 ORDER BY id',(p,)).fetchall():
                        if not remain:break
                        delta=min(remain,qty);c.execute('UPDATE warehouse_placement SET quantity=quantity-? WHERE id=?',(delta,k));remain-=delta
                        c.execute("UPDATE cell SET status='пуста' WHERE id=? AND NOT EXISTS(SELECT 1 FROM warehouse_placement WHERE id_cell=? AND quantity>0)",(cellid,cellid))
                    if remain:raise ValueError('Недостаточно товара для выдачи заказа')
            c.execute('UPDATE orders SET status=? WHERE id=?',(target,order_id));c.commit();return order_id
        except Exception:c.rollback();raise
