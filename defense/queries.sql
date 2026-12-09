-- PostgreSQL, только чтение. Каждый SELECT можно запускать отдельно.

-- 1. Детали с кириллической «о» ИЛИ «б» в названии, неважно в каком регистре.
SELECT p.*
FROM public.part AS p
WHERE p.name ILIKE '%о%' OR p.name ILIKE '%б%'
ORDER BY p.name, p.id;

-- 2а. Средняя розничная (и для сравнения закупочная) цена по каталогу.
SELECT ROUND(AVG(retail_price), 2) AS avg_retail_price,
       ROUND(AVG(purchase_price), 2) AS avg_purchase_price
FROM public.part;

-- 2б. Детали по количеству отдельных заказов, включая детали без заказов.
SELECT p.id, p.article, p.name,
       COUNT(DISTINCT oi.id_order) AS order_count
FROM public.part AS p
LEFT JOIN public.order_item AS oi ON oi.id_part = p.id
GROUP BY p.id, p.article, p.name
ORDER BY order_count DESC, p.name, p.id;

-- 2в. Детали по количеству строк поставок, включая детали без поставок.
SELECT p.id, p.article, p.name, COUNT(s.id) AS supply_count
FROM public.part AS p
LEFT JOIN public.supply AS s ON s.id_part = p.id
GROUP BY p.id, p.article, p.name
ORDER BY supply_count DESC, p.name, p.id;

-- 3. ФИО сотрудников женского пола. Отчество может отсутствовать.
SELECT CONCAT_WS(' ', surname, first_name, patronymic) AS full_name
FROM public.worker
WHERE gender = 'Ж'
ORDER BY surname, first_name, patronymic, id;
