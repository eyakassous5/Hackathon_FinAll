# Base de données RIZ9I (Supabase / PostgreSQL)

## Mise en place sur Supabase (≈ 10 minutes)

1. Créer un projet gratuit sur https://supabase.com (noter le mot de passe de la base).
2. Ouvrir **SQL Editor → New query**, puis coller et exécuter **dans cet ordre** :
   1. `01_schema.sql` : les tables
   2. `02_seed.sql` : les données de Baya (153 transactions, 6 commandes…)
   3. `03_views.sql` : les vues KPI
3. Vérifier dans **Table Editor** que les tables sont remplies.

Contrôle rapide dans le SQL Editor :

```sql
SELECT revenus_confirmes, depenses_confirmees, solde_net, marge_nette FROM v_kpi_global;
-- attendu : 42344.82 | 26531.36 | 15813.46 | 0.3734
```

`00_reset.sql` supprime **tout** (tables et données) pour repartir de zéro. À ne lancer
qu'en accord avec l'équipe : il efface aussi les transactions ajoutées par la voix ou l'OCR.

## Les tables

Types utilisés : `INT` (identifiants auto-incrémentés), `VARCHAR`, `DATE`, et `DECIMAL(10,2)`
pour les montants en dinars. Les anciens codes du fichier Excel deviennent des entiers :
`CL001` → 1, `CAT03` → 3, `ORD005` → 5, `TX0042` → 42, etc.

```
clients ─┬─< transactions >── categories
         │        │
         │        └─< evidence
         └─< orders >── customers
                │
                └─< order_costs
```

- `transactions` est la table centrale : les modules VOICE et OCR y écrivent.
  Son identifiant est un entier automatique (154, 155…) : pas besoin de le fournir.

  ```sql
  INSERT INTO transactions (user_id, transaction_type, category_id, amount_tnd, input_source)
  VALUES (1, 'Income', 1, 150, 'Voice');   -- Baya = user_id 1, « Ventes produits » = category_id 1
  -- date du jour, statut 'Pending' (à confirmer par Baya) et paiement 'Paid' par défaut
  ```

## Les vues (pour le backend et Power BI)

| Vue | Contenu |
|---|---|
| `v_transactions_detail` | Transactions avec le nom de la catégorie et le mois |
| `v_kpi_mensuel` | Revenus, dépenses, solde, encaissé, créances, taux de confirmation et de justificatifs, par mois |
| `v_kpi_global` | Les mêmes indicateurs sur toute la période, plus le nombre de mois actifs |
| `v_categories_mensuel` | Montants confirmés par catégorie et par mois |
| `v_commandes` | Commandes avec coût, marge et besoin de financement |

## Se connecter

Dans Supabase : bouton **Connect** en haut, puis **Session pooler** (compatible IPv4).
L'utilisateur est de la forme `postgres.<project-ref>`.

- **Backend FastAPI** : chaîne de connexion dans `.env` (variable `DATABASE_URL`), jamais dans le code.
- **Power BI** : Obtenir les données → Base de données PostgreSQL, avec l'hôte et le port
  du Session pooler, en mode Import.

## Sécurité

RLS (Row Level Security) est activé sur toutes les tables, sans règle : l'API publique de
Supabase (clé `anon`) ne peut ni lire ni écrire. Le backend et Power BI passent par
l'utilisateur `postgres` et gardent l'accès complet. Si le frontend doit un jour lire
Supabase directement, il faudra ajouter des règles (policies).

## Modifier les données de démo

Modifier les CSV de `backend/data/`, puis régénérer le fichier d'insertion :

```bash
python database/generate_seed.py
```
