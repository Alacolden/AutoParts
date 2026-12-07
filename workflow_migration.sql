-- Run as postgres / trusted owner, on a backup/test copy FIRST. No historical rows changed.
BEGIN;
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname IN ('orders','order_item','product_request','request_item','supply','warehouse_placement','cell') AND NOT t.tgisinternal AND t.tgenabled<>'D' AND t.tgname<>'ap_workflow_guard') THEN
 RAISE EXCEPTION 'Обнаружены действующие триггеры операций. Проверьте их до установки, чтобы исключить двойное списание.';
 END IF;
END $$;
CREATE TABLE IF NOT EXISTS app_meta.workflow_record(kind text NOT NULL CHECK(kind IN ('orders','product_request','supply')), record_id integer NOT NULL, created_at timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(kind,record_id));
DO $$ BEGIN
 IF current_user<>pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='app_meta.workflow_record'::regclass)) THEN RAISE EXCEPTION 'Выполните миграцию от имени владельца workflow_record'; END IF;
END $$;
CREATE TABLE IF NOT EXISTS app_meta.request_sale(request_id integer PRIMARY KEY REFERENCES public.product_request(id), order_id integer UNIQUE NOT NULL REFERENCES public.orders(id));
REVOKE ALL ON app_meta.workflow_record,app_meta.request_sale FROM PUBLIC,director,client_manager,procurement_manager,accountant,readonly;
GRANT SELECT ON app_meta.workflow_record TO director,client_manager,procurement_manager,accountant,readonly;
GRANT SELECT ON app_meta.request_sale TO director,client_manager,accountant,readonly;
-- The new actions are stored alongside the original database-driven menu.
INSERT INTO app_meta.menu_item(menu_key,parent_key,title,module_name,action_name,sort_order) VALUES
 ('op:sale','group:2','Оформить продажу','workflow','operation',50),
 ('op:request','group:2','Создать заявку','workflow','operation',51),
 ('op:fulfill','group:2','Выдать по заявке','workflow','operation',52),
 ('op:cancel','group:2','Отменить заявку','workflow','operation',53),
 ('op:receipt','group:1','Принять поставку','workflow','operation',50)
 ON CONFLICT(menu_key) DO NOTHING;
INSERT INTO app_meta.role_menu(role_name,menu_key,r,w,e,d)
 SELECT role_name,menu_key,1,1,0,0 FROM (VALUES
 ('director','op:sale'),('director','op:request'),('director','op:fulfill'),('director','op:cancel'),('director','op:receipt'),
 ('client_manager','op:sale'),('client_manager','op:request'),('client_manager','op:fulfill'),('client_manager','op:cancel'),('procurement_manager','op:receipt')) AS x(role_name,menu_key)
 ON CONFLICT(role_name,menu_key) DO NOTHING;
-- Guard managed documents against generic CRUD (including moving a position into them).
CREATE OR REPLACE FUNCTION app_meta.ap_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
DECLARE k text; oldid integer; newid integer;
BEGIN
 IF current_user=pg_get_userbyid((SELECT relowner FROM pg_class WHERE oid='app_meta.workflow_record'::regclass)) THEN IF TG_OP='DELETE' THEN RETURN OLD; ELSE RETURN NEW; END IF; END IF;
 IF TG_TABLE_NAME='order_item' THEN k:='orders'; IF TG_OP<>'INSERT' THEN oldid:=OLD.id_order; END IF; IF TG_OP<>'DELETE' THEN newid:=NEW.id_order; END IF;
 ELSIF TG_TABLE_NAME='request_item' THEN k:='product_request'; IF TG_OP<>'INSERT' THEN oldid:=OLD.id_request; END IF; IF TG_OP<>'DELETE' THEN newid:=NEW.id_request; END IF;
 ELSE k:=TG_TABLE_NAME; IF TG_OP<>'INSERT' THEN oldid:=OLD.id; END IF; IF TG_OP<>'DELETE' THEN newid:=NEW.id; END IF; END IF;
 IF EXISTS(SELECT 1 FROM app_meta.workflow_record WHERE kind=k AND record_id IN(oldid,newid)) THEN RAISE EXCEPTION 'Документ проведён через рабочую операцию. Изменение напрямую запрещено.'; END IF;
 IF TG_OP='DELETE' THEN RETURN OLD; ELSE RETURN NEW; END IF;
END $$;
REVOKE ALL ON FUNCTION app_meta.ap_guard() FROM PUBLIC;
DO $$ DECLARE t text; BEGIN FOREACH t IN ARRAY ARRAY['orders','order_item','product_request','request_item','supply'] LOOP
 EXECUTE format('DROP TRIGGER IF EXISTS ap_workflow_guard ON public.%I',t);
 EXECUTE format('CREATE TRIGGER ap_workflow_guard BEFORE INSERT OR UPDATE OR DELETE ON public.%I FOR EACH ROW EXECUTE FUNCTION app_meta.ap_guard()',t);
END LOOP; END $$;
-- Check both stored menu rights and SQL permissions of the authenticated login.
CREATE OR REPLACE FUNCTION app_meta.ap_require(t text, op text) RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF NOT has_table_privilege(session_user,'public.'||t,op) OR NOT EXISTS (SELECT 1 FROM app_meta.role_menu p WHERE p.menu_key='table:'||t AND pg_has_role(session_user,p.role_name,'USAGE') AND CASE op WHEN 'SELECT' THEN p.r WHEN 'INSERT' THEN p.w WHEN 'UPDATE' THEN p.e ELSE p.d END=1) THEN RAISE EXCEPTION 'Нет права на рабочую операцию' USING ERRCODE='42501'; END IF;
END $$;
REVOKE ALL ON FUNCTION app_meta.ap_require(text,text) FROM PUBLIC;
-- Input lines: [{"part":1,"qty":2}], prices derived on server, no supplied totals.
CREATE OR REPLACE FUNCTION app_meta.ap_operation(p_action text,p_customer integer,p_worker integer,p_request integer,p_supplier integer,p_cell integer,p_lines jsonb,p_price numeric,p_delivery text) RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE rid integer; oid integer; total numeric; ln record; st record; remain integer; avail bigint; reserved bigint; req public.product_request%ROWTYPE; n integer; prefix text; num text; unitprice numeric;
BEGIN
 IF p_action IN ('sale','request','fulfill','cancel') THEN
  IF NOT (pg_has_role(session_user,'director','USAGE') OR pg_has_role(session_user,'client_manager','USAGE')) THEN RAISE EXCEPTION 'Нет права на продажи' USING ERRCODE='42501'; END IF;
 ELSIF p_action='receipt' THEN
  IF NOT (pg_has_role(session_user,'director','USAGE') OR pg_has_role(session_user,'procurement_manager','USAGE')) THEN RAISE EXCEPTION 'Нет права на приёмку' USING ERRCODE='42501'; END IF;
 ELSE RAISE EXCEPTION 'Неизвестная операция'; END IF;
 IF NOT EXISTS(SELECT 1 FROM app_meta.role_menu p WHERE p.menu_key='op:'||p_action AND p.r=1 AND p.w=1 AND pg_has_role(session_user,p.role_name,'USAGE')) THEN RAISE EXCEPTION 'Рабочая операция запрещена в меню' USING ERRCODE='42501'; END IF;
 -- Serialize working operations, and exclude concurrent manual stock/request changes.
 PERFORM pg_advisory_xact_lock(734281,13);
 LOCK TABLE public.product_request,public.request_item,public.warehouse_placement IN SHARE ROW EXCLUSIVE MODE;
 IF EXISTS (SELECT 1 FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid JOIN pg_namespace ns ON ns.oid=c.relnamespace WHERE ns.nspname='public' AND c.relname IN ('orders','order_item','product_request','request_item','supply','warehouse_placement','cell') AND NOT t.tgisinternal AND t.tgenabled<>'D' AND t.tgname<>'ap_workflow_guard') THEN RAISE EXCEPTION 'Обнаружен конфликтующий триггер. Операция отменена.'; END IF;
 IF p_action IN ('fulfill','cancel') THEN
  PERFORM app_meta.ap_require('product_request','UPDATE'); PERFORM app_meta.ap_require('request_item','SELECT');
  SELECT * INTO req FROM public.product_request WHERE id=p_request FOR UPDATE;
  IF NOT FOUND OR req.status NOT IN ('Новая','В ожидании поставки') THEN RAISE EXCEPTION 'Заявка уже закрыта или не найдена'; END IF;
  IF EXISTS(SELECT 1 FROM app_meta.request_sale WHERE request_id=p_request) THEN RAISE EXCEPTION 'Заказ по этой заявке уже создан'; END IF;
  IF p_action='cancel' THEN UPDATE public.product_request SET status='Отменена' WHERE id=p_request; INSERT INTO app_meta.workflow_record(kind,record_id) VALUES('product_request',p_request) ON CONFLICT DO NOTHING; RETURN p_request; END IF;
  p_customer:=req.id_customer;
  SELECT jsonb_agg(jsonb_build_object('part',id_part,'qty',quantity)) INTO p_lines FROM public.request_item WHERE id_request=p_request;
 END IF;
 IF p_lines IS NULL OR jsonb_typeof(p_lines)<>'array' OR jsonb_array_length(p_lines)=0 OR jsonb_array_length(p_lines)>200 THEN RAISE EXCEPTION 'Добавьте от 1 до 200 позиций'; END IF;
 IF EXISTS(SELECT 1 FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer) WHERE part IS NULL OR qty IS NULL OR qty<=0 OR qty>1000000) OR (SELECT count(DISTINCT part) FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer))<>jsonb_array_length(p_lines) THEN RAISE EXCEPTION 'Некорректные или повторяющиеся позиции'; END IF;
 PERFORM app_meta.ap_require('part','SELECT');
 -- Lock prices while calculating and recording documents.
 PERFORM id FROM public.part WHERE id IN(SELECT part FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer)) ORDER BY id FOR SHARE;
 SELECT count(*),sum(x.qty*p.retail_price) INTO n,total FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer) JOIN public.part p ON p.id=x.part;
 IF n<>jsonb_array_length(p_lines) THEN RAISE EXCEPTION 'Запчасть не найдена'; END IF;
 IF p_action='request' THEN
  PERFORM app_meta.ap_require('product_request','INSERT'); PERFORM app_meta.ap_require('request_item','INSERT'); PERFORM app_meta.ap_require('customer','SELECT');
  num:='ЗВ-'||to_char(clock_timestamp(),'YYYYMMDDHH24MISSUS')||'-'||pg_backend_pid();
  INSERT INTO public.product_request(request_number,request_date,total_amount,status,id_customer) VALUES(num,current_date,total,'В ожидании поставки',p_customer) RETURNING id INTO rid;
  INSERT INTO public.request_item(quantity,id_request,id_part) SELECT qty,rid,part FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer);
  INSERT INTO app_meta.workflow_record(kind,record_id) VALUES('product_request',rid); RETURN rid;
 ELSIF p_action='receipt' THEN
  PERFORM app_meta.ap_require('supply','INSERT'); PERFORM app_meta.ap_require('warehouse_placement','INSERT'); PERFORM app_meta.ap_require('warehouse_placement','UPDATE'); PERFORM app_meta.ap_require('supplier','SELECT'); PERFORM app_meta.ap_require('cell','SELECT');
  IF n<>1 OR p_price IS NULL OR p_price<=0 OR p_price<>round(p_price,2) OR nullif(trim(p_delivery),'') IS NULL THEN RAISE EXCEPTION 'Укажите одну деталь, цену и срок доставки'; END IF;
  SELECT part,qty INTO ln FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer);
  INSERT INTO public.supply(supply_date,purchase_price,quantity,total_amount,delivery_time,id_supplier,id_part) VALUES(current_date,p_price,ln.qty,p_price*ln.qty,p_delivery,p_supplier,ln.part) RETURNING id INTO rid;
  INSERT INTO public.warehouse_placement(quantity,id_cell,id_part) VALUES(ln.qty,p_cell,ln.part) ON CONFLICT(id_cell,id_part) DO UPDATE SET quantity=warehouse_placement.quantity+excluded.quantity;
  UPDATE public.cell SET status='занята' WHERE id=p_cell AND status='пуста';
  INSERT INTO app_meta.workflow_record(kind,record_id) VALUES('supply',rid); RETURN rid;
 END IF;
 PERFORM app_meta.ap_require('orders','INSERT'); PERFORM app_meta.ap_require('order_item','INSERT'); PERFORM app_meta.ap_require('customer','SELECT'); PERFORM app_meta.ap_require('warehouse_placement','SELECT');
 -- Pending requests have priority; fulfillment respects date and ID order for each part.
 FOR ln IN SELECT x.part,x.qty,p.name FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer) JOIN public.part p ON p.id=x.part ORDER BY x.part LOOP
  SELECT coalesce(sum(quantity),0) INTO avail FROM public.warehouse_placement WHERE id_part=ln.part;
  SELECT coalesce(sum(i.quantity),0) INTO reserved FROM public.request_item i JOIN public.product_request r ON r.id=i.id_request WHERE i.id_part=ln.part AND r.status IN ('Новая','В ожидании поставки') AND (p_action='sale' OR (r.request_date,r.id)<(req.request_date,req.id));
  IF avail-reserved<ln.qty THEN RAISE EXCEPTION 'Недостаточно свободного товара: %. Остаток %, для ожидающих заявок %, требуется %.',ln.name,avail,reserved,ln.qty; END IF;
 END LOOP;
 num:='ЗК-'||to_char(clock_timestamp(),'YYYYMMDDHH24MISSUS')||'-'||pg_backend_pid();
 INSERT INTO public.orders(order_number,order_date,total_cost,status,id_worker,id_customer) VALUES(num,current_date,total,'Выполнен',p_worker,p_customer) RETURNING id INTO oid;
 INSERT INTO public.order_item(quantity,sale_price,id_order,id_part) SELECT x.qty,p.retail_price,oid,p.id FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer) JOIN public.part p ON p.id=x.part;
 FOR ln IN SELECT part,qty FROM jsonb_to_recordset(p_lines) AS x(part integer,qty integer) ORDER BY part LOOP
  remain:=ln.qty;
  FOR st IN SELECT id,quantity,id_cell FROM public.warehouse_placement WHERE id_part=ln.part AND quantity>0 ORDER BY id FOR UPDATE LOOP
   EXIT WHEN remain=0;
   UPDATE public.warehouse_placement SET quantity=quantity-least(remain,st.quantity) WHERE id=st.id;
   remain:=remain-least(remain,st.quantity);
   UPDATE public.cell SET status='пуста' WHERE id=st.id_cell AND NOT EXISTS(SELECT 1 FROM public.warehouse_placement WHERE id_cell=st.id_cell AND quantity>0);
  END LOOP;
  IF remain<>0 THEN RAISE EXCEPTION 'Остаток изменился; повторите операцию'; END IF;
 END LOOP;
 INSERT INTO app_meta.workflow_record(kind,record_id) VALUES('orders',oid);
 IF p_action='fulfill' THEN UPDATE public.product_request SET status='Исполнена',total_amount=total WHERE id=p_request; INSERT INTO app_meta.workflow_record(kind,record_id) VALUES('product_request',p_request) ON CONFLICT DO NOTHING; INSERT INTO app_meta.request_sale VALUES(p_request,oid); END IF;
 RETURN oid;
END $$;
REVOKE ALL ON FUNCTION app_meta.ap_operation(text,integer,integer,integer,integer,integer,jsonb,numeric,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app_meta.ap_operation(text,integer,integer,integer,integer,integer,jsonb,numeric,text) TO director,client_manager,procurement_manager;
COMMIT;
