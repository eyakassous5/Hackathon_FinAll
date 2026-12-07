-- Read-only production check. Run before and after the operational writer freeze.
BEGIN READ ONLY;
SET LOCAL statement_timeout = '15s';
SET LOCAL plpgsql.check_asserts = on;

DO $$
BEGIN
    ASSERT current_setting('server_version_num')::int >= 170000,
        'Expected a PostgreSQL version tested for finance v2';
    ASSERT to_regnamespace('riz9i_finance') IS NULL, 'Finance v2 already exists';
    ASSERT (
        SELECT count(*) = 7 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='r' AND c.relrowsecurity
          AND c.relname IN ('categories','clients','customers','orders','order_costs','transactions','evidence')
    ), 'Missing business table or RLS';
    ASSERT (
        SELECT count(*) = 5 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='v' AND c.reloptions=ARRAY['security_invoker=true']
          AND c.relname IN ('v_transactions_detail','v_kpi_mensuel','v_kpi_global','v_categories_mensuel','v_commandes')
          AND pg_get_userbyid(c.relowner)=current_user
    ), 'Unexpected legacy view properties or migration role';
    ASSERT NOT EXISTS (
        SELECT 1 FROM public.transactions t JOIN public.orders o USING(order_id)
        WHERE t.user_id<>o.user_id
    ), 'Cross-owner order reference';
END;
$$;

SELECT count(*) AS transactions,
       count(*) FILTER (WHERE payment_status='Partial') AS legacy_partial
FROM public.transactions;

SELECT (SELECT count(*) FROM public.evidence) AS legacy_evidence,
       (SELECT count(*) FROM public.orders) AS orders,
       (SELECT count(*) FROM public.order_costs) AS order_costs;

-- Zero is only a point-in-time observation. Confirm the freeze with each writer.
SELECT count(DISTINCT l.pid) AS sessions_with_write_locks_now
FROM pg_locks l JOIN pg_class c ON c.oid=l.relation
JOIN pg_namespace n ON n.oid=c.relnamespace
WHERE n.nspname='public' AND c.relname IN
    ('categories','clients','customers','orders','order_costs','transactions','evidence')
  AND l.granted AND l.pid<>pg_backend_pid()
  AND l.mode IN ('RowExclusiveLock','ShareRowExclusiveLock','AccessExclusiveLock');

SELECT rolname, has_table_privilege(oid,'public.transactions','TRUNCATE') AS legacy_can_truncate
FROM pg_roles WHERE rolname IN ('anon','authenticated','service_role') ORDER BY rolname;

ROLLBACK;
