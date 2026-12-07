-- RIZ9I finance v2. Review on PostgreSQL clone before authorizing deployment.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';
SET LOCAL search_path = pg_catalog, public;
SELECT pg_advisory_xact_lock(20261207, 2);

-- Width changes cannot be performed while these legacy views depend on the columns.
-- Capture definitions, comments and ACLs; no CASCADE. Unknown dependents abort.
CREATE TEMP TABLE rz_legacy_views ON COMMIT DROP AS
SELECT names.ordinality AS position, c.relname AS name, c.relowner AS owner_oid,
       pg_get_viewdef(c.oid) AS definition, obj_description(c.oid, 'pg_class') AS comment,
       coalesce(c.relacl, acldefault('r', c.relowner)) AS acl
FROM unnest(ARRAY['v_transactions_detail','v_kpi_mensuel','v_kpi_global',
                  'v_categories_mensuel','v_commandes']) WITH ORDINALITY AS names(name, ordinality)
JOIN pg_namespace n ON n.nspname = 'public'
JOIN pg_class c ON c.relnamespace = n.oid AND c.relname = names.name
WHERE c.relkind = 'v' AND c.reloptions = ARRAY['security_invoker=true']
  AND NOT EXISTS (SELECT 1 FROM pg_attribute a WHERE a.attrelid=c.oid AND a.attacl IS NOT NULL);

DO $$
DECLARE item record;
BEGIN
    IF (SELECT count(*) FROM pg_temp.rz_legacy_views) <> 5 OR EXISTS (
        SELECT 1 FROM pg_temp.rz_legacy_views v, LATERAL aclexplode(v.acl) a
        WHERE pg_get_userbyid(v.owner_oid) <> current_user OR a.grantor <> v.owner_oid
    ) THEN
        RAISE EXCEPTION 'Unexpected legacy view properties or ACLs. Review before running.';
    END IF;

    IF (SELECT count(*) FROM information_schema.columns
        WHERE table_schema = 'public' AND numeric_precision = 10 AND numeric_scale = 2
          AND (table_name, column_name) IN (
              ('transactions','amount_tnd'), ('orders','order_amount_tnd'),
              ('orders','customer_advance_tnd'), ('order_costs','estimated_cost_tnd'),
              ('order_costs','actual_cost_tnd'), ('order_costs','own_contribution_tnd')
          )) <> 6 THEN
        RAISE EXCEPTION 'Original TND columns differ from the audited schema.';
    END IF;

    FOR item IN SELECT name FROM pg_temp.rz_legacy_views ORDER BY position DESC LOOP
        EXECUTE format('DROP VIEW public.%I RESTRICT', item.name);
    END LOOP;
END;
$$;

CREATE SCHEMA riz9i_finance;
REVOKE ALL ON SCHEMA riz9i_finance FROM PUBLIC;
ALTER DEFAULT PRIVILEGES IN SCHEMA riz9i_finance REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

-- Numeric without typmod avoids PostgreSQL rounding the input before the check.
-- Keep eight integral digits and accept at most three significant fractional digits.
CREATE FUNCTION riz9i_finance.valid_tnd(value numeric)
RETURNS boolean LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
SET search_path = pg_catalog
AS $$ SELECT value BETWEEN 0 AND 99999999.999 AND value = trunc(value, 3) $$;

CREATE TABLE riz9i_finance.parties (
    party_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL REFERENCES public.clients(user_id),
    party_type text NOT NULL CHECK (party_type IN ('Supplier','Customer','Both')),
    display_name varchar(200) NOT NULL CHECK (btrim(display_name) <> ''),
    description text,
    UNIQUE (user_id, party_id)
);

ALTER TABLE public.orders
    ALTER COLUMN order_amount_tnd TYPE numeric,
    ALTER COLUMN customer_advance_tnd TYPE numeric,
    ADD CONSTRAINT rz_orders_tnd CHECK (
        riz9i_finance.valid_tnd(order_amount_tnd)
        AND riz9i_finance.valid_tnd(customer_advance_tnd)
    ),
    ADD COLUMN advance_history_verified_at timestamptz,
    ADD CONSTRAINT rz_orders_user_pair UNIQUE (user_id, order_id);

ALTER TABLE public.order_costs
    ALTER COLUMN estimated_cost_tnd TYPE numeric,
    ALTER COLUMN actual_cost_tnd TYPE numeric,
    ALTER COLUMN own_contribution_tnd TYPE numeric,
    ADD CONSTRAINT rz_order_costs_tnd CHECK (
        (estimated_cost_tnd IS NULL OR riz9i_finance.valid_tnd(estimated_cost_tnd))
        AND (actual_cost_tnd IS NULL OR riz9i_finance.valid_tnd(actual_cost_tnd))
        AND riz9i_finance.valid_tnd(own_contribution_tnd)
    );

ALTER TABLE public.transactions
    ALTER COLUMN amount_tnd TYPE numeric,
    ADD CONSTRAINT rz_transactions_tnd CHECK (riz9i_finance.valid_tnd(amount_tnd)),
    ADD COLUMN invoice_reference varchar(160) CHECK (btrim(invoice_reference) <> ''),
    ADD COLUMN counterparty_id bigint,
    ADD COLUMN counterparty_name varchar(200) CHECK (btrim(counterparty_name) <> ''),
    ADD COLUMN description text,
    ADD COLUMN due_date date,
    ADD COLUMN request_key uuid,
    ADD COLUMN payment_history_verified_at timestamptz,
    ADD COLUMN recorded_paid_tnd numeric NOT NULL DEFAULT 0,
    ADD CONSTRAINT rz_transactions_payment_bound CHECK (
        riz9i_finance.valid_tnd(recorded_paid_tnd) AND recorded_paid_tnd <= amount_tnd
        AND (recorded_paid_tnd = 0 OR confirmation_status = 'Confirmed')
    ),
    ADD CONSTRAINT rz_transactions_user_pair UNIQUE (user_id, transaction_id),
    ADD CONSTRAINT rz_transactions_order_owner_fk FOREIGN KEY (user_id, order_id)
        REFERENCES public.orders(user_id, order_id),
    ADD CONSTRAINT rz_transactions_party_fk FOREIGN KEY (user_id, counterparty_id)
        REFERENCES riz9i_finance.parties(user_id, party_id);

CREATE UNIQUE INDEX rz_transactions_request_key ON public.transactions(user_id, request_key)
    WHERE request_key IS NOT NULL;
CREATE INDEX rz_transactions_duplicate_match
    ON public.transactions(user_id, transaction_type, amount_tnd, transaction_date, category_id);
CREATE INDEX rz_transactions_invoice_match
    ON public.transactions(user_id, lower(btrim(invoice_reference)))
    WHERE invoice_reference IS NOT NULL;
CREATE INDEX rz_transactions_order_lookup ON public.transactions(user_id, order_id)
    WHERE order_id IS NOT NULL;

CREATE TABLE riz9i_finance.payments (
    payment_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id integer NOT NULL,
    transaction_id integer NOT NULL,
    request_key uuid NOT NULL,
    payment_date date NOT NULL,
    amount_tnd numeric NOT NULL CHECK (amount_tnd > 0 AND riz9i_finance.valid_tnd(amount_tnd)),
    payment_method text CHECK (payment_method IN ('Cash','BankTransfer','Card','Cheque','MobileWallet','Other')),
    payment_kind text NOT NULL DEFAULT 'Settlement' CHECK (payment_kind IN ('Advance','Settlement')),
    external_reference varchar(160),
    note text,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (user_id, transaction_id)
        REFERENCES public.transactions(user_id, transaction_id) ON DELETE RESTRICT,
    UNIQUE (user_id, request_key)
);
CREATE INDEX rz_payments_transaction ON riz9i_finance.payments(user_id, transaction_id, payment_date);

-- AFTER INSERT runs only for rows actually inserted, including under ON CONFLICT.
-- The guarded atomic update serializes concurrent payments against the same invoice.
-- A future ledger writer does not need write permission on the parent counter.
-- Only this trigger executes as the migration owner, with a fixed search_path.
CREATE FUNCTION riz9i_finance.apply_payment()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
    UPDATE public.transactions
    SET recorded_paid_tnd = recorded_paid_tnd + NEW.amount_tnd
    WHERE transaction_id = NEW.transaction_id AND user_id = NEW.user_id
      AND confirmation_status = 'Confirmed'
      AND recorded_paid_tnd + NEW.amount_tnd <= amount_tnd;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Unknown/unconfirmed transaction or payment exceeds its amount'
            USING ERRCODE = '23514';
    END IF;
    RETURN NULL;
END;
$$;
CREATE TRIGGER rz_apply_payment AFTER INSERT ON riz9i_finance.payments
FOR EACH ROW EXECUTE FUNCTION riz9i_finance.apply_payment();

CREATE FUNCTION riz9i_finance.protect_payment()
RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    RAISE EXCEPTION 'Payments are append-only' USING ERRCODE = '23514';
END;
$$;
CREATE TRIGGER rz_protect_payment BEFORE UPDATE OR DELETE ON riz9i_finance.payments
FOR EACH ROW EXECUTE FUNCTION riz9i_finance.protect_payment();

CREATE FUNCTION riz9i_finance.protect_transaction()
RETURNS trigger LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        IF NEW.recorded_paid_tnd <> 0 THEN
            RAISE EXCEPTION 'A new transaction has no recorded payments' USING ERRCODE = '23514';
        END IF;
    ELSIF TG_OP = 'DELETE' THEN
        IF OLD.request_key IS NOT NULL THEN
            RAISE EXCEPTION 'A keyed transaction cannot be deleted' USING ERRCODE = '23514';
        END IF;
        RETURN OLD;
    ELSE
        IF OLD.request_key IS NOT NULL AND (
            NEW.request_key IS DISTINCT FROM OLD.request_key OR NEW.user_id <> OLD.user_id
        ) THEN
            RAISE EXCEPTION 'Transaction request identity is immutable' USING ERRCODE = '23514';
        END IF;
        IF NEW.recorded_paid_tnd IS DISTINCT FROM OLD.recorded_paid_tnd AND pg_trigger_depth() < 2 THEN
            RAISE EXCEPTION 'Change recorded payments through the ledger' USING ERRCODE = '23514';
        END IF;
        IF OLD.recorded_paid_tnd > 0 AND (
            NEW.transaction_type <> OLD.transaction_type OR NEW.order_id IS DISTINCT FROM OLD.order_id
        ) THEN
            RAISE EXCEPTION 'Cannot reassign a transaction with recorded payments' USING ERRCODE = '23514';
        END IF;
    END IF;
    RETURN NEW;
END;
$$;
CREATE TRIGGER rz_protect_transaction BEFORE INSERT OR UPDATE OR DELETE ON public.transactions
FOR EACH ROW EXECUTE FUNCTION riz9i_finance.protect_transaction();

ALTER TABLE public.evidence
    ADD CONSTRAINT rz_evidence_transaction_pair UNIQUE (evidence_id, transaction_id);

-- Storage objects are provisioned separately via Supabase Storage API.
-- The object key is opaque and scoped to the owner/transaction.
CREATE TABLE riz9i_finance.evidence_files (
    file_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    evidence_id integer NOT NULL,
    transaction_id integer NOT NULL,
    user_id integer NOT NULL,
    bucket_id text NOT NULL DEFAULT 'riz9i-justificatifs-v2'
        CHECK (bucket_id = 'riz9i-justificatifs-v2'),
    object_key text GENERATED ALWAYS AS
        (user_id::text || '/' || transaction_id::text || '/' || file_id::text) STORED,
    original_filename varchar(255) NOT NULL CHECK (btrim(original_filename) <> ''),
    content_type text NOT NULL CHECK (content_type IN ('application/pdf','image/jpeg','image/png')),
    size_bytes bigint NOT NULL CHECK (size_bytes BETWEEN 1 AND 10485760),
    sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    uploaded_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (evidence_id, transaction_id)
        REFERENCES public.evidence(evidence_id, transaction_id) ON DELETE RESTRICT,
    FOREIGN KEY (user_id, transaction_id)
        REFERENCES public.transactions(user_id, transaction_id) ON DELETE RESTRICT,
    UNIQUE (bucket_id, object_key)
);
CREATE INDEX rz_evidence_files_transaction ON riz9i_finance.evidence_files(user_id, transaction_id);
ALTER TABLE riz9i_finance.parties ENABLE ROW LEVEL SECURITY;
ALTER TABLE riz9i_finance.payments ENABLE ROW LEVEL SECURITY;
ALTER TABLE riz9i_finance.evidence_files ENABLE ROW LEVEL SECURITY;

DO $$
DECLARE item record; permission record;
BEGIN
    FOR item IN SELECT * FROM pg_temp.rz_legacy_views ORDER BY position LOOP
        EXECUTE format('CREATE VIEW public.%I WITH (security_invoker=true) AS %s', item.name, item.definition);
        EXECUTE format('COMMENT ON VIEW public.%I IS %L', item.name, item.comment);
        FOR permission IN
            SELECT DISTINCT a.grantee FROM pg_class c
            JOIN pg_namespace n ON n.oid=c.relnamespace
            CROSS JOIN LATERAL aclexplode(c.relacl) a
            WHERE n.nspname='public' AND c.relname=item.name AND a.grantee<>item.owner_oid
        LOOP
            EXECUTE format('REVOKE ALL ON public.%I FROM %s', item.name,
                CASE WHEN permission.grantee=0 THEN 'PUBLIC'
                     ELSE quote_ident(pg_get_userbyid(permission.grantee)) END);
        END LOOP;
        FOR permission IN SELECT * FROM aclexplode(item.acl) WHERE grantee<>item.owner_oid LOOP
            EXECUTE format('GRANT %s ON public.%I TO %s%s', permission.privilege_type, item.name,
                CASE WHEN permission.grantee=0 THEN 'PUBLIC'
                     ELSE quote_ident(pg_get_userbyid(permission.grantee)) END,
                CASE WHEN permission.is_grantable THEN ' WITH GRANT OPTION' ELSE '' END);
        END LOOP;
    END LOOP;
END;
$$;

-- Mon argent and advisor detail. Payment statuses from the old schema are
-- shown as historical declarations; only the ledger supplies cash amounts.
CREATE VIEW riz9i_finance.v_transactions WITH (security_invoker=true) AS
SELECT t.transaction_id, t.user_id, t.transaction_date, t.due_date, t.transaction_type,
       t.category_id, c.category_name, t.amount_tnd, t.order_id, t.input_source,
       t.invoice_reference, t.counterparty_id, coalesce(t.counterparty_name, p.display_name) AS counterparty_name,
       p.party_type, t.description, t.confirmation_status, t.payment_status AS legacy_payment_status,
       t.evidence_status AS legacy_evidence_status,
       t.payment_history_verified_at,
       CASE WHEN t.recorded_paid_tnd > 0 OR t.payment_history_verified_at IS NOT NULL
            THEN t.recorded_paid_tnd END AS known_paid_tnd,
       CASE WHEN t.payment_history_verified_at IS NOT NULL
            THEN t.amount_tnd - t.recorded_paid_tnd END AS remaining_tnd,
       CASE WHEN t.payment_history_verified_at IS NULL THEN 'Unknown'
            WHEN t.recorded_paid_tnd = 0 THEN 'Unpaid'
            WHEN t.recorded_paid_tnd = t.amount_tnd THEN 'Paid'
            ELSE 'Partial' END AS settlement_status,
       CASE WHEN t.due_date IS NOT NULL AND t.payment_history_verified_at IS NOT NULL
            THEN t.due_date < current_date AND t.recorded_paid_tnd < t.amount_tnd END AS is_overdue,
       EXISTS (SELECT 1 FROM public.evidence e WHERE e.transaction_id=t.transaction_id) AS has_evidence_record,
       EXISTS (SELECT 1 FROM riz9i_finance.evidence_files f WHERE f.user_id=t.user_id
               AND f.transaction_id=t.transaction_id) AS has_private_file
FROM public.transactions t
JOIN public.categories c USING (category_id)
LEFT JOIN riz9i_finance.parties p ON p.user_id=t.user_id AND p.party_id=t.counterparty_id;

-- Dates are payment dates, independently of invoice recognition dates.
CREATE VIEW riz9i_finance.v_cash_monthly WITH (security_invoker=true) AS
SELECT p.user_id, date_trunc('month', p.payment_date::timestamp)::date AS month_start,
       sum(p.amount_tnd) FILTER (WHERE t.transaction_type='Income') AS cash_received_known_tnd,
       sum(p.amount_tnd) FILTER (WHERE t.transaction_type='Expense') AS cash_paid_known_tnd,
       count(*) AS recorded_payments
FROM riz9i_finance.payments p
JOIN public.transactions t USING (user_id, transaction_id)
WHERE t.confirmation_status='Confirmed'
GROUP BY 1, 2;

CREATE VIEW riz9i_finance.v_financial_summary WITH (security_invoker=true) AS
SELECT user_id, month_start,
       sum(amount_tnd) FILTER (WHERE confirmation_status='Confirmed' AND transaction_type='Income')
           AS recorded_sales_tnd,
       sum(amount_tnd) FILTER (WHERE confirmation_status='Confirmed' AND transaction_type='Expense')
           AS recorded_expenses_tnd,
       sum(remaining_tnd) FILTER (WHERE confirmation_status='Confirmed' AND transaction_type='Income')
           AS receivables_known_tnd,
       sum(remaining_tnd) FILTER (WHERE confirmation_status='Confirmed' AND transaction_type='Expense')
           AS payables_known_tnd,
       count(*) FILTER (WHERE confirmation_status='Confirmed' AND remaining_tnd IS NULL
                         AND transaction_type='Income') AS receivables_unknown_count,
       count(*) FILTER (WHERE confirmation_status='Confirmed' AND remaining_tnd IS NULL
                         AND transaction_type='Expense') AS payables_unknown_count,
       count(*) FILTER (WHERE confirmation_status='Confirmed' AND has_evidence_record) AS confirmed_with_evidence,
       count(*) FILTER (WHERE confirmation_status='Confirmed' AND has_private_file) AS confirmed_with_private_file,
       count(*) FILTER (WHERE confirmation_status='Confirmed') AS confirmed_count,
       count(*) FILTER (WHERE confirmation_status='Pending') AS pending_count
FROM (
    SELECT t.*, date_trunc('month', transaction_date::timestamp)::date AS month_start
    FROM riz9i_finance.v_transactions t
) monthly
GROUP BY GROUPING SETS ((user_id, month_start), (user_id));

CREATE VIEW riz9i_finance.v_dashboard_monthly WITH (security_invoker=true) AS
SELECT coalesce(s.user_id,c.user_id) AS user_id,
       coalesce(s.month_start,c.month_start) AS month_start,
       s.recorded_sales_tnd, s.recorded_expenses_tnd, s.receivables_known_tnd,
       s.payables_known_tnd, s.receivables_unknown_count, s.payables_unknown_count,
       s.confirmed_with_evidence, s.confirmed_with_private_file,
       s.confirmed_count, s.pending_count,
       c.cash_received_known_tnd, c.cash_paid_known_tnd, c.recorded_payments
FROM (SELECT * FROM riz9i_finance.v_financial_summary WHERE month_start IS NOT NULL) s
FULL JOIN riz9i_finance.v_cash_monthly c USING (user_id, month_start);

CREATE VIEW riz9i_finance.v_microfinance_evidence WITH (security_invoker=true) AS
SELECT t.user_id, count(*) AS recorded_transactions,
       count(*) FILTER (WHERE t.confirmation_status='Confirmed') AS confirmed_transactions,
       count(DISTINCT date_trunc('month',t.transaction_date::timestamp))
           FILTER (WHERE t.confirmation_status='Confirmed' AND t.transaction_type='Income') AS active_sales_months,
       sum(t.amount_tnd) FILTER (WHERE t.confirmation_status='Confirmed' AND t.transaction_type='Income')
           AS recorded_sales_tnd,
       sum(t.amount_tnd) FILTER (WHERE t.confirmation_status='Confirmed' AND t.transaction_type='Expense')
           AS recorded_expenses_tnd,
       count(*) FILTER (WHERE t.confirmation_status='Confirmed'
                         AND t.payment_history_verified_at IS NOT NULL) AS confirmed_with_payment_history,
       count(*) FILTER (WHERE t.confirmation_status='Confirmed' AND t.has_evidence_record) AS confirmed_with_evidence,
       count(*) FILTER (WHERE t.confirmation_status='Confirmed' AND t.has_private_file) AS confirmed_with_private_file
FROM riz9i_finance.v_transactions t
WHERE t.transaction_date >= (date_trunc('month',current_date::timestamp) - interval '11 months')::date
  AND t.transaction_date <= current_date
GROUP BY t.user_id;

CREATE VIEW riz9i_finance.v_twin_orders WITH (security_invoker=true) AS
SELECT o.order_id, o.user_id, o.customer_id, c.customer_name, o.order_date,
       o.expected_delivery_date, o.order_status, o.order_amount_tnd,
       o.customer_advance_tnd AS legacy_declared_advance_tnd,
       a.recorded_advance_tnd,
       CASE WHEN o.advance_history_verified_at IS NOT NULL
            THEN coalesce(a.recorded_advance_tnd,0) END AS verified_advance_tnd,
       k.cost_rows, k.known_cost_tnd, k.own_contribution_tnd, k.cost_is_estimated,
       CASE WHEN k.known_cost_tnd IS NOT NULL AND k.own_contribution_tnd IS NOT NULL
                  AND o.advance_history_verified_at IS NOT NULL
            THEN greatest(0, k.known_cost_tnd - k.own_contribution_tnd - coalesce(a.recorded_advance_tnd,0))
       END AS funding_need_tnd
FROM public.orders o
LEFT JOIN public.customers c USING (customer_id)
LEFT JOIN LATERAL (
    SELECT count(*) AS cost_rows,
           CASE WHEN count(*)=1 THEN max(coalesce(actual_cost_tnd,estimated_cost_tnd)) END AS known_cost_tnd,
           CASE WHEN count(*)=1 THEN max(own_contribution_tnd) END AS own_contribution_tnd,
           CASE WHEN count(*)=1 THEN bool_or(actual_cost_tnd IS NULL AND estimated_cost_tnd IS NOT NULL)
           END AS cost_is_estimated
    FROM public.order_costs WHERE order_id=o.order_id
) k ON true
LEFT JOIN LATERAL (
    SELECT sum(p.amount_tnd) AS recorded_advance_tnd
    FROM public.transactions t
    JOIN riz9i_finance.payments p USING (user_id, transaction_id)
    WHERE t.user_id=o.user_id AND t.order_id=o.order_id
      AND t.transaction_type='Income' AND t.confirmation_status='Confirmed'
      AND p.payment_kind='Advance'
) a ON true;

-- Candidates are suggestions, never a uniqueness constraint or a delete operation.
CREATE VIEW riz9i_finance.v_duplicate_candidates WITH (security_invoker=true) AS
SELECT a.user_id, a.transaction_id AS transaction_a, b.transaction_id AS transaction_b,
       a.input_source AS source_a, b.input_source AS source_b,
       CASE WHEN match.same_ref AND match.same_party THEN 'reference_party'
            WHEN match.same_ref THEN 'reference'
            ELSE 'same_amount_date_category' END AS match_reason
FROM public.transactions a
JOIN public.transactions b ON b.user_id=a.user_id AND a.transaction_id<b.transaction_id
    AND a.transaction_type=b.transaction_type
CROSS JOIN LATERAL (
    SELECT coalesce(lower(btrim(a.invoice_reference))=lower(btrim(b.invoice_reference)),false) AS same_ref,
           (a.counterparty_id IS NOT NULL AND a.counterparty_id=b.counterparty_id) IS TRUE
               AS same_party
) match
WHERE match.same_ref
   OR (a.amount_tnd=b.amount_tnd AND a.category_id=b.category_id AND a.transaction_date=b.transaction_date
       AND (a.invoice_reference IS NULL OR b.invoice_reference IS NULL));

-- No browser role gets access to the new schema or its objects.
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA riz9i_finance FROM PUBLIC;
DO $$
DECLARE role_name text;
BEGIN
    FOR role_name IN SELECT rolname FROM pg_roles
                     WHERE rolname IN ('anon','authenticated','service_role') LOOP
        EXECUTE format('REVOKE ALL ON SCHEMA riz9i_finance FROM %I', role_name);
        EXECUTE format('REVOKE ALL ON ALL TABLES IN SCHEMA riz9i_finance FROM %I', role_name);
        EXECUTE format('REVOKE ALL ON ALL SEQUENCES IN SCHEMA riz9i_finance FROM %I', role_name);
        EXECUTE format('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA riz9i_finance FROM %I', role_name);
    END LOOP;
END;
$$;

COMMIT;
