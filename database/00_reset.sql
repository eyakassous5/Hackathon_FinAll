-- =====================================================================
-- RIZ9I – Remise à zéro COMPLÈTE de la base
-- ATTENTION : supprime toutes les tables ET toutes les données,
-- y compris les transactions ajoutées par la voix ou l'OCR.
-- À n'utiliser que pour repartir de zéro, puis relancer 01, 02 et 03.
-- =====================================================================
DROP VIEW  IF EXISTS v_commandes, v_categories_mensuel, v_kpi_global, v_kpi_mensuel, v_transactions_detail;
DROP TABLE IF EXISTS evidence, transactions, order_costs, orders, customers, categories, clients CASCADE;
