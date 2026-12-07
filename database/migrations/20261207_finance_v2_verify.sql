-- Read-only smoke check to run immediately after applying finance_v2_up.sql.
BEGIN READ ONLY;
SET LOCAL statement_timeout = '30s';
SET LOCAL plpgsql.check_asserts = on;

DO $$
DECLARE
    browser_role record;
BEGIN
    ASSERT current_setting('server_version_num')::int >= 170000,
        'This production verification expects PostgreSQL 17 or later';
    ASSERT (
        SELECT count(*) = 3 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='riz9i_finance' AND c.relkind='r' AND c.relrowsecurity
    ), 'Missing RLS on a finance table';
    ASSERT (
        SELECT count(*) = 7 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='riz9i_finance' AND c.relkind='v'
          AND c.reloptions @> ARRAY['security_invoker=true']
    ), 'Missing security-invoker finance view';
    ASSERT NOT EXISTS (
        SELECT 1 FROM pg_constraint c
        WHERE (c.connamespace='riz9i_finance'::regnamespace OR c.conname LIKE 'rz_%')
          AND NOT c.convalidated
    ), 'Unvalidated constraint';
    ASSERT NOT EXISTS (
        SELECT 1 FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
        WHERE (c.relnamespace='riz9i_finance'::regnamespace OR c.relname LIKE 'rz_%')
          AND NOT (i.indisready AND i.indisvalid)
    ), 'Invalid finance index';
    ASSERT NOT EXISTS (
        SELECT 1 FROM unnest(ARRAY[
            'public.rz_transactions_request_key', 'public.rz_transactions_duplicate_match',
            'public.rz_transactions_invoice_match', 'public.rz_transactions_order_lookup',
            'riz9i_finance.rz_payments_transaction', 'riz9i_finance.rz_evidence_files_transaction'
        ]) expected(index_name) WHERE to_regclass(index_name) IS NULL
    ), 'Missing finance index';
    ASSERT (
        SELECT count(*)=4 FROM pg_constraint c
        WHERE c.connamespace='riz9i_finance'::regnamespace AND c.contype='f'
    ) AND (
        SELECT count(*)=2 FROM pg_constraint c
        WHERE c.conrelid='public.transactions'::regclass AND c.contype='f'
          AND c.conname IN ('rz_transactions_order_owner_fk','rz_transactions_party_fk')
    ), 'Missing finance foreign key';
    ASSERT (
        SELECT prosecdef FROM pg_proc
        WHERE oid='riz9i_finance.apply_payment()'::regprocedure
    ), 'Payment trigger requires a fixed definer role';
    ASSERT riz9i_finance.valid_tnd(99999999.999)
       AND NOT riz9i_finance.valid_tnd(100000000)
       AND NOT riz9i_finance.valid_tnd(1.0001), 'Invalid TND bounds';
    ASSERT NOT EXISTS (
        SELECT 1 FROM public.transactions t
        LEFT JOIN (
            SELECT user_id,transaction_id,sum(amount_tnd) AS total
            FROM riz9i_finance.payments GROUP BY 1,2
        ) p USING (user_id,transaction_id)
        WHERE t.recorded_paid_tnd IS DISTINCT FROM coalesce(p.total,0)
    ), 'Recorded payment counter differs from ledger';
    FOR browser_role IN SELECT oid, rolname FROM pg_roles
                        WHERE rolname IN ('anon','authenticated','service_role') LOOP
        ASSERT NOT has_schema_privilege(browser_role.oid,'riz9i_finance','USAGE'),
            'Unexpected API role access to finance schema';
        ASSERT NOT EXISTS (
            SELECT 1 FROM pg_proc p WHERE p.pronamespace='riz9i_finance'::regnamespace
              AND has_function_privilege(browser_role.oid,p.oid,'EXECUTE')
        ), 'Unexpected API role execute privilege on finance function';
    END LOOP;
END;
$$;

SELECT count(*) AS transactions,
       count(*) FILTER (WHERE legacy_payment_status='Partial') AS legacy_partial,
       count(*) FILTER (WHERE legacy_payment_status='Partial'
                        AND known_paid_tnd IS NULL AND remaining_tnd IS NULL) AS legacy_partial_unknown
FROM riz9i_finance.v_transactions;

SELECT (SELECT count(*) FROM public.evidence) AS legacy_evidence,
       (SELECT count(*) FROM public.orders) AS orders,
       (SELECT count(*) FROM public.order_costs) AS order_costs,
       (SELECT count(*) FROM riz9i_finance.payments) AS payment_entries,
       (SELECT count(*) FROM riz9i_finance.evidence_files) AS private_file_records;

ROLLBACK;
