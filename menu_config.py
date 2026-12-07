"""Menu catalog and CRUD policy, persisted in the database."""
from model import TABLES, ROLES, rights
from reports import REPORTS, CHARTS

def catalog():
    rows=[]; grants=[]
    def add(key,parent,title,module,action,order,perms):
        rows.append((key,parent,title,module,action,order))
        for role,ops in perms.items():
            if ops:grants.append((role,key,*[int(x in ops) for x in 'RCUD']))
    all_read={r:'R' for r in ROLES}
    groups=['Справочники','Закупки','Продажи','Склад','Кадры','Журналы']
    for i,g in enumerate(groups):
        parent='group:'+str(i); add(parent,None,g,None,None,i,all_read)
        for j,(t,(title,group,_)) in enumerate(TABLES.items()):
            if group==g:add('table:'+t,parent,title,'app','table',j,{r:rights(r,t) for r in ROLES})
    for i,(key,title,items) in enumerate([
        ('documents','Документы',[('doc:'+n,n,'documents', {r:'R' for r in ROLES if all('R' in rights(r,t) for t in deps.split()) and ('PostgreSQL' not in n or r in ('director','accountant'))}) for n,(deps,q) in REPORTS.items()]),
        ('analytics','Аналитика',[('dashboard','Дашборд','analytics',{r:'R' for r in ROLES if any(all('R' in rights(r,t) for t in deps.split()) for deps,q,k in CHARTS.values())})]),
        ('misc','Разное',[('settings','Настройка','settings',all_read),('password','Сменить пароль','password',all_read)]),
        ('help','Справка',[('guide','Руководство пользователя','help',all_read),('about','О программе','about',all_read)])],len(groups)):
        add(key,None,title,None,None,i,all_read)
        for j,(k,n,action,perms) in enumerate(items):add(k,key,n,'app',action,j,perms)
    return rows,grants
