-- Anthrasync database schema (canonical DDL)
-- Generated from the SQLAlchemy models via pg_dump. Apply with `anthrasync db init`
-- or: psql "$DATABASE_URL" -f db/schema.sql

--
-- PostgreSQL database dump
--

\restrict Ws2fS9xEX2g7dSrFzPuEzICjoElP7Z1MeHUgc9gSS1B3bgxuhSM9SRLAdVKQTds

-- Dumped from database version 16.14 (Debian 16.14-1.pgdg12+1)
-- Dumped by pg_dump version 16.14 (Debian 16.14-1.pgdg12+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: vector; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public;


--
-- Name: EXTENSION vector; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION vector IS 'vector data type and ivfflat and hnsw access methods';


--
-- Name: match_kb(public.vector, integer); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.match_kb(query_embedding public.vector, match_count integer DEFAULT 5) RETURNS TABLE(id bigint, title text, content text, similarity double precision)
    LANGUAGE sql STABLE
    AS $$
  SELECT id, title, content, 1 - (embedding <=> query_embedding) AS similarity
  FROM knowledge_base
  ORDER BY embedding <=> query_embedding
  LIMIT match_count;
$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: attachments; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.attachments (
    email_id bigint NOT NULL,
    filename character varying(512) NOT NULL,
    mime_type character varying(128) NOT NULL,
    byte_size integer NOT NULL,
    sha256 character varying(64) NOT NULL,
    storage_path text NOT NULL,
    extracted_text text NOT NULL,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: attachments_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.attachments_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: attachments_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.attachments_id_seq OWNED BY public.attachments.id;


--
-- Name: audit_log; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.audit_log (
    entity_type character varying(64) NOT NULL,
    entity_id bigint,
    workflow character varying(32) NOT NULL,
    action character varying(64) NOT NULL,
    actor character varying(320) NOT NULL,
    from_status character varying(48),
    to_status character varying(48),
    changes jsonb,
    comment text,
    correlation_id character varying(64),
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    id bigint NOT NULL
);


--
-- Name: audit_log_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.audit_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: audit_log_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.audit_log_id_seq OWNED BY public.audit_log.id;


--
-- Name: candidates; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.candidates (
    email_id bigint,
    jd_id bigint,
    candidate_name character varying(200),
    email character varying(320),
    phone character varying(48),
    location character varying(160),
    experience character varying(64),
    "current_role" character varying(160),
    current_company character varying(200),
    education text,
    technical_skills jsonb,
    soft_skills jsonb,
    certifications jsonb,
    languages jsonb,
    projects jsonb,
    linkedin character varying(320),
    match_score integer,
    semantic_score numeric(5,4),
    matching_skills jsonb,
    missing_skills jsonb,
    relevant_experience text,
    potential_concerns jsonb,
    ai_summary text,
    recommendation character varying(200),
    application_status character varying(32) NOT NULL,
    recruiter_notes text,
    needs_review boolean NOT NULL,
    confidence numeric(4,3),
    interview_at timestamp with time zone,
    embedding public.vector(768),
    email_subject text,
    sender_email character varying(320),
    received_at timestamp with time zone,
    resume_storage_path text,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: candidates_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.candidates_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: candidates_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.candidates_id_seq OWNED BY public.candidates.id;


--
-- Name: email_messages; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.email_messages (
    message_id character varying(512) NOT NULL,
    workflow character varying(32) NOT NULL,
    sender_email character varying(320) NOT NULL,
    sender_name character varying(320) NOT NULL,
    subject text NOT NULL,
    body_text text NOT NULL,
    received_at timestamp with time zone,
    status character varying(32) NOT NULL,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: email_messages_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.email_messages_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: email_messages_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.email_messages_id_seq OWNED BY public.email_messages.id;


--
-- Name: invoice_line_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.invoice_line_items (
    invoice_id bigint NOT NULL,
    description text,
    quantity numeric(14,3),
    unit_price numeric(14,2),
    amount numeric(14,2),
    id bigint NOT NULL
);


--
-- Name: invoice_line_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.invoice_line_items_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: invoice_line_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.invoice_line_items_id_seq OWNED BY public.invoice_line_items.id;


--
-- Name: invoices; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.invoices (
    email_id bigint,
    vendor character varying(320),
    vendor_uid character varying(128),
    vendor_iban character varying(64),
    invoice_number character varying(128),
    invoice_date date,
    due_date date,
    net_amount numeric(14,2),
    vat_amount numeric(14,2),
    vat_percent numeric(6,2),
    gross_amount numeric(14,2),
    currency character varying(3),
    cost_center character varying(128),
    confidence numeric(4,3),
    anomalies jsonb,
    needs_review boolean NOT NULL,
    application_status character varying(32) NOT NULL,
    selected_departments jsonb,
    send_for_approval boolean NOT NULL,
    approval_requested boolean NOT NULL,
    dedupe_hash character varying(64),
    is_duplicate boolean NOT NULL,
    source character varying(32) NOT NULL,
    sender character varying(320),
    sender_email character varying(320),
    sender_name character varying(320),
    email_subject text,
    email_received boolean NOT NULL,
    received_at timestamp with time zone,
    pdf_storage_path text,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: invoices_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.invoices_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: invoices_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.invoices_id_seq OWNED BY public.invoices.id;


--
-- Name: job_descriptions; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.job_descriptions (
    title character varying(200) NOT NULL,
    department character varying(100),
    location character varying(120),
    description text NOT NULL,
    required_skills jsonb,
    embedding public.vector(768),
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: job_descriptions_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.job_descriptions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: job_descriptions_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.job_descriptions_id_seq OWNED BY public.job_descriptions.id;


--
-- Name: knowledge_base; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.knowledge_base (
    title character varying(320) NOT NULL,
    content text NOT NULL,
    embedding public.vector(768),
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: knowledge_base_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.knowledge_base_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: knowledge_base_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.knowledge_base_id_seq OWNED BY public.knowledge_base.id;


--
-- Name: po_invoice_line_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.po_invoice_line_items (
    invoice_id bigint NOT NULL,
    description text,
    quantity numeric(14,3),
    unit_price numeric(14,2),
    amount numeric(14,2),
    id bigint NOT NULL
);


--
-- Name: po_invoice_line_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.po_invoice_line_items_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: po_invoice_line_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.po_invoice_line_items_id_seq OWNED BY public.po_invoice_line_items.id;


--
-- Name: po_invoices; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.po_invoices (
    email_id bigint,
    vendor_name character varying(320),
    vendor_id character varying(128),
    purchase_order_number character varying(64),
    invoice_number character varying(128),
    invoice_date date,
    due_date date,
    currency character varying(3),
    net_amount numeric(14,2),
    tax_amount numeric(14,2),
    gross_amount numeric(14,2),
    po_id bigint,
    po_match character varying(16) NOT NULL,
    discrepancy_summary jsonb,
    match_details jsonb,
    confidence numeric(4,3),
    extraction_warnings jsonb,
    validation_status character varying(32) NOT NULL,
    reviewer_comments text,
    needs_review boolean NOT NULL,
    dedupe_hash character varying(64),
    sender_email character varying(320),
    email_subject text,
    received_at timestamp with time zone,
    pdf_storage_path text,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: po_invoices_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.po_invoices_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: po_invoices_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.po_invoices_id_seq OWNED BY public.po_invoices.id;


--
-- Name: po_line_items; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.po_line_items (
    po_id bigint NOT NULL,
    description text,
    quantity numeric(14,3),
    unit_price numeric(14,2),
    amount numeric(14,2),
    id bigint NOT NULL
);


--
-- Name: po_line_items_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.po_line_items_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: po_line_items_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.po_line_items_id_seq OWNED BY public.po_line_items.id;


--
-- Name: processing_errors; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.processing_errors (
    email_id bigint,
    workflow character varying(32) NOT NULL,
    stage character varying(32) NOT NULL,
    error_class character varying(128) NOT NULL,
    error_detail text NOT NULL,
    payload_snapshot jsonb,
    retry_count integer NOT NULL,
    status character varying(16) NOT NULL,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: processing_errors_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.processing_errors_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: processing_errors_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.processing_errors_id_seq OWNED BY public.processing_errors.id;


--
-- Name: purchase_orders; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.purchase_orders (
    po_number character varying(64) NOT NULL,
    vendor character varying(320) NOT NULL,
    currency character varying(3) NOT NULL,
    subtotal numeric(14,2),
    tax numeric(14,2),
    total numeric(14,2),
    approval_status character varying(32) NOT NULL,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: purchase_orders_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.purchase_orders_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: purchase_orders_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.purchase_orders_id_seq OWNED BY public.purchase_orders.id;


--
-- Name: tickets; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.tickets (
    email_id bigint,
    ticket_ref character varying(24),
    customer_name character varying(320),
    company character varying(320),
    sender_email character varying(320),
    email_subject text,
    email_body text,
    issue_summary text,
    detailed_description text,
    category character varying(48),
    priority character varying(16) NOT NULL,
    priority_reason text,
    sentiment character varying(16),
    product character varying(128),
    suggested_department character varying(64),
    tags jsonb,
    confidence numeric(4,3),
    assigned_team character varying(64),
    status character varying(24) NOT NULL,
    internal_notes text,
    needs_review boolean NOT NULL,
    suggested_reply text,
    kb_matches jsonb,
    received_at timestamp with time zone,
    id bigint NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: tickets_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.tickets_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: tickets_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.tickets_id_seq OWNED BY public.tickets.id;


--
-- Name: attachments id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.attachments ALTER COLUMN id SET DEFAULT nextval('public.attachments_id_seq'::regclass);


--
-- Name: audit_log id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_log ALTER COLUMN id SET DEFAULT nextval('public.audit_log_id_seq'::regclass);


--
-- Name: candidates id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidates ALTER COLUMN id SET DEFAULT nextval('public.candidates_id_seq'::regclass);


--
-- Name: email_messages id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_messages ALTER COLUMN id SET DEFAULT nextval('public.email_messages_id_seq'::regclass);


--
-- Name: invoice_line_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoice_line_items ALTER COLUMN id SET DEFAULT nextval('public.invoice_line_items_id_seq'::regclass);


--
-- Name: invoices id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoices ALTER COLUMN id SET DEFAULT nextval('public.invoices_id_seq'::regclass);


--
-- Name: job_descriptions id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_descriptions ALTER COLUMN id SET DEFAULT nextval('public.job_descriptions_id_seq'::regclass);


--
-- Name: knowledge_base id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.knowledge_base ALTER COLUMN id SET DEFAULT nextval('public.knowledge_base_id_seq'::regclass);


--
-- Name: po_invoice_line_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoice_line_items ALTER COLUMN id SET DEFAULT nextval('public.po_invoice_line_items_id_seq'::regclass);


--
-- Name: po_invoices id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoices ALTER COLUMN id SET DEFAULT nextval('public.po_invoices_id_seq'::regclass);


--
-- Name: po_line_items id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_line_items ALTER COLUMN id SET DEFAULT nextval('public.po_line_items_id_seq'::regclass);


--
-- Name: processing_errors id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_errors ALTER COLUMN id SET DEFAULT nextval('public.processing_errors_id_seq'::regclass);


--
-- Name: purchase_orders id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.purchase_orders ALTER COLUMN id SET DEFAULT nextval('public.purchase_orders_id_seq'::regclass);


--
-- Name: tickets id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tickets ALTER COLUMN id SET DEFAULT nextval('public.tickets_id_seq'::regclass);


--
-- Name: attachments attachments_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.attachments
    ADD CONSTRAINT attachments_pkey PRIMARY KEY (id);


--
-- Name: audit_log audit_log_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.audit_log
    ADD CONSTRAINT audit_log_pkey PRIMARY KEY (id);


--
-- Name: candidates candidates_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidates
    ADD CONSTRAINT candidates_pkey PRIMARY KEY (id);


--
-- Name: email_messages email_messages_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.email_messages
    ADD CONSTRAINT email_messages_pkey PRIMARY KEY (id);


--
-- Name: invoice_line_items invoice_line_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoice_line_items
    ADD CONSTRAINT invoice_line_items_pkey PRIMARY KEY (id);


--
-- Name: invoices invoices_dedupe_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoices
    ADD CONSTRAINT invoices_dedupe_hash_key UNIQUE (dedupe_hash);


--
-- Name: invoices invoices_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoices
    ADD CONSTRAINT invoices_pkey PRIMARY KEY (id);


--
-- Name: job_descriptions job_descriptions_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.job_descriptions
    ADD CONSTRAINT job_descriptions_pkey PRIMARY KEY (id);


--
-- Name: knowledge_base knowledge_base_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.knowledge_base
    ADD CONSTRAINT knowledge_base_pkey PRIMARY KEY (id);


--
-- Name: po_invoice_line_items po_invoice_line_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoice_line_items
    ADD CONSTRAINT po_invoice_line_items_pkey PRIMARY KEY (id);


--
-- Name: po_invoices po_invoices_dedupe_hash_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoices
    ADD CONSTRAINT po_invoices_dedupe_hash_key UNIQUE (dedupe_hash);


--
-- Name: po_invoices po_invoices_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoices
    ADD CONSTRAINT po_invoices_pkey PRIMARY KEY (id);


--
-- Name: po_line_items po_line_items_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_line_items
    ADD CONSTRAINT po_line_items_pkey PRIMARY KEY (id);


--
-- Name: processing_errors processing_errors_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_errors
    ADD CONSTRAINT processing_errors_pkey PRIMARY KEY (id);


--
-- Name: purchase_orders purchase_orders_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_pkey PRIMARY KEY (id);


--
-- Name: tickets tickets_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tickets
    ADD CONSTRAINT tickets_pkey PRIMARY KEY (id);


--
-- Name: tickets tickets_ticket_ref_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tickets
    ADD CONSTRAINT tickets_ticket_ref_key UNIQUE (ticket_ref);


--
-- Name: ix_audit_entity; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_entity ON public.audit_log USING btree (entity_type, entity_id);


--
-- Name: ix_audit_log_correlation_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_log_correlation_id ON public.audit_log USING btree (correlation_id);


--
-- Name: ix_audit_log_entity_id; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_log_entity_id ON public.audit_log USING btree (entity_id);


--
-- Name: ix_audit_log_entity_type; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_audit_log_entity_type ON public.audit_log USING btree (entity_type);


--
-- Name: ix_candidates_application_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_candidates_application_status ON public.candidates USING btree (application_status);


--
-- Name: ix_candidates_match_score; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_candidates_match_score ON public.candidates USING btree (match_score);


--
-- Name: ix_email_messages_message_id; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_email_messages_message_id ON public.email_messages USING btree (message_id);


--
-- Name: ix_email_messages_workflow; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_email_messages_workflow ON public.email_messages USING btree (workflow);


--
-- Name: ix_invoices_application_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_invoices_application_status ON public.invoices USING btree (application_status);


--
-- Name: ix_invoices_invoice_number; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_invoices_invoice_number ON public.invoices USING btree (invoice_number);


--
-- Name: ix_invoices_send_for_approval; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_invoices_send_for_approval ON public.invoices USING btree (send_for_approval);


--
-- Name: ix_po_invoices_invoice_number; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_po_invoices_invoice_number ON public.po_invoices USING btree (invoice_number);


--
-- Name: ix_po_invoices_purchase_order_number; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_po_invoices_purchase_order_number ON public.po_invoices USING btree (purchase_order_number);


--
-- Name: ix_po_invoices_validation_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_po_invoices_validation_status ON public.po_invoices USING btree (validation_status);


--
-- Name: ix_purchase_orders_po_number; Type: INDEX; Schema: public; Owner: -
--

CREATE UNIQUE INDEX ix_purchase_orders_po_number ON public.purchase_orders USING btree (po_number);


--
-- Name: ix_tickets_assigned_team; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_tickets_assigned_team ON public.tickets USING btree (assigned_team);


--
-- Name: ix_tickets_category; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_tickets_category ON public.tickets USING btree (category);


--
-- Name: ix_tickets_priority; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_tickets_priority ON public.tickets USING btree (priority);


--
-- Name: ix_tickets_status; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX ix_tickets_status ON public.tickets USING btree (status);


--
-- Name: attachments attachments_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.attachments
    ADD CONSTRAINT attachments_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE CASCADE;


--
-- Name: candidates candidates_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidates
    ADD CONSTRAINT candidates_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE SET NULL;


--
-- Name: candidates candidates_jd_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.candidates
    ADD CONSTRAINT candidates_jd_id_fkey FOREIGN KEY (jd_id) REFERENCES public.job_descriptions(id) ON DELETE SET NULL;


--
-- Name: invoice_line_items invoice_line_items_invoice_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoice_line_items
    ADD CONSTRAINT invoice_line_items_invoice_id_fkey FOREIGN KEY (invoice_id) REFERENCES public.invoices(id) ON DELETE CASCADE;


--
-- Name: invoices invoices_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.invoices
    ADD CONSTRAINT invoices_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE SET NULL;


--
-- Name: po_invoice_line_items po_invoice_line_items_invoice_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoice_line_items
    ADD CONSTRAINT po_invoice_line_items_invoice_id_fkey FOREIGN KEY (invoice_id) REFERENCES public.po_invoices(id) ON DELETE CASCADE;


--
-- Name: po_invoices po_invoices_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoices
    ADD CONSTRAINT po_invoices_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE SET NULL;


--
-- Name: po_invoices po_invoices_po_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_invoices
    ADD CONSTRAINT po_invoices_po_id_fkey FOREIGN KEY (po_id) REFERENCES public.purchase_orders(id) ON DELETE SET NULL;


--
-- Name: po_line_items po_line_items_po_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.po_line_items
    ADD CONSTRAINT po_line_items_po_id_fkey FOREIGN KEY (po_id) REFERENCES public.purchase_orders(id) ON DELETE CASCADE;


--
-- Name: processing_errors processing_errors_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.processing_errors
    ADD CONSTRAINT processing_errors_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE SET NULL;


--
-- Name: tickets tickets_email_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.tickets
    ADD CONSTRAINT tickets_email_id_fkey FOREIGN KEY (email_id) REFERENCES public.email_messages(id) ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

\unrestrict Ws2fS9xEX2g7dSrFzPuEzICjoElP7Z1MeHUgc9gSS1B3bgxuhSM9SRLAdVKQTds

