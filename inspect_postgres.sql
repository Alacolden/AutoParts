-- Только чтение: выполнить в DBeaver / psql на текущей БД.
SELECT current_database(), current_user, version();
SELECT table_name, column_name, data_type, udt_name, is_nullable, column_default
FROM information_schema.columns WHERE table_schema='public' ORDER BY table_name,ordinal_position;
SELECT conrelid::regclass AS table_name, conname, pg_get_constraintdef(oid) AS definition
FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2;
SELECT tgrelid::regclass, tgname, pg_get_triggerdef(oid) FROM pg_trigger
WHERE NOT tgisinternal AND tgrelid IN (SELECT oid FROM pg_class WHERE relnamespace='public'::regnamespace);
SELECT rolname, rolcanlogin, rolsuper FROM pg_roles WHERE rolname IN ('director','procurement_manager','client_manager','accountant','readonly','ivanov','sorokina','lebedeva','orlova','reader1','reader2');
