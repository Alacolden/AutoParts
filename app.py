import tkinter as tk
from tkinter import ttk,messagebox,filedialog,simpledialog,font
import csv,logging,sys
from datetime import date
from pathlib import Path
from db import DB
from model import *
from navigation_ui import label as navigation_label, load_japanese_font, menu_icon
from reports import REPORTS,CHARTS
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image, ImageTk
from ui_theme import (NAVIGATION_MODES, DARK, apply_theme, input_hint, load_preferences,
                      palette_for, record_hint, show_preferences, style_text)
from error_messages import explain
from dashboard import render
from workflow import Operations
from grid_view import GridTree
from workflow_ui import screen as operation_screen
BASE=Path(__file__).parent
CREATE_OPERATIONS={'orders':'sale','product_request':'request','supply':'receipt'}
NAV_BG='#18263a'
NAV_ACTIVE='#2d4664'
NAV_HOVER='#253b55'
NAV_TEXT='#e4edf8'
NAV_FOCUS='#87b9ff'
EXIT_BG='#b42332'
EXIT_HOVER='#8f1b28'
class App:
    def __init__(self,root):
        self.japanese=False
        self.root=root; self.db=None;self.timer=None;self.root.title('AutoParts • Магазин автозапчастей');root.geometry('1280x820');root.minsize(1050,700);root.configure(bg='#e9eef3')
        self.preferences=load_preferences();self.colors=palette_for(self.preferences);self.redraw_chart=None;apply_theme(root,self.preferences);root.protocol('WM_DELETE_WINDOW',self.close);root.report_callback_exception=self.callback_error;self.login_screen()
    def callback_error(self,exc_type,e,tb):self.err(e)
    def err(self,e,context='',table=None,parent=None):
        title,text=explain(e,context,table)
        logging.warning('operation failed: type=%s code=%s context=%s table=%s',type(e).__name__,getattr(e,'sqlstate',None) or getattr(e,'sqlite_errorname',None),context,table)
        messagebox.showerror(title,text,parent=parent or self.root)
    def clear(self):
        if self.timer:self.root.after_cancel(self.timer);self.timer=None
        for w in self.root.winfo_children():w.destroy()
        self.root.unbind('<Control-f>');self.root.unbind('<Control-n>');self.root.unbind('<F2>');self.root.unbind('<F5>');self.root.unbind('<F1>')
    def login_screen(self):
        self.clear()
        shell=ttk.Frame(self.root);shell.place(relx=.5,rely=.5,anchor='center')
        brand=tk.Frame(shell,bg=DARK,padx=25,pady=22);brand.pack(fill='x')
        tk.Label(brand,text='AutoParts',font=('DejaVu Sans',26,'bold'),bg=DARK,fg='white').pack(anchor='w')
        tk.Label(brand,text='Магазин автозапчастей  •  Вход в систему',bg=DARK,fg='#c6dce9',font=('DejaVu Sans',11)).pack(anchor='w',pady=(5,0))
        p=ttk.Frame(shell,padding=25,style='Card.TFrame');p.pack(fill='x')
        self.login_vars=[]
        for n,(label,default) in enumerate([('Сервер','127.0.0.1'),('Порт','5432'),('База данных','autoparts_db'),('Логин','ivanov'),('Пароль','')]):
            v=tk.StringVar(value=default);self.login_vars.append(v);ttk.Label(p,text=label,style='Card.TLabel').grid(row=n,column=0,sticky='w',pady=6);e=ttk.Entry(p,textvariable=v,width=32,show='•' if label=='Пароль' else '');e.grid(row=n,column=1,padx=(15,0),pady=6,sticky='ew');e.bind('<Return>',lambda e:self.login())
        self.demo=tk.BooleanVar(value='--demo' in sys.argv)
        hint=ttk.Label(p,text='',style='CardMuted.TLabel');hint.grid(row=5,columnspan=2,sticky='w',pady=(8,0))
        def hint_update(*_):hint.config(text='Демо: ivanov / Demo2026!' if self.demo.get() else 'Используйте учетную запись PostgreSQL.')
        self.demo.trace_add('write',hint_update);hint_update()
        ttk.Button(p,text='Войти',style='Accent.TButton',command=self.login).grid(row=6,columnspan=2,sticky='ew',pady=(15,0));e.focus_set()
    def login(self):
        try:self.db=DB(self.demo.get(),*[v.get() for v in self.login_vars]);self.ops=Operations(self.db);self.main()
        except Exception as e:
            if self.db:self.db.close();self.db=None
            self.err(e,'login')
        finally:self.login_vars[-1].set('')
    def main(self):
        self.clear()
        bar=tk.Frame(self.root,bg=NAV_BG,padx=12,pady=5);bar.pack(fill='x')
        tk.Label(bar,text='AP',bg=NAV_ACTIVE,fg='#cfe2ff',font=(self.preferences['font'],10,'bold'),padx=7,pady=5).pack(side='left',padx=(0,6))
        tk.Label(bar,text='AutoParts',bg=NAV_BG,fg='white',
                 font=(self.preferences['font'],15,'bold')).pack(side='left',padx=(0,12))
        self.exit_button=tk.Button(bar,text='× '+self.nav_label('Выйти'),command=self.logout,
                                   background=EXIT_BG,foreground='white',activebackground=EXIT_HOVER,
                                   activeforeground='white',relief='flat',borderwidth=0,padx=11,pady=6,
                                   highlightthickness=1,highlightbackground=NAV_BG,
                                   highlightcolor=NAV_FOCUS,takefocus=True)
        self.exit_button.pack(side='right',padx=(7,0))
        self.exit_button.bind('<Return>',lambda e:(self.exit_button.invoke(),'break')[1])
        self.nav=tk.Frame(bar,bg=NAV_BG)
        self.nav.pack(side='left',fill='both',expand=True)
        ttk.Separator(self.root).pack(fill='x')
        self.status=tk.StringVar(value=self.nav_label('Готово'))
        statusbar=ttk.Frame(self.root,style='Nav.TFrame',padding=(15,5))
        statusbar.pack(side='bottom',fill='x')
        ttk.Label(statusbar,textvariable=self.status,style='Status.TLabel').pack(side='left')
        ttk.Label(statusbar,style='Status.TLabel',text='  ·  '.join((
            self.db.login,ROLES[self.db.role],'Демо SQLite' if self.db.demo else 'PostgreSQL'))).pack(side='right')
        self.body=ttk.Frame(self.root,padding=18);self.body.pack(fill='both',expand=True)
        self.subtitle=None
        def wrap(e):
            if self.subtitle is not None and self.subtitle.winfo_exists():
                self.subtitle.configure(wraplength=max(100,e.width-40))
        self.body.bind('<Configure>',wrap)
        self.nav_sections=self.build_navigation();self.nav_current='home'
        self.nav.bind('<Configure>',self.fit_navigation)
        self.render_navigation()
        if any(k=='guide' for _,items in self.nav_sections.values() for k,_,_ in items):
            self.root.bind('<F1>',lambda e:self.help())
        self.show_section('home')

    def nav_label(self,text,key=None):
        return navigation_label(self.japanese,text,key)

    def toggle_japanese(self):
        self.japanese=not self.japanese
        self.exit_button.configure(text='× '+self.nav_label('Выйти'))
        self.render_navigation()
        if self.landing_section is not None:
            self.show_section(self.landing_section)

    def render_navigation(self):
        for widget in self.nav.winfo_children():widget.destroy()
        self.nav_buttons={}
        self.nav_icons={}  # Tk does not keep a Python reference to each image.
        dropdowns=self.preferences['navigation']==NAVIGATION_MODES[0]
        theme=dict(background=NAV_BG,foreground=NAV_TEXT,activebackground=NAV_HOVER,
                   activeforeground='white',relief='flat',borderwidth=0,padx=6,pady=6,
                   highlightthickness=1,highlightbackground=NAV_BG,highlightcolor=NAV_FOCUS,
                   font='TkDefaultFont',takefocus=True)
        for key,(title,items) in self.nav_sections.items():
            title=self.nav_label(title,key)
            image=menu_icon(self.nav,key)
            decoration={}
            if image is not None:
                self.nav_icons[key]=image
                decoration={'image':image,'compound':'left'}
            if dropdowns and items:
                w=tk.Menubutton(self.nav,text=title+' ⌄',indicatoron=False,direction='below',**theme,**decoration)
                menu=tk.Menu(w,tearoff=False,background='#203149',foreground=NAV_TEXT,
                             activebackground=NAV_ACTIVE,activeforeground='white',
                             borderwidth=1,font='TkMenuFont')
                for item_key,caption,fn in items:
                    menu.add_command(label=self.nav_label(caption,item_key),command=lambda k=key,fn=fn:self.open_nav_item(k,fn))
                w.configure(menu=menu)
                def post(_event,button=w,popup=menu):
                    popup.tk_popup(button.winfo_rootx(),button.winfo_rooty()+button.winfo_height())
                    return 'break'
                for seq in ('<Return>','<space>','<Down>'):w.bind(seq,post)
            else:
                w=tk.Button(self.nav,text=title,command=lambda k=key:self.show_section(k),**theme,**decoration)
                w.bind('<Return>',lambda e,w=w:(w.invoke(),'break')[1])
            self.nav_buttons[key]=w
        self.select_nav(self.nav_current)
        self.nav.after_idle(self.fit_navigation)

    def fit_navigation(self,_event=None):
        if not self.nav.winfo_exists() or self.nav.winfo_width()<20:return
        width=self.nav.winfo_width()
        used=row=col=0
        for btn in self.nav_buttons.values():
            needed=btn.winfo_reqwidth()+3
            if used and used+needed>width:row+=1;col=0;used=0
            btn.grid(row=row,column=col,sticky='w',padx=(0,3),pady=2)
            used+=needed;col+=1

    def select_nav(self,key):
        self.nav_current=key
        for k,w in self.nav_buttons.items():
            w.configure(background=NAV_ACTIVE if k==key else NAV_BG,
                        foreground='white' if k==key else NAV_TEXT)

    def open_nav_item(self,key,fn):
        # A menu item can open a dialog; don't rebuild or discard the current form.
        if key not in ('misc','help'):
            self.select_nav(key)
        fn()

    def build_navigation(self):
        rows=sorted(self.db.menu_rows(),key=lambda r:(r[5],r[0]))
        sections={'home':('Главная',[])}
        for parent,ancestor,title,_,_,_,read,*_ in rows:
            if ancestor is not None or not read:continue
            children=[]
            for key,group,caption,_,action,_,can_read,*_ in rows:
                if group!=parent or not can_read:continue
                ref=key.split(':',1)[-1]
                if action=='table' and ref in TABLES and self.db.allowed(ref,'R'):
                    fn=lambda t=ref:self.table(t)
                elif action=='documents' and ref in REPORTS and self.avail(REPORTS[ref][0]) and not ('PostgreSQL' in key and self.db.demo):
                    fn=lambda report=ref:self.documents(report)
                elif action in ('settings','password','help','about','analytics'):
                    fn={'settings':self.settings,'password':self.password,'help':self.help,
                        'analytics':self.analytics,'about':self.about}[action]
                else:continue
                children.append((key,caption,fn))
            if parent=='documents' and self.db.role=='director':
                children.append(('manual_sql','Ручной SQL',lambda:self.documents(manual_open=True)))
            if parent=='misc' and any(key=='settings' for key,_,_ in children):
                children.append(('language','Японский язык (日本語)',self.toggle_japanese))
            if children:sections[parent]=(title,children)
        return sections

    def show_section(self,key):
        self.select_nav(key)
        if key=='home':
            self.home()
            return
        title,items=self.nav_sections[key]
        self.reset(self.nav_label(title,key),self.nav_label(
            'Выберите нужный пункт. Здесь показано только то, что доступно вашей роли.'))
        self.landing_section=key
        self.render_cards([(self.nav_label(caption,item_key),'',fn,False) for item_key,caption,fn in items])

    def about(self):
        from guide_ui import open_about
        return open_about(self.root, BASE)

    def operation(self,action,request_id=None):
        source=getattr(self,'tree',None)
        def saved(table,record_id):
            if source is None or not source.winfo_exists():return
            selection=source.selection()
            self.refresh()
            item=str(record_id) if self.t==table and source.exists(str(record_id)) else next(iter(selection),'')
            if item and source.exists(item):
                source.selection_set(item);source.focus(item);source.see(item)
        try:return operation_screen(self,action,request_id,on_saved=saved)
        except Exception as e:self.err(e)
    def fulfill_selected(self,cancel=False):
        try:
            i=self.selected()
            if cancel:
                if messagebox.askyesno('Отмена заявки','Отменить выбранную заявку?',parent=self.root):self.ops.run('cancel',request=i);self.refresh()
            else:self.operation('fulfill',i)
        except Exception as e:self.err(e)
    def reset(self,title,subtitle='',section=None):
        self.redraw_chart=None
        if self.timer:self.root.after_cancel(self.timer);self.timer=None
        for w in self.body.winfo_children():w.destroy()
        self.landing_section=None
        self.status.set(self.nav_label('Готово'))
        for seq in ('<Control-f>','<Control-n>','<F2>','<F5>'):self.root.unbind(seq)
        if section:
            ttk.Label(self.body,text=section.upper(),style='Eyebrow.TLabel').pack(anchor='w',pady=(0,3))
        ttk.Label(self.body,text=title,style='Title.TLabel').pack(anchor='w',pady=(0,5))
        self.subtitle=ttk.Label(self.body,text=subtitle,style='Sub.TLabel',wraplength=max(100,self.body.winfo_width()-40),justify='left');self.subtitle.pack(fill='x',anchor='w',pady=(0,12))
    def home(self):
        self.reset(self.nav_label('Рабочий стол'),self.nav_label(
            'Частые действия доступны сразу. Для остальных выберите раздел в верхней панели.'))
        self.landing_section='home'
        if not self.ops.ready:
            ttk.Label(self.body,text=self.nav_label('Рабочие операции требуют обновления: выполните workflow_dates_v131.sql.'),style='Warning.TLabel').pack(anchor='w',pady=8)
        cards=[]
        visible_items={key for _,items in self.nav_sections.values() for key,_,_ in items}
        for t,title,desc in [('orders','История заказов','Просмотр заказов и состава покупки.'),('product_request','Заявки покупателей','Ожидающие заявки, выдача товара или отмена.'),('supply','Поставки','Просмотр и приёмка партий на склад.'),('part','Каталог запчастей','Артикулы, производители и цены.'),('warehouse_placement','Складские остатки','Проверка наличия по ячейкам.')]:
            if 'table:'+t in visible_items:cards.append((title,desc,lambda t=t:self.table(t),False))
        if 'dashboard' in visible_items:cards.append(('Аналитика','Продажи, спрос, поставки и остатки на графиках.',self.analytics,False))
        self.render_cards([(self.nav_label(title),self.nav_label(desc),fn,primary)
                           for title,desc,fn,primary in cards])
    def render_cards(self,cards):
        shell=ttk.Frame(self.body);shell.pack(fill='both',expand=True)
        canvas=tk.Canvas(shell,bg=self.root.cget('bg'),highlightthickness=0);scroll=ttk.Scrollbar(shell,orient='vertical',command=canvas.yview);canvas.config(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True)
        grid=ttk.Frame(canvas);win=canvas.create_window(0,0,window=grid,anchor='nw');grid.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(win,width=e.width))
        nodes=[]
        if not cards:ttk.Label(grid,text=self.nav_label('Нет доступных действий для этой роли.'),style='Sub.TLabel').pack(anchor='w')
        for title,desc,fn,primary in cards:
            card=ttk.Frame(grid,style='Card.TFrame',padding=(19,17))
            label=ttk.Label(card,text=title,style='CardTitle.TLabel',justify='left');label.pack(anchor='w',fill='x')
            detail=None
            if desc:
                detail=ttk.Label(card,text=desc,style='CardMuted.TLabel',justify='left');detail.pack(anchor='w',fill='x',pady=(6,0))
            btn=ttk.Button(card,text=self.nav_label('Открыть  →'),style='Accent.TButton' if primary else 'TButton',command=fn,takefocus=True)
            btn.pack(anchor='w',pady=(14,0));btn.bind('<Return>',lambda e,b=btn:(b.invoke(),'break')[1])
            nodes.append((card,label,detail))
        def layout(e):
            canvas.itemconfigure(win,width=e.width)
            cols=max(1,min(4,e.width//250))
            for i in range(4):grid.columnconfigure(i,weight=1 if i<cols else 0,uniform='work' if i<cols else '')
            for i,(card,label,detail) in enumerate(nodes):
                card.grid(row=i//cols,column=i%cols,sticky='nsew',padx=5,pady=5)
                label.configure(wraplength=max(110,e.width//cols-48))
                if detail:detail.configure(wraplength=max(110,e.width//cols-48))
        canvas.bind('<Configure>',layout)
        bind_widgets=[canvas,grid]
        def descend(w):
            for child in w.winfo_children():
                bind_widgets.append(child);descend(child)
        descend(grid)
        def wheel(e):
            canvas.yview_scroll(-3 if getattr(e,'num',0)==4 or getattr(e,'delta',0)>0 else 3,'units');return 'break'
        for widget in bind_widgets:
            for seq in ('<MouseWheel>','<Button-4>','<Button-5>'):widget.bind(seq,wheel,add='+')
    def grid(self,parent,cols):
        box=ttk.Frame(parent);box.pack(fill='both',expand=True);tree=GridTree(box,columns=[str(i) for i in range(len(cols))],show='headings',selectmode='browse');ys=ttk.Scrollbar(box,orient='vertical',command=tree.yview);xs=ttk.Scrollbar(box,orient='horizontal',command=tree.xview);tree.configure(yscrollcommand=lambda *a:(ys.set(*a),tree.schedule_grid()),xscrollcommand=lambda *a:(xs.set(*a),tree.schedule_grid()));tree.grid(row=0,column=0,sticky='nsew');ys.grid(row=0,column=1,sticky='ns');xs.grid(row=1,column=0,sticky='ew');box.rowconfigure(0,weight=1);box.columnconfigure(0,weight=1)
        for i,c in enumerate(cols):
            numeric=any(x in c.lower() for x in ('цена','сумма','стоимость','кол-во','остаток','шт.'))
            key=c=='ID'
            wide=c in ('Деталь','Наименование','Название','Запчасть')
            tree.heading(str(i),text=c,command=lambda i=i:self.sort(tree,i))
            tree.column(str(i),width=65 if key else 260 if wide else max(110,min(260,len(c)*11+24)),
                        minwidth=55,stretch=not key,anchor='center' if key else 'e' if numeric else 'w')
        tree.base_headers=list(cols)
        tree.set_palette(self.colors)
        return tree
    def sort(self,tree,i):
        rev=getattr(tree,'sort_reverse',{}); desc=rev.get(i,False)
        def key(x):
            try:return (0,float(tree.set(x,str(i))))
            except ValueError:return (1,tree.set(x,str(i)).casefold())
        for k,x in enumerate(sorted(tree.get_children(),key=key,reverse=desc)):tree.move(x,'',k)
        rev[i]=not desc;tree.sort_reverse=rev
        for j,x in enumerate(tree.get_children()):tree.item(x,tags=('odd' if j%2 else 'even',))
        for j,c in enumerate(tree['columns']):tree.heading(c,text=tree.base_headers[j]+((' ▼' if desc else ' ▲') if j==i else ''))
    def table(self,t):
        for key,(_,items) in self.nav_sections.items():
            if any(item=='table:'+t for item,_,_ in items):
                self.select_nav(key);break
        self.t=t
        title,section,fs=TABLES[t]
        subtitle={
            'orders':'История заказов и управление статусами.',
            'product_request':'Заявки покупателей и выдача запчастей.',
            'supply':'История поставок и приёмка новых партий.',
            'order_item':'Позиции новых заказов создаются в корзине.',
            'request_item':'Позиции новых заявок создаются в форме заявки.',
        }.get(t,'Найдите нужную запись или выберите действие.')
        self.reset(title,subtitle,section)
        toolbar=ttk.Frame(self.body,style='Card.TFrame',padding=(14,12))
        toolbar.pack(fill='x',pady=(0,12))
        tools=ttk.Frame(toolbar,style='CardInner.TFrame')
        tools.pack(fill='x',pady=(0,10))
        ttk.Label(tools,text='Поиск',style='Card.TLabel').pack(side='left',padx=(0,12))
        self.search=tk.StringVar()
        search_entry=input_hint(ttk.Entry(tools,textvariable=self.search,width=22),self.search,
                                'Начните вводить текст для поиска')
        search_entry.pack(side='left',fill='x',expand=True)
        ttk.Button(tools,text='Сбросить',command=lambda:self.search.set('')).pack(side='left',padx=(8,0))
        actions=ttk.Frame(toolbar,style='CardInner.TFrame')
        actions.pack(fill='x')
        for text,op,fn in [('Добавить','C',lambda:self.form()),('Изменить','U',lambda:self.form(True)),
                           ('Удалить','D',self.remove),('Обновить','R',self.refresh)]:
            allowed=self.db.allowed(t,op)
            if op=='C' and t in CREATE_OPERATIONS:
                allowed=allowed and self.ops.can(CREATE_OPERATIONS[t])
            style={'C':'Accent.TButton','D':'Danger.TButton'}.get(op,'TButton')
            ttk.Button(actions,text=text,command=fn,style=style,
                       state='normal' if allowed else 'disabled').pack(
                           side='right' if op=='C' else 'left',padx=(0,0 if op=='C' else 7))
        def shortcut(fn):
            def invoke(event):
                if self.root.grab_current() is None:fn();return 'break'
            return invoke
        for seq,fn in [('<Control-f>',search_entry.focus_set),('<Control-n>',lambda:self.form()),('<F2>',lambda:self.form(True)),('<F5>',self.refresh)]:self.root.bind(seq,shortcut(fn))
        if t in ('orders','product_request'):
            more=ttk.Frame(self.body);more.pack(fill='x',pady=(0,6));ttk.Button(more,text='Состав документа',command=self.detail).pack(side='left')
            if t=='orders' and self.ops.status_ready and self.ops.can('sale') and self.db.allowed('orders','U'):
                ttk.Button(more,text='Сменить статус',style='Accent.TButton',command=self.order_status).pack(side='left',padx=5)
            if t=='product_request' and self.ops.can('fulfill'):ttk.Button(more,text='Выдать по заявке',style='Accent.TButton',command=self.fulfill_selected).pack(side='left',padx=5)
            if t=='product_request' and self.ops.can('cancel'):ttk.Button(more,text='Отменить заявку',command=lambda:self.fulfill_selected(True)).pack(side='left')
        self.tree=self.grid(self.body,[f[1] for f in fs]);self.search.trace_add('write',lambda *_:self.fill());self.tree.bind('<Insert>',lambda e:self.form());self.tree.bind('<Return>',lambda e:self.form(True));self.tree.bind('<Delete>',lambda e:self.remove());self.tree.bind('<F5>',shortcut(self.refresh));self.tree.bind('<Double-Button-1>',lambda e:self.form(True) if self.tree.identify_region(e.x,e.y)=='cell' else None,add='+');self.refresh()
    def order_status(self):
        try:
            if self.t!='orders' or not self.db.allowed('orders','U') or not self.ops.can('sale'):raise PermissionError('Нет доступа')
            i=self.selected()
            if not self.ops.managed('orders',i):raise ValueError('Архивный заказ: используйте Изменить. Остатки не пересчитываются.')
            r=self.db.query('SELECT order_number,status FROM orders WHERE id=?',(i,))[1][0]
            choices={'В обработке':('Оплачен','Выполнен','Отменен'),'Оплачен':('Выполнен',)}.get(r[1],())
            if not choices:raise ValueError('Заказ уже закрыт. Изменение запрещено для сохранения истории. Возврат оформляется отдельно (пока не реализован).')
            w=tk.Toplevel(self.root);w.title('Смена статуса заказа');w.transient(self.root);w.grab_set();p=ttk.Frame(w,padding=20);p.pack(fill='both',expand=True)
            ttk.Label(p,text=r[0],style='Title.TLabel').pack(anchor='w');ttk.Label(p,text='Текущий статус: '+r[1]).pack(anchor='w',pady=5)
            v=tk.StringVar(value=choices[0]);ttk.Combobox(p,textvariable=v,values=choices,state='readonly',width=35).pack(fill='x')
            ttk.Label(p,text='Выполнен — списать товар. Оплачен — отметить оплату. Отменен — снять резерв. Оплаченный заказ нельзя отменить без возврата.',wraplength=390).pack(pady=10)
            def save():
                if not messagebox.askyesno('Подтверждение','Изменить статус на «'+v.get()+'»?',parent=w):return
                try:self.ops.change_status(i,v.get());w.destroy();self.refresh()
                except Exception as e:self.err(e,parent=w)
            ttk.Button(p,text='Сохранить',style='Accent.TButton',command=save).pack(side='left');ttk.Button(p,text='Закрыть',command=w.destroy).pack(side='right')
        except Exception as e:self.err(e)
    def detail(self):
        try:
            id=self.selected();t=self.t
            child,key=('order_item','id_order') if t=='orders' else ('request_item','id_request')
            if not self.db.allowed(child,'R'):raise PermissionError('Нет доступа')
            title='Состав заказа' if t=='orders' else 'Состав заявки'
            w=tk.Toplevel(self.root);w.title(title);w.geometry('800x420');p=ttk.Frame(w,padding=15);p.pack(fill='both',expand=True)
            ttk.Label(p,text=title+' • № '+str(id),style='Title.TLabel').pack(anchor='w')
            if t=='orders':q='SELECT p.article,p.name,i.quantity,i.sale_price,i.quantity*i.sale_price FROM order_item i JOIN part p ON p.id=i.id_part WHERE i.id_order=?';cols=['Артикул','Деталь','Количество','Цена','Сумма']
            else:q='SELECT p.article,p.name,i.quantity,p.retail_price,i.quantity*p.retail_price FROM request_item i JOIN part p ON p.id=i.id_part WHERE i.id_request=?';cols=['Артикул','Деталь','Количество','Текущая цена','Оценка суммы']
            tree=self.grid(p,cols);rows=self.db.query(q,(id,))[1]
            for j,r in enumerate(rows):tree.insert('','end',values=r,tags=('odd' if j%2 else 'even',))
            ttk.Label(p,text='Итого по позициям: '+str(sum(r[-1] for r in rows))+' ₽').pack(anchor='w',pady=8)
            if self.ops.ready and self.db.allowed('orders','R') and self.db.allowed('product_request','R'):
                rel='request_sale' if self.db.demo else 'app_meta.request_sale'
                if t=='product_request':linked=self.db.query(f'SELECT o.order_number FROM {rel} r JOIN orders o ON o.id=r.order_id WHERE r.request_id=?',(id,))[1];caption='Создан заказ: '
                else:linked=self.db.query(f'SELECT q.request_number FROM {rel} r JOIN product_request q ON q.id=r.request_id WHERE r.order_id=?',(id,))[1];caption='Исходная заявка: '
                if linked:ttk.Label(p,text=caption+linked[0][0],style='Sub.TLabel').pack(anchor='w')
        except Exception as e:self.err(e)
    def refresh(self):
        try:
            self.raw=self.db.rows(self.t);self.lookups={f[4]:self.db.lookup(f[4]) for f in TABLES[self.t][2] if f[4]};self.fill()
            if not getattr(self.tree,'_sized',False):
                tf=font.nametofont('TkDefaultFont')
                for j,f in enumerate(TABLES[self.t][2]):
                    c=str(j); vals=[str(self.tree.set(i,c)) for i in self.tree.get_children()[:500]]
                    need=max([tf.measure(f[1]+'  ▼')+24]+[tf.measure(v)+24 for v in vals])
                    self.tree.column(c,width=max(self.tree.column(c,'width'),min(420,need)))
                self.tree._sized=True
        except Exception as e:self.err(e)
    def fill(self):
        self.tree.delete(*self.tree.get_children());term=self.search.get().casefold();count=0
        for r in self.raw:
            v=[self.lookups.get(f[4],{}).get(x,f'ID {x} (нет справочника)') if f[4] and x is not None else '' if x is None else x for f,x in zip(TABLES[self.t][2],r)]
            if term in ' '.join(map(str,v)).casefold():self.tree.insert('','end',iid=str(r[0]),values=v,tags=('odd' if count%2 else 'even',));count+=1
        self.status.set(f'Показано записей: {count} из {len(self.raw)}')
    def selected(self):
        if not self.tree.selection():raise ValueError('Выберите запись')
        return int(self.tree.selection()[0])
    def form(self,edit=False):
        t=self.t;fs=TABLES[t][2][1:];op='U' if edit else 'C'
        if not self.db.allowed(t,op):return
        if not edit and t in CREATE_OPERATIONS:return self.operation(CREATE_OPERATIONS[t])
        try:id=self.selected() if edit else None;row=next(r[1:] for r in self.raw if r[0]==id) if edit else [None]*len(fs)
        except Exception as e:self.err(e);return
        if edit and t=='orders' and self.ops.status_ready and self.ops.managed(t,id):return self.order_status()
        if edit and self.ops.managed(t,id):return self.err(ValueError('Документ проведён через рабочую операцию. Для сохранения истории прямое изменение запрещено.'))
        if t in ('orders','product_request','supply','order_item','request_item') and not messagebox.askyesno('Служебное редактирование','Изменение старых документов вручную не пересчитывает склад и суммы. Продолжить только для исправления архивных данных?',parent=self.root):return
        win=tk.Toplevel(self.root);win.title(('Изменение' if edit else 'Добавление')+' • '+TABLES[t][0]);win.transient(self.root);win.grab_set();win.bind('<Escape>',lambda _e:win.destroy());panel=ttk.Frame(win,padding=20);panel.pack();vars=[];maps=[]
        for j,(f,old) in enumerate(zip(fs,row)):
            n,cap,k,opt,ref=f;v=tk.StringVar();vars.append(v);ttk.Label(panel,text=cap+('' if opt else ' *')).grid(row=j,column=0,sticky='w',pady=4);mp=None
            if ref:
                mp={f'{label} [{i}]':i for i,label in self.db.lookup(ref).items()};choices=list(mp);v.set(next((label for label,i in mp.items() if i==old),''));widget=ttk.Combobox(panel,textvariable=v,values=choices,state='readonly',width=44)
            else:
                choices=CHOICES.get(n+':'+t,CHOICES.get(n,[]));default=new_record_default(t,f);v.set(str(old) if old is not None else '' if edit else default);widget=ttk.Combobox(panel,textvariable=v,values=choices,width=44) if choices else ttk.Entry(panel,textvariable=v,width=47)
            if not edit:input_hint(widget,v,record_hint(f))
            maps.append(mp);widget.grid(row=j,column=1,padx=10,pady=4)
        def save():
            try:
                values=[mp.get(v.get()) if mp is not None else v.get() for v,mp in zip(vars,maps)]
                if t in ('order_item','request_item'):
                    parent='orders' if t=='order_item' else 'product_request';key='id_order' if t=='order_item' else 'id_request';pid=values[next(i for i,f in enumerate(fs) if f[0]==key)]
                    if self.ops.managed(parent,pid):raise ValueError('Нельзя менять позиции проведённого документа.')
                self.db.save(t,values,id);win.destroy();self.refresh()
            except Exception as e:self.err(e,'save',t,win)
        ttk.Button(panel,text='Сохранить',style='Accent.TButton',command=save).grid(row=len(fs),column=0,pady=12);ttk.Button(panel,text='Отмена',command=win.destroy).grid(row=len(fs),column=1,sticky='e');return win
    def remove(self):
        if not self.db.allowed(self.t,'D'):return
        try:
            id=self.selected()
            if self.ops.managed(self.t,id):raise ValueError('Документ проведён через рабочую операцию. Для сохранения истории удаление запрещено.')
            if self.t in ('orders','product_request','supply','order_item','request_item') and not messagebox.askyesno('Удаление архивного документа','Удаление старого документа вручную не изменяет остатки. Продолжить?',parent=self.root):return
            if messagebox.askyesno('Подтверждение',f'Удалить запись ID {id}?',parent=self.root):self.db.delete(self.t,id);self.refresh()
        except Exception as e:self.err(e,'delete',self.t)
    def dates(self,p):
        a=tk.StringVar(value='2022-01-01');b=tk.StringVar(value=date(max(2026,date.today().year),12,31).isoformat())
        for text,var in [('С',a),('По',b)]:ttk.Label(p,text=text).pack(side='left',padx=4);ttk.Entry(p,textvariable=var,width=12).pack(side='left')
        return a,b
    def period(self,a,b):
        x=date.fromisoformat(a.get());y=date.fromisoformat(b.get())
        if y<x:raise ValueError('Проверьте границы периода')
        return x.isoformat(),y.isoformat()
    def avail(self,deps):return all(self.db.allowed(t,'R') for t in deps.split())
    def documents(self,selected=None,manual_open=False):
        self.reset('Документы','Выберите готовый отчёт. Для его формирования не нужно знать SQL.')
        tabs=ttk.Notebook(self.body);tabs.pack(fill='both',expand=True)
        ready=ttk.Frame(tabs,padding=12);tabs.add(ready,text='Готовые документы')
        names=[n for n,(d,q) in REPORTS.items() if self.db.menu_allowed('doc:'+n) and self.avail(d) and not ('ЛР4, PostgreSQL' in n and (self.db.demo or self.db.role not in ('accountant','director')))]
        self.report=tk.StringVar(value=selected if selected in names else names[0] if names else '')
        bar=ttk.Frame(ready);bar.pack(fill='x',pady=(0,8));ttk.Label(bar,text='Отчёт:').pack(side='left',padx=(0,8));cb=ttk.Combobox(bar,textvariable=self.report,values=names,state='readonly');cb.pack(side='left',fill='x',expand=True)
        period=ttk.Frame(ready);period.pack(fill='x',pady=(0,8));a,b=self.dates(period)
        hint=tk.StringVar();ttk.Label(period,textvariable=hint,style='Sub.TLabel').pack(side='left',padx=10)
        results={False:([],[]),True:([],[])};hosts={};self.result_data=([],[])
        def export(manual,excel):
            self.result_data=results[manual]
            if not self.result_data[0]:return self.err(ValueError('Сначала сформируйте отчёт или выполните запрос.'))
            (self.xlsx_export if excel else self.csv_export)()
        def actions(parent,manual=False):
            row=ttk.Frame(parent);row.pack(fill='x',pady=(0,10));ttk.Button(row,text='Выполнить SELECT' if manual else 'Сформировать отчёт',style='Accent.TButton',command=lambda:run(manual)).pack(side='left')
            ttk.Button(row,text='Экспорт CSV',command=lambda:export(manual,False)).pack(side='left',padx=6);ttk.Button(row,text='Экспорт Excel',command=lambda:export(manual,True)).pack(side='left')
        actions(ready);hosts[False]=ttk.Frame(ready);hosts[False].pack(fill='both',expand=True);self.result=hosts[False]
        if self.db.role=='director':
            manual=ttk.Frame(tabs,padding=12);tabs.add(manual,text='Ручной SQL')
            ttk.Label(manual,text='Один SELECT-запрос. Изменение данных запрещено.',style='Sub.TLabel').pack(anchor='w',pady=(0,7))
            self.sql=tk.Text(manual,height=6,wrap='word',font=('DejaVu Sans Mono',10),relief='flat',highlightthickness=1)
            style_text(self.sql,self.colors);self.sql.pack(fill='x',pady=(0,10));self.sql.insert('1.0','SELECT * FROM part LIMIT 20;')
            actions(manual,True);hosts[True]=ttk.Frame(manual);hosts[True].pack(fill='both',expand=True)
        def clear_result(manual):
            results[manual]=([],[]);self.result_data=([],[])
            for w in hosts[manual].winfo_children():w.destroy()
        def run(manual=False):
            if manual and self.db.role!='director':return self.err(PermissionError('Нет доступа'))
            clear_result(manual)
            try:
                if manual:cols,rows=self.db.manual(self.sql.get('1.0','end'))
                else:
                    if self.report.get() not in REPORTS:raise ValueError('Выберите доступный отчёт')
                    deps,q=REPORTS[self.report.get()]
                    if not self.db.menu_allowed('doc:'+self.report.get()) or not self.avail(deps):raise PermissionError('Нет доступа')
                    cols,rows=self.db.query(q,self.period(a,b) if '?' in q else ())
                tree=self.grid(hosts[manual],cols)
                for j,r in enumerate(rows):tree.insert('','end',values=r,tags=('odd' if j%2 else 'even',))
                results[manual]=(cols,rows);self.result_data=cols,rows;self.status.set(f'Результат: {len(rows)} записей')
            except Exception as e:self.err(e,'sql')
        def choose(*_):
            clear_result(False);q=REPORTS.get(self.report.get(),('',''))[1];hint.set('Период учитывается' if '?' in q else 'Отчёт не зависит от периода')
            ttk.Label(hosts[False],text='Нажмите «Сформировать отчёт».',style='Sub.TLabel').pack(anchor='w',pady=12)
        self.report.trace_add('write',choose);a.trace_add('write',choose);b.trace_add('write',choose);choose()
        if names:run()
        def tab_status(_=None):
            manual=tabs.index(tabs.select())==1
            self.result_data=results[manual]
            self.status.set(f'Результат: {len(self.result_data[1])} записей' if self.result_data[0] else 'Сформируйте отчёт или выполните SELECT')
        tabs.bind('<<NotebookTabChanged>>',tab_status)
        self.run_report=run
        if manual_open and self.db.role=='director':tabs.select(1);tab_status()
    def csv_export(self):
        cols,rows=self.result_data
        if not cols:return
        p=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv')])
        if p:
            with open(p,'w',newline='',encoding='utf-8-sig') as f:w=csv.writer(f,delimiter=';');w.writerow(cols);w.writerows(rows)
            self.status.set('CSV сохранен')
    def xlsx_export(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter
            cols,rows=self.result_data
            if not cols:return
            p=filedialog.asksaveasfilename(defaultextension='.xlsx',filetypes=[('Excel','*.xlsx')])
            if not p:return
            wb=Workbook();ws=wb.active;ws.title='Отчет';ws.append(cols)
            for r in rows:
                ws.append(list(r))
                for cell in ws[ws.max_row]:
                    if cell.data_type=='f':cell.data_type='s'
            for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='176B87');cell.alignment=Alignment(vertical='center',wrap_text=True)
            ws.row_dimensions[1].height=30
            for j,column in enumerate(ws.columns,1):
                ws.column_dimensions[get_column_letter(j)].width=min(55,max(13,max(len(str(c.value or '')) for c in column)+3))
                for c in column[1:]:
                    if c.row%2==0:c.fill=PatternFill('solid',fgColor='F0F5FA')
                    if isinstance(c.value,str):c.alignment=Alignment(wrap_text=True,vertical='top')
            ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions;wb.save(p);self.status.set('Excel сохранен')
        except Exception as e:self.err(e)
    def analytics(self):
        if not self.db.menu_allowed('dashboard'):return
        self.reset('Аналитика','Реализация по позициям выполненных заказов. Остатки — на текущий момент.')
        bar=ttk.Frame(self.body);bar.pack(fill='x');a,b=self.dates(bar)
        auto=tk.BooleanVar(value=False)
        ttk.Checkbutton(bar,text='Автообновление 15 с',variable=auto).pack(side='left',padx=10)
        ttk.Button(bar,text='Обновить',style='Accent.TButton',command=lambda:draw()).pack(side='left')
        ttk.Button(bar,text='PNG / PDF',command=lambda:export()).pack(side='left',padx=8)
        controls=ttk.Frame(self.body);controls.pack(fill='x',pady=(8,4))
        chartbar=ttk.Frame(self.body);chartbar.pack(fill='x',pady=(0,6))
        ttk.Label(chartbar,text='График:').pack(side='left');choice=tk.StringVar(value='Все графики');options=['Все графики']+[n for n,(deps,q,k) in CHARTS.items() if self.avail(deps)]
        selector=ttk.Combobox(chartbar,values=options,textvariable=choice,state='readonly',width=40);selector.pack(side='left',padx=8);selector.bind('<<ComboboxSelected>>',lambda e:draw())
        area=ttk.Frame(self.body);area.pack(fill='both',expand=True)
        view=tk.Canvas(area,background=self.colors.page,highlightthickness=0,cursor='hand2')
        vs=ttk.Scrollbar(area,orient='vertical',command=view.yview)
        hs=ttk.Scrollbar(area,orient='horizontal',command=view.xview)
        view.configure(xscrollcommand=hs.set,yscrollcommand=vs.set)
        view.grid(row=0,column=0,sticky='nsew');vs.grid(row=0,column=1,sticky='ns');hs.grid(row=1,column=0,sticky='ew')
        area.rowconfigure(0,weight=1);area.columnconfigure(0,weight=1)
        # Render the complete figure, then scale the rendered dashboard, not its axes.
        fig=Figure(figsize=(15,14),dpi=160)
        renderer=FigureCanvasAgg(fig);self.fig=fig
        base_w,base_h=1500,1400
        scale=1.0;fit_mode='width';original=None;photo=None
        picture=view.create_image(0,0,anchor='nw')
        percent=tk.StringVar(value='100%')
        def show_image(center=None):
            nonlocal photo
            if original is None:return
            w,h=round(base_w*scale),round(base_h*scale)
            photo=ImageTk.PhotoImage(original.resize((w,h),Image.Resampling.LANCZOS),master=view)
            view.itemconfigure(picture,image=photo)
            view.configure(scrollregion=(0,0,w,h))
            percent.set(f'{scale:.0%}')
            if center is not None:
                cx,cy=center
                view.xview_moveto(max(0,min(1,cx-view.winfo_width()/(2*w))))
                view.yview_moveto(max(0,min(1,cy-view.winfo_height()/(2*h))))
        def fit(_event=None,mode='all'):
            nonlocal scale,fit_mode
            fit_mode=mode
            scale=max(.05,min(view.winfo_width()/base_w,view.winfo_height()/base_h,1.0) if mode=='all' else min(view.winfo_width()/base_w,1.0))
            show_image();view.xview_moveto(0);view.yview_moveto(0)
        def zoom(factor=None,absolute=None):
            nonlocal scale,fit_mode
            old_w,old_h=base_w*scale,base_h*scale
            center=((view.canvasx(0)+view.winfo_width()/2)/old_w,(view.canvasy(0)+view.winfo_height()/2)/old_h)
            fit_mode=False
            scale=max(.20,min(2.5,absolute if absolute is not None else scale*factor))
            show_image(center)
        def wheel(event):
            up=getattr(event,'num',0)==4 or getattr(event,'delta',0)>0
            if event.state & 0x4:zoom(1.2 if up else 1/1.2)
            elif event.state & 0x1:view.xview_scroll(-3 if up else 3,'units')
            else:view.yview_scroll(-3 if up else 3,'units')
            return 'break'
        ttk.Button(controls,text='−',width=4,command=lambda:zoom(1/1.2)).pack(side='left')
        ttk.Label(controls,textvariable=percent,width=7,anchor='center').pack(side='left')
        ttk.Button(controls,text='+',width=4,command=lambda:zoom(1.2)).pack(side='left')
        ttk.Button(controls,text='100%',command=lambda:zoom(absolute=1)).pack(side='left',padx=4)
        ttk.Button(controls,text='По ширине',command=lambda:fit(mode='width')).pack(side='left',padx=3)
        ttk.Button(controls,text='Вписать в окно',command=fit).pack(side='left')
        ttk.Label(chartbar,text='Ctrl + колесо — масштаб • мышь — перемещение',style='Sub.TLabel').pack(side='left',padx=4)
        view.bind('<ButtonPress-1>',lambda e:view.scan_mark(e.x,e.y))
        view.bind('<B1-Motion>',lambda e:view.scan_dragto(e.x,e.y,gain=1))
        for seq in ('<MouseWheel>','<Button-4>','<Button-5>'):view.bind(seq,wheel)
        view.bind('<Configure>',lambda e:fit(mode=fit_mode) if fit_mode and original is not None else None)
        def draw():
            nonlocal original,base_w,base_h,scale,fit_mode
            if self.timer:self.root.after_cancel(self.timer);self.timer=None
            try:
                period=self.period(a,b);available=[(n,q,k) for n,(deps,q,k) in CHARTS.items() if self.avail(deps) and (choice.get()=='Все графики' or choice.get()==n)]
                data=[(n,k,self.db.query(q,period if '?' in q else ())[1]) for n,q,k in available]
                focus=len(data)==1;new_w,new_h=(1250,780) if focus else (1500, max(620,140+420*((len(data)+1)//2)))
                if (new_w,new_h)!=(base_w,base_h):fit_mode='all' if focus else 'width'
                base_w,base_h=new_w,new_h;fig.set_size_inches(base_w/100,base_h/100)
                render(fig,data,period,focus,palette=self.colors);renderer.draw();original=Image.frombytes('RGBA',renderer.get_width_height(),bytes(renderer.buffer_rgba()))
                if fit_mode:fit(mode=fit_mode)
                else:show_image()
                self.status.set('Данные обновлены • '+str(len(available))+' графиков')
            except Exception as e:self.err(e,'analytics');return
            if auto.get():self.timer=self.root.after(15000,draw)
        def export():
            try:
                if original is None:return
                p=filedialog.asksaveasfilename(defaultextension='.png',filetypes=[('PNG','*.png'),('PDF','*.pdf')])
                if p:fig.savefig(p,dpi=180);self.status.set('Графики сохранены')
            except Exception as e:self.err(e)
        self.redraw_chart=draw
        auto.trace_add('write',lambda *_:draw());draw()
    def settings(self):
        return show_preferences(self.root,self.preferences,self.apply_preferences)
    def apply_preferences(self,preferences):
        nav_changed=preferences['navigation']!=self.preferences['navigation']
        palette_changed=preferences['palette']!=self.preferences['palette']
        self.preferences=preferences
        self.colors=palette_for(preferences)
        apply_theme(self.root,preferences)
        if nav_changed:self.render_navigation()
        else:self.nav.after_idle(self.fit_navigation)
        def recolor(widget):
            for child in widget.winfo_children():
                if isinstance(child,GridTree):child.set_palette(self.colors)
                else:
                    if isinstance(child,tk.Canvas):child.configure(bg=self.colors.page)
                    recolor(child)
        recolor(self.body)
        sql=getattr(self,'sql',None)
        if sql is not None and sql.winfo_exists():style_text(sql,self.colors)
        guide=getattr(self.root,'_autoparts_guide',None)
        if guide is not None and guide.winfo_exists():guide.set_palette(self.colors)
        if palette_changed and self.redraw_chart:
            redraw=self.redraw_chart
            self.root.after_idle(lambda: redraw() if self.redraw_chart is redraw else None)

    def password(self):
        old=simpledialog.askstring('Смена пароля','Старый пароль',show='*',parent=self.root)
        if old is None:return
        new=simpledialog.askstring('Смена пароля','Новый пароль (минимум 10 символов)',show='*',parent=self.root)
        if new is None:return
        confirm=simpledialog.askstring('Смена пароля','Повторите пароль',show='*',parent=self.root)
        if confirm!=new:self.err(ValueError('Пароли не совпадают'));return
        try:self.db.password(old,new);messagebox.showinfo('Пароль','Пароль изменен',parent=self.root)
        except Exception as e:self.err(e,'password')
    def help(self):
        from guide_ui import open_guide
        open_guide(self.root, BASE)
    def logout(self):self.db.close();self.db=None;self.login_screen()
    def close(self):
        if self.db:self.db.close()
        self.root.destroy()
if __name__=='__main__':
    load_japanese_font()
    root=tk.Tk();app=App(root);root.mainloop()
