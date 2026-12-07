--
-- PostgreSQL database dump
--

\restrict 8yhE2L7YeM4idmS3Ydk04M87eNpWImybzGJGPJ5HABeCzjD9VwpAdS7lr9qfl4F

-- Dumped from database version 18.7
-- Dumped by pg_dump version 18.7

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: lab4_auto_replenish_part_trigger(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.lab4_auto_replenish_part_trigger() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_placement_id INTEGER;
    v_current_qty INTEGER;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT id, quantity
        INTO v_placement_id, v_current_qty
        FROM public.warehouse_placement
        WHERE id_part = NEW.id_part
        ORDER BY id
        LIMIT 1;

        IF FOUND THEN
            v_current_qty := v_current_qty - NEW.quantity;

            -- Автоматическое пополнение на 30 шт., если остаток стал меньше 10 шт.
            IF v_current_qty < 10 THEN
                v_current_qty := v_current_qty + 30;
                RAISE NOTICE 'Автопополнение детали id=%: добавлено 30 шт., новый остаток=%',
                    NEW.id_part, v_current_qty;
            END IF;

            UPDATE public.warehouse_placement
            SET quantity = v_current_qty
            WHERE id = v_placement_id;
        END IF;

    ELSIF TG_OP = 'DELETE' THEN
        UPDATE public.warehouse_placement
        SET quantity = quantity + OLD.quantity
        WHERE id = (
            SELECT id
            FROM public.warehouse_placement
            WHERE id_part = OLD.id_part
            ORDER BY id
            LIMIT 1
        );
    END IF;

    RETURN NULL;
END;
$$;


--
-- Name: lab4_delete_part_trigger(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.lab4_delete_part_trigger() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
DECLARE
    v_stock INTEGER;
BEGIN
    SELECT COALESCE(SUM(quantity), 0)
    INTO v_stock
    FROM public.warehouse_placement
    WHERE id_part = OLD.id;

    IF v_stock > 0 THEN
        RAISE EXCEPTION 'Нельзя удалить деталь "%", так как на складе есть остаток: % шт.',
            OLD.name, v_stock;
    END IF;

    INSERT INTO public.deleted_parts (part_id, article, name, retail_price)
    VALUES (OLD.id, OLD.article, OLD.name, OLD.retail_price);

    RETURN OLD;
END;
$$;


--
-- Name: lab4_rub_to_eur(numeric, numeric); Type: PROCEDURE; Schema: public; Owner: -
--

CREATE PROCEDURE public.lab4_rub_to_eur(IN p_rub_amount numeric, IN p_eur_per_rub numeric, OUT p_eur_amount numeric)
    LANGUAGE plpgsql
    AS $$
BEGIN
    IF p_rub_amount IS NULL OR p_rub_amount < 0 THEN
        RAISE EXCEPTION 'Сумма в рублях должна быть неотрицательной';
    END IF;

    IF p_eur_per_rub IS NULL OR p_eur_per_rub <= 0 THEN
        RAISE EXCEPTION 'Курс EUR за 1 RUB должен быть положительным';
    END IF;

    p_eur_amount := ROUND(p_rub_amount * p_eur_per_rub, 2);
END;
$$;


--
-- Name: lab4_worker_work_days(integer); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.lab4_worker_work_days(p_worker_id integer) RETURNS integer
    LANGUAGE plpgsql STABLE
    AS $$
DECLARE
    v_hire_date DATE;
    v_dismiss_date DATE;
BEGIN
    SELECT MIN(ebr.record_date)
    INTO v_hire_date
    FROM public.employment_book_record AS ebr
    WHERE ebr.id_worker = p_worker_id
      AND ebr.event_type = 'приём';

    IF v_hire_date IS NULL THEN
        RAISE EXCEPTION 'Запись о приёме для сотрудника с id=% не найдена', p_worker_id;
    END IF;

    SELECT MAX(ebr.record_date)
    INTO v_dismiss_date
    FROM public.employment_book_record AS ebr
    WHERE ebr.id_worker = p_worker_id
      AND ebr.event_type = 'увольнение';

    RETURN (COALESCE(v_dismiss_date, CURRENT_DATE) - v_hire_date)::INTEGER;
END;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cell; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cell (
    id integer NOT NULL,
    cell_number character varying(20) NOT NULL,
    capacity numeric(8,2) NOT NULL,
    status character varying(50) NOT NULL,
    CONSTRAINT cell_capacity_check CHECK ((capacity > (0)::numeric)),
    CONSTRAINT cell_status_check CHECK (((status)::text = ANY ((ARRAY['пуста'::character varying, 'занята'::character varying, 'частично занята'::character varying])::text[])))
);


--
-- Name: cell_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cell_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cell_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cell_id_seq OWNED BY public.cell.id;


--
-- Name: city; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.city (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


--
-- Name: city_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.city_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: city_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.city_id_seq OWNED BY public.city.id;


--
-- Name: contract; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.contract (
    id integer NOT NULL,
    contract_number character varying(50) NOT NULL,
    start_date date NOT NULL,
    end_date date NOT NULL,
    id_supplier integer NOT NULL,
    id_worker integer NOT NULL,
    CONSTRAINT contract_check CHECK ((end_date >= start_date))
);


--
-- Name: contract_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.contract_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: contract_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.contract_id_seq OWNED BY public.contract.id;


--
-- Name: country; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.country (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


--
-- Name: country_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.country_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: country_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.country_id_seq OWNED BY public.country.id;


--
-- Name: customer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.customer (
    id integer NOT NULL,
    surname character varying(50) NOT NULL,
    first_name character varying(50) NOT NULL,
    patronymic character varying(50),
    phone character varying(20) NOT NULL
);


--
-- Name: customer_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.customer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: customer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.customer_id_seq OWNED BY public.customer.id;


--
-- Name: defect; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.defect (
    id integer NOT NULL,
    record_date date NOT NULL,
    reason character varying(255) NOT NULL,
    replacement_status character varying(50) NOT NULL,
    quantity integer DEFAULT 1 NOT NULL,
    id_part integer NOT NULL,
    id_supplier integer NOT NULL,
    CONSTRAINT defect_quantity_check CHECK ((quantity > 0))
);


--
-- Name: defect_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.defect_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: defect_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.defect_id_seq OWNED BY public.defect.id;


--
-- Name: deleted_parts; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.deleted_parts (
    id integer NOT NULL,
    part_id integer,
    article character varying(50),
    name character varying(150),
    retail_price numeric(10,2),
    deleted_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


--
-- Name: deleted_parts_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.deleted_parts_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: deleted_parts_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.deleted_parts_id_seq OWNED BY public.deleted_parts.id;


--
-- Name: employment_book_record; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.employment_book_record (
    id integer NOT NULL,
    record_date date NOT NULL,
    termination_reason character varying(255),
    event_type character varying(50) NOT NULL,
    id_worker integer NOT NULL,
    id_qualification integer NOT NULL,
    id_position integer NOT NULL,
    id_specialty integer NOT NULL,
    id_profession integer NOT NULL,
    id_workplace integer NOT NULL,
    id_structural_division integer NOT NULL,
    CONSTRAINT employment_book_record_event_type_check CHECK (((event_type)::text = ANY ((ARRAY['приём'::character varying, 'перевод'::character varying, 'увольнение'::character varying])::text[])))
);


--
-- Name: employment_book_record_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.employment_book_record_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: employment_book_record_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.employment_book_record_id_seq OWNED BY public.employment_book_record.id;


--
-- Name: manufacturer; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.manufacturer (
    id integer NOT NULL,
    brand character varying(100) NOT NULL,
    specialization character varying(150) NOT NULL,
    phone character varying(20) NOT NULL,
    email character varying(100) NOT NULL
);


--
-- Name: manufacturer_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.manufacturer_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: manufacturer_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.manufacturer_id_seq OWNED BY public.manufacturer.id;


--
-- Name: order_item; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.order_item (
    id integer NOT NULL,
    quantity integer NOT NULL,
    sale_price numeric(10,2) NOT NULL,
    id_order integer NOT NULL,
    id_part integer NOT NULL,
    CONSTRAINT order_item_quantity_check CHECK ((quantity > 0)),
    CONSTRAINT order_item_sale_price_check CHECK ((sale_price > (0)::numeric))
);


--
-- Name: order_item_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.order_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: order_item_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.order_item_id_seq OWNED BY public.order_item.id;


--
-- Name: orders; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.orders (
    id integer NOT NULL,
    order_number character varying(50) NOT NULL,
    order_date date NOT NULL,
    total_cost numeric(12,2) NOT NULL,
    status character varying(50) NOT NULL,
    id_worker integer NOT NULL,
    id_customer integer NOT NULL,
    CONSTRAINT orders_total_cost_check CHECK ((total_cost > (0)::numeric))
);


--
-- Name: orders_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.orders_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: orders_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.orders_id_seq OWNED BY public.orders.id;


--
-- Name: part; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.part (
    id integer NOT NULL,
    article character varying(50) NOT NULL,
    name character varying(150) NOT NULL,
    category character varying(100) NOT NULL,
    purchase_price numeric(10,2) NOT NULL,
    retail_price numeric(10,2) NOT NULL,
    id_manufacturer integer NOT NULL,
    CONSTRAINT part_check CHECK ((retail_price >= purchase_price)),
    CONSTRAINT part_purchase_price_check CHECK ((purchase_price > (0)::numeric))
);


--
-- Name: part_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.part_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: part_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.part_id_seq OWNED BY public.part.id;


--
-- Name: position; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public."position" (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


--
-- Name: position_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.position_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: position_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.position_id_seq OWNED BY public."position".id;


--
-- Name: product_request; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.product_request (
    id integer NOT NULL,
    request_number character varying(50) NOT NULL,
    request_date date NOT NULL,
    total_amount numeric(12,2) NOT NULL,
    status character varying(50) NOT NULL,
    id_customer integer NOT NULL,
    CONSTRAINT product_request_total_amount_check CHECK ((total_amount > (0)::numeric))
);


--
-- Name: product_request_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.product_request_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: product_request_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.product_request_id_seq OWNED BY public.product_request.id;


--
-- Name: profession; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.profession (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


--
-- Name: profession_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.profession_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: profession_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.profession_id_seq OWNED BY public.profession.id;


--
-- Name: qualification; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.qualification (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


--
-- Name: qualification_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.qualification_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: qualification_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.qualification_id_seq OWNED BY public.qualification.id;


--
-- Name: request_item; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.request_item (
    id integer NOT NULL,
    quantity integer NOT NULL,
    id_request integer NOT NULL,
    id_part integer NOT NULL,
    CONSTRAINT request_item_quantity_check CHECK ((quantity > 0))
);


--
-- Name: request_item_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.request_item_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: request_item_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.request_item_id_seq OWNED BY public.request_item.id;


--
-- Name: specialty; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.specialty (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


--
-- Name: specialty_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.specialty_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: specialty_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.specialty_id_seq OWNED BY public.specialty.id;


--
-- Name: street; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.street (
    id integer NOT NULL,
    name character varying(100) NOT NULL
);


--
-- Name: street_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.street_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: street_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.street_id_seq OWNED BY public.street.id;


--
-- Name: structural_division; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.structural_division (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


--
-- Name: structural_division_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.structural_division_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: structural_division_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.structural_division_id_seq OWNED BY public.structural_division.id;


--
-- Name: supplier; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.supplier (
    id integer NOT NULL,
    name character varying(150) NOT NULL,
    category character varying(100) NOT NULL,
    phone character varying(20) NOT NULL,
    rates text,
    id_country integer NOT NULL
);


--
-- Name: supplier_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.supplier_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: supplier_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.supplier_id_seq OWNED BY public.supplier.id;


--
-- Name: supply; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.supply (
    id integer NOT NULL,
    supply_date date NOT NULL,
    purchase_price numeric(10,2) NOT NULL,
    quantity integer NOT NULL,
    total_amount numeric(12,2) NOT NULL,
    delivery_time character varying(50) NOT NULL,
    id_supplier integer NOT NULL,
    id_part integer NOT NULL,
    CONSTRAINT supply_purchase_price_check CHECK ((purchase_price > (0)::numeric)),
    CONSTRAINT supply_quantity_check CHECK ((quantity > 0)),
    CONSTRAINT supply_total_amount_check CHECK ((total_amount > (0)::numeric))
);


--
-- Name: supply_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.supply_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: supply_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.supply_id_seq OWNED BY public.supply.id;


--
-- Name: warehouse_placement; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.warehouse_placement (
    id integer NOT NULL,
    quantity integer NOT NULL,
    id_cell integer NOT NULL,
    id_part integer NOT NULL,
    CONSTRAINT warehouse_placement_quantity_check CHECK ((quantity >= 0))
);


--
-- Name: warehouse_placement_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.warehouse_placement_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: warehouse_placement_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.warehouse_placement_id_seq OWNED BY public.warehouse_placement.id;


--
-- Name: worker; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.worker (
    id integer NOT NULL,
    surname character varying(50) NOT NULL,
    first_name character varying(50) NOT NULL,
    patronymic character varying(50),
    gender character varying(10) NOT NULL,
    birth_date date NOT NULL,
    house_number character varying(10) NOT NULL,
    apartment_number character varying(10),
    work_experience integer NOT NULL,
    id_city integer NOT NULL,
    id_street integer NOT NULL,
    id_country integer NOT NULL,
    CONSTRAINT worker_gender_check CHECK (((gender)::text = ANY ((ARRAY['М'::character varying, 'Ж'::character varying])::text[]))),
    CONSTRAINT worker_work_experience_check CHECK ((work_experience >= 0))
);


--
-- Name: worker_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.worker_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: worker_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.worker_id_seq OWNED BY public.worker.id;


--
-- Name: workplace; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.workplace (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


--
-- Name: workplace_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.workplace_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: workplace_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.workplace_id_seq OWNED BY public.workplace.id;


--
-- Name: cell id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cell ALTER COLUMN id SET DEFAULT nextval('public.cell_id_seq'::regclass);


--
-- Name: city id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.city ALTER COLUMN id SET DEFAULT nextval('public.city_id_seq'::regclass);


--
-- Name: contract id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contract ALTER COLUMN id SET DEFAULT nextval('public.contract_id_seq'::regclass);


--
-- Name: country id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country ALTER COLUMN id SET DEFAULT nextval('public.country_id_seq'::regclass);


--
-- Name: customer id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customer ALTER COLUMN id SET DEFAULT nextval('public.customer_id_seq'::regclass);


--
-- Name: defect id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.defect ALTER COLUMN id SET DEFAULT nextval('public.defect_id_seq'::regclass);


--
-- Name: deleted_parts id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.deleted_parts ALTER COLUMN id SET DEFAULT nextval('public.deleted_parts_id_seq'::regclass);


--
-- Name: employment_book_record id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record ALTER COLUMN id SET DEFAULT nextval('public.employment_book_record_id_seq'::regclass);


--
-- Name: manufacturer id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.manufacturer ALTER COLUMN id SET DEFAULT nextval('public.manufacturer_id_seq'::regclass);


--
-- Name: order_item id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.order_item ALTER COLUMN id SET DEFAULT nextval('public.order_item_id_seq'::regclass);


--
-- Name: orders id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders ALTER COLUMN id SET DEFAULT nextval('public.orders_id_seq'::regclass);


--
-- Name: part id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.part ALTER COLUMN id SET DEFAULT nextval('public.part_id_seq'::regclass);


--
-- Name: position id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."position" ALTER COLUMN id SET DEFAULT nextval('public.position_id_seq'::regclass);


--
-- Name: product_request id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_request ALTER COLUMN id SET DEFAULT nextval('public.product_request_id_seq'::regclass);


--
-- Name: profession id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.profession ALTER COLUMN id SET DEFAULT nextval('public.profession_id_seq'::regclass);


--
-- Name: qualification id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.qualification ALTER COLUMN id SET DEFAULT nextval('public.qualification_id_seq'::regclass);


--
-- Name: request_item id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.request_item ALTER COLUMN id SET DEFAULT nextval('public.request_item_id_seq'::regclass);


--
-- Name: specialty id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.specialty ALTER COLUMN id SET DEFAULT nextval('public.specialty_id_seq'::regclass);


--
-- Name: street id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.street ALTER COLUMN id SET DEFAULT nextval('public.street_id_seq'::regclass);


--
-- Name: structural_division id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.structural_division ALTER COLUMN id SET DEFAULT nextval('public.structural_division_id_seq'::regclass);


--
-- Name: supplier id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier ALTER COLUMN id SET DEFAULT nextval('public.supplier_id_seq'::regclass);


--
-- Name: supply id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supply ALTER COLUMN id SET DEFAULT nextval('public.supply_id_seq'::regclass);


--
-- Name: warehouse_placement id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.warehouse_placement ALTER COLUMN id SET DEFAULT nextval('public.warehouse_placement_id_seq'::regclass);


--
-- Name: worker id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.worker ALTER COLUMN id SET DEFAULT nextval('public.worker_id_seq'::regclass);


--
-- Name: workplace id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workplace ALTER COLUMN id SET DEFAULT nextval('public.workplace_id_seq'::regclass);


--
-- Name: cell cell_cell_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cell
    ADD CONSTRAINT cell_cell_number_key UNIQUE (cell_number);


--
-- Name: cell cell_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cell
    ADD CONSTRAINT cell_pkey PRIMARY KEY (id);


--
-- Name: city city_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.city
    ADD CONSTRAINT city_name_key UNIQUE (name);


--
-- Name: city city_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.city
    ADD CONSTRAINT city_pkey PRIMARY KEY (id);


--
-- Name: contract contract_contract_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contract
    ADD CONSTRAINT contract_contract_number_key UNIQUE (contract_number);


--
-- Name: contract contract_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contract
    ADD CONSTRAINT contract_pkey PRIMARY KEY (id);


--
-- Name: country country_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country
    ADD CONSTRAINT country_name_key UNIQUE (name);


--
-- Name: country country_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.country
    ADD CONSTRAINT country_pkey PRIMARY KEY (id);


--
-- Name: customer customer_phone_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customer
    ADD CONSTRAINT customer_phone_key UNIQUE (phone);


--
-- Name: customer customer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.customer
    ADD CONSTRAINT customer_pkey PRIMARY KEY (id);


--
-- Name: defect defect_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.defect
    ADD CONSTRAINT defect_pkey PRIMARY KEY (id);


--
-- Name: deleted_parts deleted_parts_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.deleted_parts
    ADD CONSTRAINT deleted_parts_pkey PRIMARY KEY (id);


--
-- Name: employment_book_record employment_book_record_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_pkey PRIMARY KEY (id);


--
-- Name: manufacturer manufacturer_brand_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.manufacturer
    ADD CONSTRAINT manufacturer_brand_key UNIQUE (brand);


--
-- Name: manufacturer manufacturer_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.manufacturer
    ADD CONSTRAINT manufacturer_email_key UNIQUE (email);


--
-- Name: manufacturer manufacturer_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.manufacturer
    ADD CONSTRAINT manufacturer_pkey PRIMARY KEY (id);


--
-- Name: order_item order_item_id_order_id_part_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.order_item
    ADD CONSTRAINT order_item_id_order_id_part_key UNIQUE (id_order, id_part);


--
-- Name: order_item order_item_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.order_item
    ADD CONSTRAINT order_item_pkey PRIMARY KEY (id);


--
-- Name: orders orders_order_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_order_number_key UNIQUE (order_number);


--
-- Name: orders orders_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_pkey PRIMARY KEY (id);


--
-- Name: part part_article_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.part
    ADD CONSTRAINT part_article_key UNIQUE (article);


--
-- Name: part part_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.part
    ADD CONSTRAINT part_pkey PRIMARY KEY (id);


--
-- Name: position position_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."position"
    ADD CONSTRAINT position_name_key UNIQUE (name);


--
-- Name: position position_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public."position"
    ADD CONSTRAINT position_pkey PRIMARY KEY (id);


--
-- Name: product_request product_request_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_request
    ADD CONSTRAINT product_request_pkey PRIMARY KEY (id);


--
-- Name: product_request product_request_request_number_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_request
    ADD CONSTRAINT product_request_request_number_key UNIQUE (request_number);


--
-- Name: profession profession_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.profession
    ADD CONSTRAINT profession_name_key UNIQUE (name);


--
-- Name: profession profession_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.profession
    ADD CONSTRAINT profession_pkey PRIMARY KEY (id);


--
-- Name: qualification qualification_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.qualification
    ADD CONSTRAINT qualification_name_key UNIQUE (name);


--
-- Name: qualification qualification_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.qualification
    ADD CONSTRAINT qualification_pkey PRIMARY KEY (id);


--
-- Name: request_item request_item_id_request_id_part_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.request_item
    ADD CONSTRAINT request_item_id_request_id_part_key UNIQUE (id_request, id_part);


--
-- Name: request_item request_item_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.request_item
    ADD CONSTRAINT request_item_pkey PRIMARY KEY (id);


--
-- Name: specialty specialty_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.specialty
    ADD CONSTRAINT specialty_name_key UNIQUE (name);


--
-- Name: specialty specialty_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.specialty
    ADD CONSTRAINT specialty_pkey PRIMARY KEY (id);


--
-- Name: street street_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.street
    ADD CONSTRAINT street_name_key UNIQUE (name);


--
-- Name: street street_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.street
    ADD CONSTRAINT street_pkey PRIMARY KEY (id);


--
-- Name: structural_division structural_division_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.structural_division
    ADD CONSTRAINT structural_division_name_key UNIQUE (name);


--
-- Name: structural_division structural_division_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.structural_division
    ADD CONSTRAINT structural_division_pkey PRIMARY KEY (id);


--
-- Name: supplier supplier_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier
    ADD CONSTRAINT supplier_name_key UNIQUE (name);


--
-- Name: supplier supplier_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier
    ADD CONSTRAINT supplier_pkey PRIMARY KEY (id);


--
-- Name: supply supply_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supply
    ADD CONSTRAINT supply_pkey PRIMARY KEY (id);


--
-- Name: warehouse_placement warehouse_placement_id_cell_id_part_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.warehouse_placement
    ADD CONSTRAINT warehouse_placement_id_cell_id_part_key UNIQUE (id_cell, id_part);


--
-- Name: warehouse_placement warehouse_placement_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.warehouse_placement
    ADD CONSTRAINT warehouse_placement_pkey PRIMARY KEY (id);


--
-- Name: worker worker_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.worker
    ADD CONSTRAINT worker_pkey PRIMARY KEY (id);


--
-- Name: workplace workplace_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workplace
    ADD CONSTRAINT workplace_name_key UNIQUE (name);


--
-- Name: workplace workplace_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.workplace
    ADD CONSTRAINT workplace_pkey PRIMARY KEY (id);


--
-- Name: idx_defect_part; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_defect_part ON public.defect USING btree (id_part);


--
-- Name: idx_manufacturer_brand; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_manufacturer_brand ON public.manufacturer USING btree (brand);


--
-- Name: idx_order_item_part; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_order_item_part ON public.order_item USING btree (id_part);


--
-- Name: idx_part_manufacturer; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_part_manufacturer ON public.part USING btree (id_manufacturer);


--
-- Name: contract contract_id_supplier_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contract
    ADD CONSTRAINT contract_id_supplier_fkey FOREIGN KEY (id_supplier) REFERENCES public.supplier(id);


--
-- Name: contract contract_id_worker_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.contract
    ADD CONSTRAINT contract_id_worker_fkey FOREIGN KEY (id_worker) REFERENCES public.worker(id);


--
-- Name: defect defect_id_part_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.defect
    ADD CONSTRAINT defect_id_part_fkey FOREIGN KEY (id_part) REFERENCES public.part(id);


--
-- Name: defect defect_id_supplier_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.defect
    ADD CONSTRAINT defect_id_supplier_fkey FOREIGN KEY (id_supplier) REFERENCES public.supplier(id);


--
-- Name: employment_book_record employment_book_record_id_position_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_position_fkey FOREIGN KEY (id_position) REFERENCES public."position"(id);


--
-- Name: employment_book_record employment_book_record_id_profession_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_profession_fkey FOREIGN KEY (id_profession) REFERENCES public.profession(id);


--
-- Name: employment_book_record employment_book_record_id_qualification_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_qualification_fkey FOREIGN KEY (id_qualification) REFERENCES public.qualification(id);


--
-- Name: employment_book_record employment_book_record_id_specialty_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_specialty_fkey FOREIGN KEY (id_specialty) REFERENCES public.specialty(id);


--
-- Name: employment_book_record employment_book_record_id_structural_division_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_structural_division_fkey FOREIGN KEY (id_structural_division) REFERENCES public.structural_division(id);


--
-- Name: employment_book_record employment_book_record_id_worker_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_worker_fkey FOREIGN KEY (id_worker) REFERENCES public.worker(id);


--
-- Name: employment_book_record employment_book_record_id_workplace_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.employment_book_record
    ADD CONSTRAINT employment_book_record_id_workplace_fkey FOREIGN KEY (id_workplace) REFERENCES public.workplace(id);


--
-- Name: order_item order_item_id_order_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.order_item
    ADD CONSTRAINT order_item_id_order_fkey FOREIGN KEY (id_order) REFERENCES public.orders(id) ON DELETE CASCADE;


--
-- Name: order_item order_item_id_part_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.order_item
    ADD CONSTRAINT order_item_id_part_fkey FOREIGN KEY (id_part) REFERENCES public.part(id);


--
-- Name: orders orders_id_customer_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_id_customer_fkey FOREIGN KEY (id_customer) REFERENCES public.customer(id);


--
-- Name: orders orders_id_worker_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.orders
    ADD CONSTRAINT orders_id_worker_fkey FOREIGN KEY (id_worker) REFERENCES public.worker(id);


--
-- Name: part part_id_manufacturer_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.part
    ADD CONSTRAINT part_id_manufacturer_fkey FOREIGN KEY (id_manufacturer) REFERENCES public.manufacturer(id);


--
-- Name: product_request product_request_id_customer_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.product_request
    ADD CONSTRAINT product_request_id_customer_fkey FOREIGN KEY (id_customer) REFERENCES public.customer(id);


--
-- Name: request_item request_item_id_part_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.request_item
    ADD CONSTRAINT request_item_id_part_fkey FOREIGN KEY (id_part) REFERENCES public.part(id);


--
-- Name: request_item request_item_id_request_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.request_item
    ADD CONSTRAINT request_item_id_request_fkey FOREIGN KEY (id_request) REFERENCES public.product_request(id) ON DELETE CASCADE;


--
-- Name: supplier supplier_id_country_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supplier
    ADD CONSTRAINT supplier_id_country_fkey FOREIGN KEY (id_country) REFERENCES public.country(id);


--
-- Name: supply supply_id_part_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supply
    ADD CONSTRAINT supply_id_part_fkey FOREIGN KEY (id_part) REFERENCES public.part(id);


--
-- Name: supply supply_id_supplier_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.supply
    ADD CONSTRAINT supply_id_supplier_fkey FOREIGN KEY (id_supplier) REFERENCES public.supplier(id);


--
-- Name: warehouse_placement warehouse_placement_id_cell_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.warehouse_placement
    ADD CONSTRAINT warehouse_placement_id_cell_fkey FOREIGN KEY (id_cell) REFERENCES public.cell(id);


--
-- Name: warehouse_placement warehouse_placement_id_part_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.warehouse_placement
    ADD CONSTRAINT warehouse_placement_id_part_fkey FOREIGN KEY (id_part) REFERENCES public.part(id);


--
-- Name: worker worker_id_city_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.worker
    ADD CONSTRAINT worker_id_city_fkey FOREIGN KEY (id_city) REFERENCES public.city(id);


--
-- Name: worker worker_id_country_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.worker
    ADD CONSTRAINT worker_id_country_fkey FOREIGN KEY (id_country) REFERENCES public.country(id);


--
-- Name: worker worker_id_street_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.worker
    ADD CONSTRAINT worker_id_street_fkey FOREIGN KEY (id_street) REFERENCES public.street(id);


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: -
--

GRANT USAGE ON SCHEMA public TO director;
GRANT USAGE ON SCHEMA public TO procurement_manager;
GRANT USAGE ON SCHEMA public TO client_manager;
GRANT USAGE ON SCHEMA public TO accountant;
GRANT USAGE ON SCHEMA public TO readonly;


--
-- Name: FUNCTION lab4_worker_work_days(p_worker_id integer); Type: ACL; Schema: public; Owner: -
--

REVOKE ALL ON FUNCTION public.lab4_worker_work_days(p_worker_id integer) FROM PUBLIC;
GRANT ALL ON FUNCTION public.lab4_worker_work_days(p_worker_id integer) TO accountant;


--
-- Name: TABLE cell; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.cell TO director;
GRANT SELECT ON TABLE public.cell TO procurement_manager;
GRANT SELECT ON TABLE public.cell TO accountant;
GRANT SELECT ON TABLE public.cell TO readonly;


--
-- Name: SEQUENCE cell_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.cell_id_seq TO director;


--
-- Name: TABLE city; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.city TO director;
GRANT SELECT ON TABLE public.city TO readonly;


--
-- Name: SEQUENCE city_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.city_id_seq TO director;


--
-- Name: TABLE contract; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.contract TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.contract TO procurement_manager;
GRANT SELECT ON TABLE public.contract TO accountant;
GRANT SELECT ON TABLE public.contract TO readonly;


--
-- Name: SEQUENCE contract_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.contract_id_seq TO director;


--
-- Name: TABLE country; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.country TO director;
GRANT SELECT ON TABLE public.country TO procurement_manager;
GRANT SELECT ON TABLE public.country TO readonly;


--
-- Name: SEQUENCE country_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.country_id_seq TO director;


--
-- Name: TABLE customer; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.customer TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.customer TO client_manager;
GRANT SELECT ON TABLE public.customer TO readonly;


--
-- Name: SEQUENCE customer_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.customer_id_seq TO director;


--
-- Name: TABLE defect; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.defect TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.defect TO procurement_manager;
GRANT SELECT ON TABLE public.defect TO readonly;


--
-- Name: SEQUENCE defect_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.defect_id_seq TO director;


--
-- Name: TABLE deleted_parts; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.deleted_parts TO director;
GRANT SELECT ON TABLE public.deleted_parts TO readonly;


--
-- Name: SEQUENCE deleted_parts_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.deleted_parts_id_seq TO director;


--
-- Name: TABLE employment_book_record; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.employment_book_record TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.employment_book_record TO accountant;
GRANT SELECT ON TABLE public.employment_book_record TO readonly;


--
-- Name: SEQUENCE employment_book_record_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.employment_book_record_id_seq TO director;


--
-- Name: TABLE manufacturer; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.manufacturer TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.manufacturer TO procurement_manager;
GRANT SELECT ON TABLE public.manufacturer TO readonly;


--
-- Name: SEQUENCE manufacturer_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.manufacturer_id_seq TO director;


--
-- Name: TABLE order_item; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.order_item TO director;
GRANT SELECT,INSERT,UPDATE ON TABLE public.order_item TO client_manager;
GRANT SELECT ON TABLE public.order_item TO accountant;
GRANT SELECT ON TABLE public.order_item TO readonly;


--
-- Name: SEQUENCE order_item_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.order_item_id_seq TO director;


--
-- Name: TABLE orders; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.orders TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.orders TO client_manager;
GRANT SELECT ON TABLE public.orders TO accountant;
GRANT SELECT ON TABLE public.orders TO readonly;


--
-- Name: SEQUENCE orders_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.orders_id_seq TO director;


--
-- Name: TABLE part; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.part TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.part TO procurement_manager;
GRANT SELECT ON TABLE public.part TO client_manager;
GRANT SELECT ON TABLE public.part TO accountant;
GRANT SELECT ON TABLE public.part TO readonly;


--
-- Name: SEQUENCE part_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.part_id_seq TO director;


--
-- Name: TABLE "position"; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public."position" TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public."position" TO accountant;
GRANT SELECT ON TABLE public."position" TO readonly;


--
-- Name: SEQUENCE position_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.position_id_seq TO director;


--
-- Name: TABLE product_request; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.product_request TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.product_request TO client_manager;
GRANT SELECT ON TABLE public.product_request TO readonly;


--
-- Name: SEQUENCE product_request_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.product_request_id_seq TO director;


--
-- Name: TABLE profession; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.profession TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.profession TO accountant;
GRANT SELECT ON TABLE public.profession TO readonly;


--
-- Name: SEQUENCE profession_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.profession_id_seq TO director;


--
-- Name: TABLE qualification; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.qualification TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.qualification TO accountant;
GRANT SELECT ON TABLE public.qualification TO readonly;


--
-- Name: SEQUENCE qualification_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.qualification_id_seq TO director;


--
-- Name: TABLE request_item; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.request_item TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.request_item TO client_manager;
GRANT SELECT ON TABLE public.request_item TO readonly;


--
-- Name: SEQUENCE request_item_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.request_item_id_seq TO director;


--
-- Name: TABLE specialty; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.specialty TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.specialty TO accountant;
GRANT SELECT ON TABLE public.specialty TO readonly;


--
-- Name: SEQUENCE specialty_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.specialty_id_seq TO director;


--
-- Name: TABLE street; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.street TO director;
GRANT SELECT ON TABLE public.street TO readonly;


--
-- Name: SEQUENCE street_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.street_id_seq TO director;


--
-- Name: TABLE structural_division; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.structural_division TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.structural_division TO accountant;
GRANT SELECT ON TABLE public.structural_division TO readonly;


--
-- Name: SEQUENCE structural_division_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.structural_division_id_seq TO director;


--
-- Name: TABLE supplier; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.supplier TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.supplier TO procurement_manager;
GRANT SELECT ON TABLE public.supplier TO readonly;


--
-- Name: SEQUENCE supplier_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.supplier_id_seq TO director;


--
-- Name: TABLE supply; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.supply TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.supply TO procurement_manager;
GRANT SELECT ON TABLE public.supply TO accountant;
GRANT SELECT ON TABLE public.supply TO readonly;


--
-- Name: SEQUENCE supply_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.supply_id_seq TO director;


--
-- Name: TABLE warehouse_placement; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.warehouse_placement TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.warehouse_placement TO procurement_manager;
GRANT SELECT ON TABLE public.warehouse_placement TO client_manager;
GRANT SELECT ON TABLE public.warehouse_placement TO accountant;
GRANT SELECT ON TABLE public.warehouse_placement TO readonly;


--
-- Name: SEQUENCE warehouse_placement_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.warehouse_placement_id_seq TO director;


--
-- Name: TABLE worker; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.worker TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.worker TO accountant;
GRANT SELECT ON TABLE public.worker TO readonly;


--
-- Name: SEQUENCE worker_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.worker_id_seq TO director;


--
-- Name: TABLE workplace; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.workplace TO director;
GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE public.workplace TO accountant;
GRANT SELECT ON TABLE public.workplace TO readonly;


--
-- Name: SEQUENCE workplace_id_seq; Type: ACL; Schema: public; Owner: -
--

GRANT SELECT,USAGE ON SEQUENCE public.workplace_id_seq TO director;


--
-- PostgreSQL database dump complete
--

\unrestrict 8yhE2L7YeM4idmS3Ydk04M87eNpWImybzGJGPJ5HABeCzjD9VwpAdS7lr9qfl4F

