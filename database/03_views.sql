-- =====================================================================
-- RIZ9I – Vues KPI (à exécuter après 01_schema.sql et 02_seed.sql)
-- Mêmes définitions que les mesures DAX du pack BI : seules les
-- transactions confirmées entrent dans les totaux.
-- Utilisables par le backend (FastAPI) et par Power BI.
-- security_invoker : la vue respecte les droits de celui qui la lit (Supabase).
-- =====================================================================

-- ---------- Transactions avec libellés et mois ----------
CREATE OR REPLACE VIEW v_transactions_detail WITH (security_invoker = true) AS
SELECT
    t.transaction_id,
    t.user_id,
    t.transaction_date,
    TO_CHAR(t.transaction_date, 'YYYY-MM')   AS mois,
    t.transaction_type,
    c.category_name                           AS categorie,
    t.amount_tnd,
    t.input_source,
    t.confirmation_status = 'Confirmed'       AS confirmee,
    t.evidence_status = 'DocumentSupported'   AS justificatif,
    t.payment_status,
    t.order_id
FROM transactions t
JOIN categories c ON c.category_id = t.category_id;

-- ---------- KPI par mois ----------
CREATE OR REPLACE VIEW v_kpi_mensuel WITH (security_invoker = true) AS
SELECT
    user_id,
    mois,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income')   AS revenus_confirmes,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Expense')  AS depenses_confirmees,
    COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'), 0)
      - COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Expense'), 0)
                                                                                AS solde_net,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'
                              AND payment_status = 'Paid')                      AS revenus_encaisses,
    -- Définition DAX : un paiement partiel est compté en entier comme non encaissé
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'
                              AND payment_status <> 'Paid')                     AS creances,
    COUNT(*)                                                                    AS nb_transactions,
    ROUND(AVG(confirmee::INT), 4)                                               AS taux_confirmation,
    ROUND(AVG(justificatif::INT), 4)                                            AS taux_justificatif
FROM v_transactions_detail
GROUP BY user_id, mois;

-- ---------- KPI sur toute la période ----------
CREATE OR REPLACE VIEW v_kpi_global WITH (security_invoker = true) AS
SELECT
    user_id,
    MIN(transaction_date)                                                       AS premiere_transaction,
    MAX(transaction_date)                                                       AS derniere_transaction,
    COUNT(DISTINCT mois)                                                        AS nb_mois_actifs,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income')    AS revenus_confirmes,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Expense')   AS depenses_confirmees,
    COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'), 0)
      - COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Expense'), 0)
                                                                                AS solde_net,
    ROUND(
      (COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'), 0)
       - COALESCE(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Expense'), 0))
      / NULLIF(SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'), 0)
    , 4)                                                                        AS marge_nette,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'
                              AND payment_status = 'Paid')                      AS revenus_encaisses,
    SUM(amount_tnd) FILTER (WHERE confirmee AND transaction_type = 'Income'
                              AND payment_status <> 'Paid')                     AS creances,
    COUNT(*)                                                                    AS nb_transactions,
    ROUND(AVG(confirmee::INT), 4)                                               AS taux_confirmation,
    ROUND(AVG(justificatif::INT), 4)                                            AS taux_justificatif
FROM v_transactions_detail
GROUP BY user_id;

-- ---------- Montants par catégorie et par mois ----------
CREATE OR REPLACE VIEW v_categories_mensuel WITH (security_invoker = true) AS
SELECT
    user_id,
    mois,
    transaction_type,
    categorie,
    SUM(amount_tnd) AS montant
FROM v_transactions_detail
WHERE confirmee
GROUP BY user_id, mois, transaction_type, categorie;

-- ---------- Commandes : marge et besoin de financement ----------
CREATE OR REPLACE VIEW v_commandes WITH (security_invoker = true) AS
SELECT
    o.order_id,
    o.user_id,
    cu.customer_name                                          AS client,
    o.order_date,
    o.expected_delivery_date,
    o.order_amount_tnd                                        AS montant,
    o.customer_advance_tnd                                    AS avance_client,
    COALESCE(oc.actual_cost_tnd, oc.estimated_cost_tnd)       AS cout,
    oc.actual_cost_tnd IS NULL                                AS cout_estime,
    oc.own_contribution_tnd                                   AS apport,
    o.order_amount_tnd - COALESCE(oc.actual_cost_tnd, oc.estimated_cost_tnd)
                                                              AS marge,
    ROUND((o.order_amount_tnd - COALESCE(oc.actual_cost_tnd, oc.estimated_cost_tnd))
          / NULLIF(o.order_amount_tnd, 0), 4)                 AS marge_pct,
    GREATEST(0, COALESCE(oc.actual_cost_tnd, oc.estimated_cost_tnd)
                - o.customer_advance_tnd - oc.own_contribution_tnd)
                                                              AS besoin_financement,
    o.order_status                                            AS statut
FROM orders o
LEFT JOIN customers   cu ON cu.customer_id = o.customer_id
LEFT JOIN order_costs oc ON oc.order_id    = o.order_id;
