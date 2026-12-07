import sqlite3, hashlib, secrets, hmac, logging, re
from pathlib import Path
from model import *
from menu_config import catalog
BASE=Path(__file__).parent
logging.basicConfig(filename=BASE/'actions.log',level=logging.INFO,format='%(asctime)s %(message)s')
def digest(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),s,600000)
def create_demo(path):
    c=sqlite3.connect(path);c.execute('PRAGMA foreign_keys=ON')
    if c.execute("SELECT name FROM sqlite_master WHERE name='demo_users'").fetchone():
        if not c.execute("SELECT name FROM sqlite_master WHERE name='app_menu'").fetchone():
            c.close();raise ValueError('Старая демобаза: переименуйте demo.sqlite3 и запустите снова')
        return c
    for t,(_,_,fields) in TABLES.items():
        cols=['id INTEGER PRIMARY KEY AUTOINCREMENT']
        for n,_,kind,opt,ref in fields[1:]:
            typ={'int':'INTEGER','money':'NUMERIC'}.get(kind,'TEXT'); col=f'"{n}" {typ}'+('' if opt else ' NOT NULL')
            if ref:col+=f' REFERENCES "{ref}"(id)'
            if n in ('article','order_number','request_number','contract_number','cell_number','brand') or (n=='name' and len(fields)==2):col+=' UNIQUE'
            if n=='quantity':col+=' CHECK(quantity >= 0)' if t=='warehouse_placement' else ' CHECK(quantity > 0)'
            cols.append(col)
        pairs={'order_item':'id_order,id_part','request_item':'id_request,id_part','warehouse_placement':'id_cell,id_part'}
        if t in pairs:cols.append('UNIQUE('+pairs[t]+')')
        if t=='contract':cols.append('CHECK(end_date >= start_date)')
        c.execute(f'CREATE TABLE "{t}" ({", ".join(cols)})')
    c.executescript((BASE/'seed.sql').read_text())
    c.execute('CREATE TABLE demo_users (login TEXT PRIMARY KEY, salt BLOB, hash BLOB)')
    for login in USERS:
        s=secrets.token_bytes(16);c.execute('INSERT INTO demo_users VALUES (?,?,?)',(login,s,digest('Demo2026!',s)))
    c.execute('CREATE TABLE app_menu (menu_key TEXT PRIMARY KEY,parent_key TEXT REFERENCES app_menu(menu_key),title TEXT NOT NULL,module_name TEXT,action_name TEXT,sort_order INTEGER NOT NULL)')
    c.execute('CREATE TABLE app_role_menu (role_name TEXT,menu_key TEXT REFERENCES app_menu(menu_key),r INTEGER,w INTEGER,e INTEGER,d INTEGER,PRIMARY KEY(role_name,menu_key))')
    rows,grants=catalog();c.executemany('INSERT INTO app_menu VALUES (?,?,?,?,?,?)',rows);c.executemany('INSERT INTO app_role_menu VALUES (?,?,?,?,?,?)',grants)
    c.commit();return c
class DB:
    def __init__(self,demo,host,port,database,login,password,path=None):
        self.demo=demo;self.login=login;self.config=(host,port,database);self.path=path or BASE/'demo.sqlite3'
        if not login or not password:raise ValueError('Введите логин и пароль')
        if demo:
            self.c=create_demo(self.path)
            r=self.c.execute('SELECT salt,hash FROM demo_users WHERE login=?',(login,)).fetchone()
            if not r or not hmac.compare_digest(digest(password,r[0]),r[1]):self.c.close();raise ValueError('Неверный логин или пароль')
            self.role=USERS[login]
        else:
            import psycopg
            self.c=psycopg.connect(host=host,port=port,dbname=database,user=login,password=password,connect_timeout=5,options='-c search_path=public -c statement_timeout=15000')
            try:
                self.c.autocommit=True
                if not self.c.pgconn.used_password:raise ValueError("Сервер не проверил пароль. Настройте pg_hba.conf на scram-sha-256")
                if self.query('SELECT rolsuper FROM pg_roles WHERE rolname=current_user')[1][0][0]:raise ValueError('Вход суперпользователя через GUI отключен')
                roles=[r for r in ROLES if self.query("SELECT CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname=?) THEN pg_has_role(current_user, ?, 'USAGE') ELSE false END",(r,r))[1][0][0]]
                if len(roles)!=1:raise ValueError('Назначьте ровно одну функциональную роль из ЛР5')
                self.role=roles[0]
                self.query('SELECT menu_key FROM app_meta.my_menu LIMIT 1')
            except Exception:self.c.close();raise
        logging.info('login %s role=%s demo=%s',login,self.role,demo)
    def query(self,q,args=()):
        cur=self.c.cursor()
        try:
            if args:cur.execute(q if self.demo else q.replace('?','%s'),args)
            else:cur.execute(q)
            if cur.description:return [x[0] for x in cur.description],cur.fetchall()
            if self.demo:self.c.commit()
            return [],[]
        except Exception:
            if self.demo:self.c.rollback()
            raise
        finally:cur.close()
    def menu_rows(self):
        if self.demo:return self.query('SELECT m.menu_key,m.parent_key,m.title,m.module_name,m.action_name,m.sort_order,p.r,p.w,p.e,p.d FROM app_menu m JOIN app_role_menu p ON p.menu_key=m.menu_key WHERE p.role_name=? ORDER BY m.sort_order,m.menu_key',(self.role,))[1]
        return self.query('SELECT menu_key,parent_key,title,module_name,action_name,sort_order,r,w,e,d FROM app_meta.my_menu ORDER BY sort_order,menu_key')[1]
    def menu_allowed(self,key):return any(r[0]==key and r[6] for r in self.menu_rows())
    def allowed(self,t,op):
        if op not in rights(self.role,t):return False
        entry=next((r for r in self.menu_rows() if r[0]=='table:'+t),None)
        if not entry or not entry[{'R':6,'C':7,'U':8,'D':9}[op]]:return False
        if self.demo:return True
        return bool(self.query('SELECT has_table_privilege(current_user, ?, ?)',('public.'+t,{'C':'INSERT','R':'SELECT','U':'UPDATE','D':'DELETE'}[op]))[1][0][0])
    def lookup(self,t):
        try:return dict(self.query(f'SELECT id, {LABELS.get(t,"name")} FROM "{t}" ORDER BY 2')[1])
        except Exception:return {}
    def rows(self,t):
        if not self.allowed(t,'R'):raise PermissionError('Нет доступа')
        fs=TABLES[t][2];return self.query('SELECT '+','.join('"'+f[0]+'"' for f in fs)+f' FROM "{t}" ORDER BY id')[1]
    def save(self,t,values,id=None):
        op='C' if id is None else 'U'
        if not self.allowed(t,op):raise PermissionError('Нет доступа')
        fs=TABLES[t][2][1:];vals=[0 if t=='warehouse_placement' and f[0]=='quantity' and str(v).strip()=='0' else validate(f,v) for f,v in zip(fs,values)]; d=dict(zip([f[0] for f in fs],vals))
        if t=='part' and Decimal(d['retail_price'])<Decimal(d['purchase_price']):raise ValueError('Розничная цена ниже закупочной')
        if t=='contract' and d['end_date']<d['start_date']:raise ValueError('Дата окончания раньше начала')
        names=[f[0] for f in fs]
        if id is None:q=f'INSERT INTO "{t}" ('+','.join('"'+n+'"' for n in names)+') VALUES ('+','.join('?' for _ in names)+')'
        else:q=f'UPDATE "{t}" SET '+','.join('"'+n+'"=?' for n in names)+' WHERE id=?';vals.append(id)
        self.query(q,vals);logging.info('%s %s %s',self.login,op,t)
    def delete(self,t,id):
        if not self.allowed(t,'D'):raise PermissionError('Нет доступа')
        self.query(f'DELETE FROM "{t}" WHERE id=?',(id,));logging.info('%s delete %s id=%s',self.login,t,id)
    def manual(self,q):
        if self.role!='director':raise PermissionError('Ручной SQL доступен директору')
        q=q.strip().rstrip(';').strip()
        if not re.match(r'^SELECT\b',q,re.I) or ';' in q or re.search(r'\b(demo_users|pg_authid|pg_shadow|pg_read_file|pg_ls_dir|pg_sleep|dblink|lo_import|lo_export)\b',q,re.I):raise ValueError('Разрешен один SELECT без служебных таблиц')
        if self.demo:
            self.c.set_authorizer(lambda a,b,c,d,e: sqlite3.SQLITE_DENY if (a not in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION) or (a==sqlite3.SQLITE_READ and b not in TABLES)) else sqlite3.SQLITE_OK)
            try:return self.query(q)
            finally:self.c.set_authorizer(None)
        with self.c.transaction():
            self.c.execute('SET TRANSACTION READ ONLY');return self.query(q)
    def password(self,old,new):
        if len(new)<10:raise ValueError('Минимум 10 символов')
        check=DB(self.demo,*self.config,self.login,old,self.path);check.close()
        if self.demo:
            s=secrets.token_bytes(16);self.query('UPDATE demo_users SET salt=?,hash=? WHERE login=?',(s,digest(new,s),self.login))
        else:
            from psycopg import sql
            self.c.execute("SET password_encryption='scram-sha-256'")
            encrypted=self.c.pgconn.encrypt_password(new.encode(),self.login.encode()).decode()
            self.c.execute(sql.SQL('ALTER ROLE {} PASSWORD {}').format(sql.Identifier(self.login),sql.Literal(encrypted)))
        logging.info('password changed %s',self.login)
    def close(self):self.c.close()
