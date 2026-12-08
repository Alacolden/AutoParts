import tkinter as tk
from tkinter import ttk, messagebox
from decimal import Decimal, InvalidOperation
from datetime import date
from model import TABLES, new_record_default
from ui_theme import input_hint

LABEL={'sale':'Оформить заказ','request':'Создать заявку','receipt':'Принять поставку','fulfill':'Выдать товар по заявке','cancel':'Отменить заявку'}
DESC={'sale':'Выберите покупателя и сотрудника, затем добавьте товары.',
      'request':'Укажите товары, которые ожидает покупатель. Заявка не списывает товар со склада.',
      'receipt':'Зарегистрируйте фактически полученную партию и выберите ячейку. Остаток увеличится автоматически.',
      'fulfill':'Проверьте состав заявки. При выдаче будет создан заказ по текущим розничным ценам и списан товар.'}

def screen(app,action,request_id=None,*,on_saved):
    """Open a transient form without replacing the table underneath it."""
    if not app.ops.ready:
        raise ValueError('Для рабочих операций выполните workflow_dates_v131.sql. Старые таблицы доступны через меню.')
    if not app.ops.can(action):
        raise PermissionError('Нет доступа')
    if app.root.grab_current() is not None:
        return None
    win=tk.Toplevel(app.root)
    win.withdraw()
    win.transient(app.root)
    width=min(920,app.root.winfo_screenwidth()-50)
    height=min(625,app.root.winfo_screenheight()-95)
    win.geometry(f'{width}x{height}')
    win.minsize(min(660,width),min(460,height))
    win.protocol('WM_DELETE_WINDOW',win.destroy)
    win.bind('<Escape>',lambda _e:win.destroy())
    try:
        first=_build_form(app,win,action,request_id,on_saved=on_saved)
        win.deiconify();win.update_idletasks();win.grab_set()
        first.focus_set()
    except Exception:
        win.destroy()
        raise
    return win


def _build_form(app,win,action,request_id=None,*,on_saved,initial_customer=None,
                initial_cart=None,initial_date=None):
    ops=app.ops
    if not ops.can(action):
        raise PermissionError('Нет доступа')
    win.title(LABEL[action]+' • AutoParts')
    p=ttk.Frame(win,padding=16);p.pack(fill='both',expand=True)
    ttk.Label(p,text=LABEL[action],style='Title.TLabel').pack(anchor='w',pady=(0,4))
    subtitle=ttk.Label(p,text=DESC[action],style='Sub.TLabel',justify='left')
    subtitle.pack(fill='x',anchor='w',pady=(0,10))
    p.bind('<Configure>',lambda e:subtitle.configure(wraplength=max(200,e.width-32)))
    top=ttk.Frame(p,style='Card.TFrame',padding=12);top.pack(fill='x',pady=(0,10));top.columnconfigure(1,weight=1)
    maps={};vs={};inputs=[];row=0
    day=tk.StringVar(value=initial_date or date.today().isoformat())
    order_status=tk.StringVar(value='В обработке' if ops.status_ready else 'Выполнен')

    def choose(key,title,table,inline_column=None):
        nonlocal row
        mp={f'{v}  ·  #{k}':k for k,v in app.db.lookup(table).items()}
        maps[key]=mp;v=tk.StringVar();vs[key]=v
        if inline_column is None:
            label_row=row;input_row=row;column=0;span=1;row+=1
        else:
            label_row=0;input_row=1;column=inline_column;span=2
        ttk.Label(top,text=title+' *',style='Card.TLabel').grid(row=label_row,column=column,columnspan=span,sticky='w',padx=(0,10),pady=(0,3))
        combo=ttk.Combobox(top,textvariable=v,values=list(mp),state='readonly',width=28)
        combo.grid(row=input_row,column=column+(inline_column is None),columnspan=span,sticky='ew',padx=(0,10),pady=(0,3))
        inputs.append(combo)
        input_hint(combo,v,'Выберите '+{'customer':'покупателя','worker':'сотрудника','supplier':'поставщика','cell':'ячейку'}[key])

    def value(key):return maps[key].get(vs[key].get()) if key in maps else None

    def date_field(parent,r):
        ttk.Label(parent,text='Дата документа',style='Card.TLabel').grid(row=r,column=0,sticky='w',padx=(0,10),pady=3)
        datebox=ttk.Frame(parent,style='CardInner.TFrame');datebox.grid(row=r,column=1,sticky='w',pady=3)
        input_hint(ttk.Entry(datebox,textvariable=day,width=14),day,'ГГГГ-ММ-ДД').pack(side='left')
        ttk.Button(datebox,text='Сегодня',command=lambda:day.set(date.today().isoformat())).pack(side='left',padx=6)

    if action=='sale':
        top.columnconfigure(1,weight=1,uniform='party')
        top.columnconfigure(3,weight=1,uniform='party')
        choose('customer','Покупатель','customer',0)
        choose('worker','Сотрудник','worker',2)
        bar=ttk.Frame(top,style='CardInner.TFrame');bar.grid(row=2,columnspan=4,sticky='ew',pady=(6,0))
        details=ttk.Frame(top,style='CardInner.TFrame');details.grid(row=3,columnspan=4,sticky='ew',pady=(6,0))
        date_field(details,0)
        summary=tk.StringVar()
        def summarize(*_):
            summary.set(f'{day.get() or date.today().isoformat()}  ·  {order_status.get()}')
        watches=[(v,v.trace_add('write',summarize)) for v in (day,order_status)]
        bar.bind('<Destroy>', lambda _e: [v.trace_remove('write',key) for v,key in watches],add='+')
        summarize()
        if ops.status_ready:
            ttk.Label(details,text='Статус заказа',style='Card.TLabel').grid(row=1,column=0,sticky='w',pady=3)
            ttk.Combobox(details,textvariable=order_status,values=('В обработке','Оплачен','Выполнен'),state='readonly',width=22).grid(row=1,column=1,sticky='w',pady=3)
            ttk.Label(details,text='В обработке / Оплачен: резерв. Выполнен: выдача и списание.',style='CardMuted.TLabel',wraplength=400).grid(row=1,column=2,sticky='w',padx=6)
        details.grid_remove()
        def toggle():
            if details.winfo_ismapped():
                details.grid_remove();toggle_btn.configure(text='Параметры заказа ▸')
            else:
                details.grid();toggle_btn.configure(text='Параметры заказа ▾')
        toggle_btn=ttk.Button(bar,text='Параметры заказа ▸',style='Link.TButton',command=toggle)
        toggle_btn.pack(side='left')
        ttk.Label(bar,textvariable=summary,style='CardMuted.TLabel').pack(side='left',padx=8)
    else:
        date_field(top,row);row+=1
        if action=='request':choose('customer','Покупатель','customer')
        if action=='fulfill':choose('worker','Сотрудник','worker')
    if action=='receipt':choose('supplier','Поставщик','supplier');choose('cell','Ячейка склада','cell')
    parts={r[0]:r for r in ops.parts()};pending=ops.pending() if action=='sale' else {};
    if action=='sale':
        for k,v in ops.reserved_orders().items():pending[k]=pending.get(k,0)+v
    cart=dict(initial_cart or {});
    if initial_customer and 'customer' in vs:vs['customer'].set(next((label for label,k in maps['customer'].items() if k==initial_customer),''))
    price=tk.StringVar();delivery=tk.StringVar(value=new_record_default('supply', next(f for f in TABLES['supply'][2] if f[0]=='delivery_time')));qty=tk.StringVar(value='1')
    if action=='receipt':
        for title,v,hint in [('Закупочная цена за шт., ₽',price,'Подставится из карточки детали'),('Срок доставки',delivery,'Например, 3 дня')]:
            ttk.Label(top,text=title,style='Card.TLabel').grid(row=row,column=0,sticky='w',pady=3);input_hint(ttk.Entry(top,textvariable=v),v,hint).grid(row=row,column=1,sticky='ew',pady=3);row+=1
    if action=='fulfill':
        header=app.db.query('SELECT request_number,status,id_customer FROM product_request WHERE id=?',(request_id,))[1]
        if not header:raise ValueError('Заявка не найдена')
        ttk.Label(top,text='Заявка '+header[0][0]+' • '+header[0][1],style='CardTitle.TLabel').grid(row=row,columnspan=2,sticky='w');row+=1
        for pid,q in app.db.query('SELECT id_part,quantity FROM request_item WHERE id_request=?',(request_id,))[1]:cart[pid]=q
    controls=ttk.Frame(p);controls.pack(fill='x',pady=(0,6))
    partvar=tk.StringVar();partmap={f'{r[1]} — {r[2]}  ·  '+(f'свободно {max(0,r[5]-pending.get(k,0))} из {r[5]}' if action=='sale' else f'остаток {r[5]}'):k for k,r in parts.items()}
    if action!='fulfill':
        controls.columnconfigure(1,weight=1)
        ttk.Label(controls,text='Запчасть').grid(row=0,column=0,sticky='w',padx=(0,8))
        def matching():
            typed=partvar.get().strip().casefold()
            if partvar.get() in partmap:return list(partmap)
            return [x for x,k in partmap.items() if all(
                word in f'{parts[k][1]} {parts[k][2]}'.casefold() for word in typed.split())]
        combo=ttk.Combobox(controls,textvariable=partvar,values=list(partmap),postcommand=lambda:combo.configure(values=matching()),width=24)
        input_hint(combo,partvar,'Артикул или название, например «фильтр»').grid(row=0,column=1,sticky='ew',padx=(0,8))
        ttk.Label(controls,text='Шт.').grid(row=0,column=2,sticky='w')
        input_hint(ttk.Entry(controls,textvariable=qty,width=5),qty,'1').grid(row=0,column=3,padx=4)
        def add():
            try:
                pid=partmap.get(partvar.get())
                if pid is None and partvar.get().strip():
                    matches=matching()
                    if len(matches)==1:pid=partmap[matches[0]]
                    elif len(matches)>1:raise ValueError('Уточните поиск или выберите деталь из списка')
                q=int(qty.get().strip() or '1')
                if not pid or not 1<=q<=1000000:raise ValueError('Выберите деталь и укажите положительное целое количество')
                if action=='receipt':cart.clear();price.set(str(parts[pid][4]))
                cart[pid]=cart.get(pid,0)+q;draw();qty.set('1');partvar.set('');combo.configure(values=list(partmap))
            except Exception as e:app.err(e,parent=win)
        ttk.Button(controls,text='Добавить',style='Accent.TButton',command=add).grid(row=0,column=4,sticky='e')
        combo.bind('<Return>',lambda _e:(add(),'break')[1])
    tree=app.grid(p,['Артикул','Деталь',('Свободно, шт.' if action=='sale' else 'На складе, шт.'),'Кол-во','Цена, ₽','Сумма, ₽'])
    tree.configure(height=6)
    tree.column('1',width=260,minwidth=180);tree.column('0',width=105,minwidth=90)
    bottom=ttk.Frame(p,style='Card.TFrame',padding=12);bottom.pack(side='bottom',fill='x',pady=(8,0),before=tree.master);totalvar=tk.StringVar();ttk.Label(bottom,textvariable=totalvar,style='CardTitle.TLabel').pack(side='left')
    def unit(pid):
        if action!='receipt':return Decimal(str(parts[pid][3]))
        try:
            x=Decimal(price.get().replace(',','.'));return x if x.is_finite() and x>0 else Decimal(0)
        except InvalidOperation:return Decimal(0)
    def draw(*_):
        tree.delete(*tree.get_children());total=Decimal(0)
        for j,(pid,q) in enumerate(cart.items()):
            r=parts[pid];u=unit(pid);total+=u*q;tree.insert('','end',iid=str(pid),values=(r[1],r[2],max(0,r[5]-pending.get(pid,0)) if action=='sale' else r[5],q,f'{u:.2f}',f'{u*q:.2f}'),tags=('odd' if j%2 else 'even',))
        totalvar.set(f'Итого: {total:,.2f} ₽'.replace(',',' '))
    def remove():
        if tree.selection():cart.pop(int(tree.selection()[0]),None);draw()
    if action!='fulfill':ttk.Button(bottom,text='Убрать позицию',command=remove).pack(side='left',padx=12)
    def to_request():
        try:
            first=_build_form(app,win,'request',on_saved=on_saved,initial_customer=value('customer'),
                              initial_cart=cart,initial_date=day.get())
        except Exception as e:
            for child in win.winfo_children():
                if child is not p:child.destroy()
            win.title(LABEL[action]+' • AutoParts')
            app.err(e,parent=win)
        else:
            p.destroy();first.focus_set()

    if action=='sale' and ops.can('request'):
        ttk.Button(bottom,text='В заявку',command=to_request).pack(side='left')
    busy=False
    def submit():
        nonlocal busy
        if busy:return
        try:
            if not day.get().strip():day.set(date.today().isoformat())
            parsed=date.fromisoformat(day.get().strip())
            day.set(parsed.isoformat())
        except ValueError:
            return app.err(ValueError('Дата документа: введите дату в формате ГГГГ-ММ-ДД.'),parent=win)
        if not messagebox.askyesno('Подтверждение',LABEL[action]+'? '+('Товар будет списан со склада.' if action=='fulfill' or (action=='sale' and order_status.get()=='Выполнен') else 'Товар будет зарезервирован.' if action=='sale' else 'Данные будут сохранены.'),parent=win):return
        busy=True;save.config(state='disabled')
        try:
            id=ops.run(action,customer=value('customer'),worker=value('worker'),request=request_id,supplier=value('supplier'),cell=value('cell'),lines=list(cart.items()),price=price.get() if action=='receipt' else None,delivery=delivery.get() if action=='receipt' else None,document_date=parsed,order_status=order_status.get())
        except Exception as e:app.err(e,parent=win);busy=False;save.config(state='normal');return
        win.destroy()
        on_saved({'sale':'orders','request':'product_request','receipt':'supply','fulfill':'orders'}[action],id)
        messagebox.showinfo('Операция завершена',f'{LABEL[action]}: сохранено (ID {id}).',parent=app.root)
    save=ttk.Button(bottom,text={'sale':'Сохранить заказ','request':'Сохранить заявку','receipt':'Принять товар','fulfill':'Создать заказ и выдать'}[action],style='Accent.TButton',command=submit);save.pack(side='right')
    ttk.Button(bottom,text='Отмена',command=win.destroy).pack(side='right',padx=8)
    if action=='receipt':
        watch=price.trace_add('write',draw)
        p.bind('<Destroy>',lambda e:price.trace_remove('write',watch) if e.widget is p else None,add='+')
    draw()
    return inputs[0] if inputs else tree
