-- Optional SQL rollback BEFORE any new-format data is written.
-- Otherwise roll back the application only and retain the expanded schema/data.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';
SET LOCAL search_path = pg_catalog, public;
SELECT pg_advisory_xact_lock(20261207, 2);

LOCK TABLE public.transactions, public.orders, public.order_costs, public.evidence,
    riz9i_finance.payments, riz9i_finance.evidence_files, riz9i_finance.parties
    IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM riz9i_finance.payments)
       OR EXISTS (SELECT 1 FROM riz9i_finance.parties)
       OR EXISTS (SELECT 1 FROM riz9i_finance.evidence_files)
       OR EXISTS (
           SELECT 1 FROM public.transactions
           WHERE amount_tnd <> trunc(amount_tnd,2) OR invoice_reference IS NOT NULL
              OR counterparty_id IS NOT NULL OR counterparty_name IS NOT NULL OR description IS NOT NULL
              OR due_date IS NOT NULL OR request_key IS NOT NULL
              OR payment_history_verified_at IS NOT NULL OR recorded_paid_tnd<>0
       )
       OR EXISTS (
           SELECT 1 FROM public.orders
           WHERE advance_history_verified_at IS NOT NULL OR order_amount_tnd<>trunc(order_amount_tnd,2)
              OR customer_advance_tnd<>trunc(customer_advance_tnd,2)
       )
       OR EXISTS (
           SELECT 1 FROM public.order_costs
           WHERE estimated_cost_tnd<>trunc(estimated_cost_tnd,2)
              OR actual_cost_tnd<>trunc(actual_cost_tnd,2)
              OR own_contribution_tnd<>trunc(own_contribution_tnd,2)
       ) THEN
        RAISE EXCEPTION 'Database rollback refused: v2 data exists. Preserve it and roll back application only.';
    END IF;
END;
$$;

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


    FOR item IN SELECT name FROM pg_temp.rz_legacy_views ORDER BY position DESC LOOP
        EXECUTE format('DROP VIEW public.%I RESTRICT', item.name);
    END LOOP;
END;
$$;

DROP VIEW riz9i_finance.v_dashboard_monthly RESTRICT;
DROP VIEW riz9i_finance.v_microfinance_evidence RESTRICT;
DROP VIEW riz9i_finance.v_twin_orders RESTRICT;
DROP VIEW riz9i_finance.v_duplicate_candidates RESTRICT;
DROP VIEW riz9i_finance.v_cash_monthly RESTRICT;
DROP VIEW riz9i_finance.v_financial_summary RESTRICT;
DROP VIEW riz9i_finance.v_transactions RESTRICT;

DROP TRIGGER rz_protect_transaction ON public.transactions;
DROP TABLE riz9i_finance.evidence_files RESTRICT;
DROP TABLE riz9i_finance.payments RESTRICT;
DROP FUNCTION riz9i_finance.apply_payment() RESTRICT;
DROP FUNCTION riz9i_finance.protect_payment() RESTRICT;
DROP FUNCTION riz9i_finance.protect_transaction() RESTRICT;

DROP INDEX public.rz_transactions_request_key;
DROP INDEX public.rz_transactions_duplicate_match;
DROP INDEX public.rz_transactions_invoice_match;
DROP INDEX public.rz_transactions_order_lookup;
ALTER TABLE public.transactions
    DROP CONSTRAINT rz_transactions_tnd,
    DROP CONSTRAINT rz_transactions_payment_bound,
    DROP CONSTRAINT rz_transactions_user_pair,
    DROP CONSTRAINT rz_transactions_order_owner_fk,
    DROP CONSTRAINT rz_transactions_party_fk,
    DROP COLUMN invoice_reference,
    DROP COLUMN counterparty_id,
    DROP COLUMN counterparty_name,
    DROP COLUMN description,
    DROP COLUMN due_date,
    DROP COLUMN request_key,
    DROP COLUMN payment_history_verified_at,
    DROP COLUMN recorded_paid_tnd,
    ALTER COLUMN amount_tnd TYPE numeric(10,2);
ALTER TABLE public.orders
    DROP CONSTRAINT rz_orders_tnd,
    DROP CONSTRAINT rz_orders_user_pair,
    DROP COLUMN advance_history_verified_at,
    ALTER COLUMN order_amount_tnd TYPE numeric(10,2),
    ALTER COLUMN customer_advance_tnd TYPE numeric(10,2);
ALTER TABLE public.order_costs
    DROP CONSTRAINT rz_order_costs_tnd,
    ALTER COLUMN estimated_cost_tnd TYPE numeric(10,2),
    ALTER COLUMN actual_cost_tnd TYPE numeric(10,2),
    ALTER COLUMN own_contribution_tnd TYPE numeric(10,2);
ALTER TABLE public.evidence DROP CONSTRAINT rz_evidence_transaction_pair;
DROP TABLE riz9i_finance.parties RESTRICT;
DROP FUNCTION riz9i_finance.valid_tnd(numeric) RESTRICT;
DROP SCHEMA riz9i_finance RESTRICT;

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

COMMIT;
