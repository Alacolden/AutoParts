-- ВЫПОЛНЯТЬ ТОЛЬКО ПОСЛЕ РЕЗЕРВНОГО КОПИРОВАНИЯ И ПРОВЕРКИ СХЕМЫ.
-- От имени владельца объектов в существующей БД autoparts_db.
-- Не меняет строки предметных таблиц и не восстанавливает DELETE для client_manager.
BEGIN;
GRANT SELECT (id, surname, first_name) ON public.worker TO procurement_manager, client_manager;
GRANT SELECT (id, brand) ON public.manufacturer TO client_manager, accountant;
GRANT SELECT (id, cell_number) ON public.cell TO client_manager;
GRANT SELECT (id, name) ON public.supplier TO accountant;
GRANT SELECT (id, name) ON public.country, public.city, public.street TO accountant;
-- Доступ только к последовательностям тех таблиц, где разрешена вставка.
DO $$
DECLARE r record; seq text;
BEGIN
 FOR r IN SELECT * FROM (VALUES
 ('procurement_manager','supplier'),('procurement_manager','supply'),('procurement_manager','contract'),('procurement_manager','part'),('procurement_manager','manufacturer'),('procurement_manager','defect'),('procurement_manager','warehouse_placement'),
 ('client_manager','customer'),('client_manager','product_request'),('client_manager','request_item'),('client_manager','orders'),('client_manager','order_item'),
 ('accountant','worker'),('accountant','employment_book_record'),('accountant','qualification'),('accountant','position'),('accountant','specialty'),('accountant','profession'),('accountant','workplace'),('accountant','structural_division')) v(role_name,table_name)
 LOOP
  seq := pg_get_serial_sequence(format('public.%I',r.table_name),'id');
  IF seq IS NOT NULL THEN EXECUTE format('GRANT USAGE, SELECT ON SEQUENCE %s TO %I',seq,r.role_name); END IF;
 END LOOP;
END $$;
-- Функция ЛР4: право директора также нужно для отчета.
GRANT EXECUTE ON FUNCTION public.lab4_worker_work_days(integer) TO director;
COMMIT;
-- Триггер ЛР4 обновляет warehouse_placement от имени текущего пользователя.
-- У client_manager нет UPDATE этой таблицы. Не выдавайте ему полное UPDATE.
-- Перед использованием редактирования позиций заказа согласуйте корректировку триггера
-- (SECURITY DEFINER с минимальными правами и безопасным search_path, обработка UPDATE).
