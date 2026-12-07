from datetime import date
from decimal import Decimal, InvalidOperation
# name, caption, type, optional, reference
TABLES={}
def table(name,title,group,fields):
    TABLES[name]=(title,group,[('id','ID','int',False,None)]+[tuple(f.split('|')[:2])+((f.split('|')+['text'])[2] or 'text', 'optional' in f.split('|'), next((v[1:] for v in f.split('|') if v.startswith('@')),None)) for f in fields.split(';')])
for name,title in [('country','Страны'),('city','Города'),('street','Улицы'),('qualification','Квалификации'),('position','Должности'),('specialty','Специальности'),('profession','Профессии'),('workplace','Места работы'),('structural_division','Подразделения')]: table(name,title,'Справочники','name|Название')
table('manufacturer','Производители','Справочники','brand|Бренд;specialization|Специализация;phone|Телефон;email|Почта')
table('part','Запчасти','Справочники','article|Артикул;name|Наименование;category|Категория;purchase_price|Цена закупки|money;retail_price|Розничная цена|money;id_manufacturer|Производитель|int|@manufacturer')
table('cell','Ячейки склада','Справочники','cell_number|Номер ячейки;capacity|Вместимость, м²|money;status|Статус|text')
table('supplier','Поставщики','Закупки','name|Наименование;category|Категория;phone|Телефон;rates|Расценки|text|optional;id_country|Страна|int|@country')
table('contract','Договоры','Закупки','contract_number|Номер договора;start_date|Начало|date;end_date|Окончание|date;id_supplier|Поставщик|int|@supplier;id_worker|Сотрудник|int|@worker')
table('supply','Поставки','Закупки','supply_date|Дата поставки|date;purchase_price|Цена закупки|money;quantity|Количество|int;total_amount|Сумма|money;delivery_time|Срок доставки;id_supplier|Поставщик|int|@supplier;id_part|Запчасть|int|@part')
table('defect','Брак','Закупки','record_date|Дата фиксации|date;reason|Причина;replacement_status|Статус замены;quantity|Количество|int;id_part|Запчасть|int|@part;id_supplier|Поставщик|int|@supplier')
table('warehouse_placement','Остатки по ячейкам','Склад','quantity|Количество|int;id_cell|Ячейка|int|@cell;id_part|Запчасть|int|@part')
table('customer','Покупатели','Продажи','surname|Фамилия;first_name|Имя;patronymic|Отчество|text|optional;phone|Телефон')
table('orders','Заказы','Продажи','order_number|Номер заказа;order_date|Дата заказа|date;total_cost|Сумма заказа|money;status|Статус;id_worker|Сотрудник|int|@worker;id_customer|Покупатель|int|@customer')
table('order_item','Позиции заказов','Продажи','quantity|Количество|int;sale_price|Цена продажи|money;id_order|Заказ|int|@orders;id_part|Запчасть|int|@part')
table('product_request','Заявки','Продажи','request_number|Номер заявки;request_date|Дата заявки|date;total_amount|Сумма заявки|money;status|Статус;id_customer|Покупатель|int|@customer')
table('request_item','Позиции заявок','Продажи','quantity|Количество|int;id_request|Заявка|int|@product_request;id_part|Запчасть|int|@part')
table('worker','Сотрудники','Кадры','surname|Фамилия;first_name|Имя;patronymic|Отчество|text|optional;gender|Пол;birth_date|Дата рождения|date;house_number|Дом;apartment_number|Квартира|text|optional;work_experience|Стаж, лет|int;id_city|Город|int|@city;id_street|Улица|int|@street;id_country|Страна|int|@country')
table('employment_book_record','Трудовая книжка','Кадры','record_date|Дата записи|date;termination_reason|Причина увольнения|text|optional;event_type|Мероприятие;id_worker|Сотрудник|int|@worker;id_qualification|Квалификация|int|@qualification;id_position|Должность|int|@position;id_specialty|Специальность|int|@specialty;id_profession|Профессия|int|@profession;id_workplace|Место работы|int|@workplace;id_structural_division|Подразделение|int|@structural_division')
table('deleted_parts','Удаленные запчасти','Журналы','part_id|ID удаленной детали|int|optional;article|Артикул|text|optional;name|Наименование|text|optional;retail_price|Розничная цена|money|optional;deleted_at|Дата удаления|text|optional')
ROLES={'director':'Директор','procurement_manager':'Менеджер по закупкам','client_manager':'Менеджер по работе с клиентами','accountant':'Бухгалтер','readonly':'Только чтение'}
WRITE={'procurement_manager': 'supplier supply contract part manufacturer defect warehouse_placement'.split(), 'client_manager':'customer product_request request_item orders order_item'.split(),'accountant':'worker employment_book_record qualification position specialty profession workplace structural_division'.split()}
READ={'procurement_manager':'country cell'.split(),'client_manager':'part warehouse_placement'.split(),'accountant':'orders order_item supply contract warehouse_placement cell part'.split()}
USERS={'ivanov':'director','sorokina':'procurement_manager','lebedeva':'client_manager','orlova':'accountant','reader1':'readonly','reader2':'readonly'}
LABELS={'worker':"surname || ' ' || first_name",'customer':"surname || ' ' || first_name",'manufacturer':'brand','cell':'cell_number','part':"article || ' — ' || name",'orders':'order_number','product_request':'request_number'}
CHOICES={'gender':['М','Ж'],'event_type':['приём','перевод','увольнение'],'status:cell':['пуста','занята','частично занята'],'status:orders':['Новый','В обработке','Оплачен','Выполнен','Отменен'],'status:product_request':['Новая','В ожидании поставки','Исполнена','Отменена']}
# Defaults for new records only; never invent prices or choose an unrelated FK.
NEW_RECORD_DEFAULTS = {
    ('cell', 'status'): 'пуста',
    ('warehouse_placement', 'quantity'): '0',
    ('worker', 'work_experience'): '0',
    ('employment_book_record', 'event_type'): 'приём',
    ('orders', 'status'): 'Новый',
    ('product_request', 'status'): 'Новая',
    ('defect', 'replacement_status'): 'Ожидается',
    ('supply', 'delivery_time'): 'Получено',
}
TODAY_FIELDS = {'start_date', 'supply_date', 'record_date', 'order_date', 'request_date'}

def new_record_default(table_name, field, today=None):
    """Return an explicit, editable default for an add form (not an edit)."""
    name, _, kind, optional, reference = field
    if reference or optional:
        return ''
    if (table_name, name) in NEW_RECORD_DEFAULTS:
        return NEW_RECORD_DEFAULTS[table_name, name]
    if name == 'quantity':
        return '1'
    if kind == 'date' and name in TODAY_FIELDS:
        return (today or date.today()).isoformat()
    return ''

def rights(role,t):
    if t=='deleted_parts':return {'R'} if role in ('director','readonly') else set()
    if role=='director': return set('CRUD')
    if role=='readonly': return {'R'}
    if t in WRITE.get(role,[]): return set('CRU' if role=='client_manager' and t=='order_item' else 'CRUD')
    return {'R'} if t in READ.get(role,[]) else set()
def validate(field,value):
    name,caption,kind,opt,ref=field
    if value is None or str(value).strip()=='':
        if opt:return None
        raise ValueError(f'Заполните поле «{caption}»')
    value=str(value).strip()
    try:
        if kind=='int':
            n=int(value)
            if n<0 or (name=='quantity' and n==0): raise ValueError()
            return n
        if kind=='money':
            n=Decimal(value.replace(',','.'))
            if not n.is_finite() or n<0 or (name in ('purchase_price','retail_price','sale_price','capacity','total_cost','total_amount') and n==0):raise ValueError()
            return str(n)
        if kind=='date': return date.fromisoformat(value).isoformat()
    except (ValueError,InvalidOperation):raise ValueError(f'Некорректное значение: {caption}')
    if name=='phone' and (len(value)<5 or not all(c.isdigit() or c in '+- ()' for c in value)):raise ValueError('Некорректный телефон')
    if name=='email' and '@' not in value:raise ValueError('Некорректная почта')
    return value
