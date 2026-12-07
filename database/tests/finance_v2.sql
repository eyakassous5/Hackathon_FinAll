-- For PostgreSQL disposable clone only. Assumes finance_v2_up.sql was applied.
BEGIN;
SET LOCAL plpgsql.check_asserts = on;

-- Temporary writer for the permission test only. This role and policy roll back.
CREATE ROLE rz_fixture_payment_writer NOLOGIN;
GRANT USAGE ON SCHEMA riz9i_finance TO rz_fixture_payment_writer;
GRANT INSERT ON riz9i_finance.payments TO rz_fixture_payment_writer;
GRANT USAGE ON SEQUENCE riz9i_finance.payments_payment_id_seq TO rz_fixture_payment_writer;
GRANT EXECUTE ON FUNCTION riz9i_finance.valid_tnd(numeric) TO rz_fixture_payment_writer;
CREATE POLICY rz_fixture_payment_insert ON riz9i_finance.payments
    FOR INSERT TO rz_fixture_payment_writer WITH CHECK (true);

DO $$
DECLARE
    owner_id integer;
    other_id integer;
    income_id integer;
    expense_id integer;
    t integer;
    duplicate_id integer;
    historical_id integer;
    pending_id integer;
    order_key integer;
    proof integer;
    writer_tx integer;
    party bigint;
    key uuid := gen_random_uuid();
    payment_key uuid := gen_random_uuid();
    bad uuid := gen_random_uuid();
    row_count integer;
BEGIN
    INSERT INTO public.clients(client_name) VALUES ('Finance v2 test owner') RETURNING user_id INTO owner_id;
    INSERT INTO public.clients(client_name) VALUES ('Finance v2 test other') RETURNING user_id INTO other_id;
    INSERT INTO public.categories(category_name,financial_type) VALUES ('Finance v2 sale','Income')
        RETURNING category_id INTO income_id;
    INSERT INTO public.categories(category_name,financial_type) VALUES ('Finance v2 expense','Expense')
        RETURNING category_id INTO expense_id;
    INSERT INTO riz9i_finance.parties(user_id,party_type,display_name)
        VALUES (owner_id,'Customer','Test customer') RETURNING party_id INTO party;
    INSERT INTO public.orders(user_id,order_amount_tnd,customer_advance_tnd)
        VALUES (owner_id,120.105,15) RETURNING order_id INTO order_key;
    INSERT INTO public.order_costs(order_id,estimated_cost_tnd,own_contribution_tnd)
        VALUES (order_key,91.001,1);
    INSERT INTO public.transactions(user_id,transaction_date,transaction_type,category_id,
        amount_tnd,input_source,confirmation_status,payment_status)
    VALUES (owner_id,'2026-12-01','Income',income_id,80,'Manual','Confirmed','Partial')
    RETURNING transaction_id INTO historical_id;
    INSERT INTO public.transactions(user_id,transaction_date,transaction_type,category_id,
        amount_tnd,input_source,confirmation_status,payment_status)
    VALUES (owner_id,'2026-12-01','Expense',expense_id,25,'Manual','Pending','Paid')
    RETURNING transaction_id INTO pending_id;

    INSERT INTO public.transactions(user_id,transaction_date,transaction_type,category_id,
        amount_tnd,input_source,confirmation_status,payment_status,order_id,counterparty_id,
        invoice_reference,counterparty_name,due_date,request_key)
    VALUES (owner_id,'2026-12-01','Income',income_id,120.105,'OCR','Confirmed','Pending',
            order_key,party,'INV-1','Snapshot customer','2026-12-25',key)
    RETURNING transaction_id INTO t;
    BEGIN
        INSERT INTO public.transactions(user_id,transaction_type,category_id,amount_tnd,input_source,request_key)
        VALUES (owner_id,'Income',income_id,120.105,'Voice',key);
        RAISE EXCEPTION 'Same request key incorrectly inserted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO public.transactions(user_id,transaction_type,category_id,amount_tnd,input_source)
        VALUES (owner_id,'Income',income_id,12.3456,'Manual');
        RAISE EXCEPTION 'Fourth fractional digit incorrectly accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO public.transactions(user_id,transaction_type,category_id,amount_tnd,input_source,counterparty_id)
        VALUES (other_id,'Income',income_id,23,'Manual',party);
        RAISE EXCEPTION 'Cross-tenant party incorrectly accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO public.transactions(user_id,transaction_type,category_id,amount_tnd,input_source,order_id)
        VALUES (other_id,'Income',income_id,23,'Manual',order_key);
        RAISE EXCEPTION 'Cross-tenant order incorrectly accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    INSERT INTO public.transactions(user_id,transaction_date,transaction_type,category_id,
        amount_tnd,input_source,invoice_reference,counterparty_id)
    VALUES (owner_id,'2026-12-01','Income',income_id,120.105,'Voice',' inv-1 ',party)
    RETURNING transaction_id INTO duplicate_id;
    ASSERT (SELECT match_reason FROM riz9i_finance.v_duplicate_candidates
            WHERE transaction_a=t AND transaction_b=duplicate_id) = 'reference_party';
    ASSERT (SELECT remaining_tnd IS NULL AND known_paid_tnd IS NULL AND legacy_payment_status='Partial'
            FROM riz9i_finance.v_transactions WHERE transaction_id=historical_id);
    ASSERT (SELECT funding_need_tnd IS NULL AND legacy_declared_advance_tnd=15
            FROM riz9i_finance.v_twin_orders WHERE order_id=order_key);

    INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,
        amount_tnd,payment_method,payment_kind)
    VALUES (owner_id,t,payment_key,'2027-01-02',40.001,'Cash','Advance');
    INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,amount_tnd)
    VALUES (owner_id,t,payment_key,'2027-01-02',40.001) ON CONFLICT (user_id,request_key) DO NOTHING;
    GET DIAGNOSTICS row_count = ROW_COUNT;
    ASSERT row_count = 0;
    ASSERT (SELECT known_paid_tnd=40.001 AND remaining_tnd IS NULL
            FROM riz9i_finance.v_transactions WHERE transaction_id=t);
    UPDATE public.transactions SET payment_history_verified_at=now() WHERE transaction_id=t;
    ASSERT (SELECT remaining_tnd=80.104 AND settlement_status='Partial'
            FROM riz9i_finance.v_transactions WHERE transaction_id=t);
    UPDATE public.orders SET advance_history_verified_at=now() WHERE order_id=order_key;
    ASSERT (SELECT funding_need_tnd=50.000 AND recorded_advance_tnd=40.001
            FROM riz9i_finance.v_twin_orders WHERE order_id=order_key);
    INSERT INTO public.order_costs(order_id,estimated_cost_tnd) VALUES (order_key,5);
    ASSERT (SELECT cost_rows=2 AND known_cost_tnd IS NULL AND funding_need_tnd IS NULL
            FROM riz9i_finance.v_twin_orders WHERE order_id=order_key);

    BEGIN
        INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,amount_tnd)
        VALUES (owner_id,pending_id,bad,'2027-01-02',4);
        RAISE EXCEPTION 'Unconfirmed payment incorrectly accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,amount_tnd)
        VALUES (owner_id,t,bad,'2027-01-02',80.105);
        RAISE EXCEPTION 'Overpayment incorrectly accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        UPDATE public.transactions SET recorded_paid_tnd=0 WHERE transaction_id=t;
        RAISE EXCEPTION 'Direct ledger overwrite incorrectly accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        DELETE FROM riz9i_finance.payments WHERE transaction_id=t;
        RAISE EXCEPTION 'Deletion of ledger payment incorrectly accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,amount_tnd,payment_method)
    VALUES (owner_id,t,bad,'2027-01-02',80.104,'BankTransfer');
    ASSERT (SELECT remaining_tnd=0 AND settlement_status='Paid'
            FROM riz9i_finance.v_transactions WHERE transaction_id=t);
    ASSERT (SELECT cash_received_known_tnd=120.105 AND recorded_payments=2
            FROM riz9i_finance.v_dashboard_monthly WHERE user_id=owner_id AND month_start='2027-01-01');
    ASSERT (SELECT receivables_unknown_count=1 AND receivables_known_tnd=0
            FROM riz9i_finance.v_financial_summary WHERE user_id=owner_id AND month_start IS NULL);
    ASSERT (SELECT amount_tnd=120.105 FROM public.v_transactions_detail WHERE transaction_id=t);

    INSERT INTO public.evidence(transaction_id,evidence_type) VALUES (t,'Invoice') RETURNING evidence_id INTO proof;
    ASSERT (SELECT has_evidence_record AND NOT has_private_file
            FROM riz9i_finance.v_transactions WHERE transaction_id=t);
    INSERT INTO riz9i_finance.evidence_files(evidence_id,transaction_id,user_id,original_filename,
        content_type,size_bytes,sha256)
    VALUES (proof,t,owner_id,'invoice.pdf','application/pdf',16,repeat('a',64));
    ASSERT (SELECT has_private_file FROM riz9i_finance.v_transactions WHERE transaction_id=t);
    BEGIN
        DELETE FROM public.evidence WHERE evidence_id=proof;
        RAISE EXCEPTION 'Deleting private archive metadata through evidence was allowed';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname='authenticated') THEN
        ASSERT NOT has_schema_privilege('authenticated','riz9i_finance','USAGE');
    END IF;
    INSERT INTO public.transactions(user_id,transaction_type,category_id,amount_tnd,input_source,confirmation_status)
        VALUES (owner_id,'Expense',expense_id,10.001,'Manual','Confirmed')
        RETURNING transaction_id INTO writer_tx;
    ASSERT NOT has_column_privilege('rz_fixture_payment_writer','public.transactions','recorded_paid_tnd','UPDATE');
    ASSERT NOT has_function_privilege('rz_fixture_payment_writer','riz9i_finance.apply_payment()','EXECUTE');
    SET LOCAL ROLE rz_fixture_payment_writer;
    INSERT INTO riz9i_finance.payments(user_id,transaction_id,request_key,payment_date,amount_tnd)
        VALUES (owner_id,writer_tx,gen_random_uuid(),CURRENT_DATE,1.001);
    RESET ROLE;
    ASSERT (SELECT recorded_paid_tnd=1.001 FROM public.transactions WHERE transaction_id=writer_tx);
END;
$$;

ROLLBACK;
