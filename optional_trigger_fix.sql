-- OPTIONAL: run only on backup/test DB after reviewing actual schema with teacher.
-- Keeps the lab4 single-cell (+30 if below 10) educational rule, adds UPDATE,
-- serializes stock change with FOR UPDATE and prevents a negative balance.
-- The function must be owned by a trusted dedicated owner (not an app login).
BEGIN;
CREATE OR REPLACE FUNCTION public.gui_adjust_stock(p_part integer, p_delta integer)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog, pg_temp AS $$
DECLARE v_id integer; v_qty integer;
BEGIN
 IF p_delta=0 THEN RETURN; END IF;
 SELECT id, quantity INTO v_id,v_qty FROM public.warehouse_placement
 WHERE id_part=p_part ORDER BY id LIMIT 1 FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Не найдено складское размещение детали %',p_part; END IF;
 v_qty := v_qty+p_delta;
 IF p_delta<0 AND v_qty<10 THEN v_qty := v_qty+30; END IF;
 IF v_qty<0 THEN RAISE EXCEPTION 'Недостаточный остаток детали %',p_part; END IF;
 UPDATE public.warehouse_placement SET quantity=v_qty WHERE id=v_id;
END $$;
REVOKE ALL ON FUNCTION public.gui_adjust_stock(integer,integer) FROM PUBLIC;
CREATE OR REPLACE FUNCTION public.lab4_auto_replenish_part_trigger()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  PERFORM public.gui_adjust_stock(NEW.id_part,-NEW.quantity);
 ELSIF TG_OP='DELETE' THEN
  PERFORM public.gui_adjust_stock(OLD.id_part,OLD.quantity);
 ELSIF TG_OP='UPDATE' THEN
  IF OLD.id_part=NEW.id_part THEN
   PERFORM public.gui_adjust_stock(NEW.id_part,OLD.quantity-NEW.quantity);
  ELSE
   PERFORM public.gui_adjust_stock(OLD.id_part,OLD.quantity);
   PERFORM public.gui_adjust_stock(NEW.id_part,-NEW.quantity);
  END IF;
 END IF;
 RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION public.lab4_auto_replenish_part_trigger() FROM PUBLIC;
DROP TRIGGER IF EXISTS trg_lab4_auto_replenish_part ON public.order_item;
CREATE TRIGGER trg_lab4_auto_replenish_part AFTER INSERT OR UPDATE OR DELETE ON public.order_item
FOR EACH ROW EXECUTE FUNCTION public.lab4_auto_replenish_part_trigger();
-- Archive a removed detail through the existing lab4 function. Restricted to triggers.
ALTER FUNCTION public.lab4_delete_part_trigger() SECURITY DEFINER;
ALTER FUNCTION public.lab4_delete_part_trigger() SET search_path = pg_catalog, pg_temp;
REVOKE ALL ON FUNCTION public.lab4_delete_part_trigger() FROM PUBLIC;
DROP TRIGGER IF EXISTS trg_lab4_delete_part ON public.part;
CREATE TRIGGER trg_lab4_delete_part BEFORE DELETE ON public.part
FOR EACH ROW EXECUTE FUNCTION public.lab4_delete_part_trigger();
COMMIT;
-- Not tested against actual PostgreSQL. Requires the same trusted owner for both functions,
-- no CREATE in public for untrusted roles, and independent tests on copied data.
