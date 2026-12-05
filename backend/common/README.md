# Utiliser la base Supabase depuis les modules

Une seule base pour toute l'équipe, une seule porte d'entrée dans le code : `backend/common/`.

| Fichier | Rôle |
|---|---|
| `db.py` | Connexion à Supabase (lit `DATABASE_URL` dans `.env`) : `query()` pour lire, `execute()` pour écrire |
| `schemas.py` | Formats partagés : `TransactionCreate`, `TransactionOut`, `EvidenceCreate` |
| `transactions.py` | Opérations prêtes à l'emploi : créer, confirmer, supprimer, ajouter un justificatif |

## Réglage (une fois par personne)

Copier `.env.example` en `.env` et y mettre la chaîne Supabase (bouton **Connect → Session pooler**) :

```
DATABASE_URL=postgresql://postgres.xxxx:MOT_DE_PASSE@aws-0-....pooler.supabase.com:5432/postgres
```

`.env` ne va jamais sur GitHub (il est dans `.gitignore`).

## Le parcours d'une transaction

```
VOICE / OCR  ──create_transaction()──▶  transactions (Pending)
                                              │
Baya valide dans l'app ──confirm_transaction()┘──▶ (Confirmed) ──▶ dashboard, assistant, Power BI
OCR ──add_evidence()──▶ evidence + transaction marquée « DocumentSupported »
```

Seules les transactions **confirmées** comptent dans les totaux.

## Module VOICE : enregistrer ce que Baya a dit

Après Whisper + LLM, pour « اليوم بعت 3 ساكات بـ150 دينار وشريت قماش بـ60 دينار » :

```python
from backend.common.schemas import TransactionCreate
from backend.common.transactions import create_transaction, list_categories

# Donner au LLM la liste des catégories pour qu'il en choisisse une :
noms = [c["category_name"] for c in list_categories()]

vente = create_transaction(TransactionCreate(
    user_id=1, transaction_type="Income", category="Ventes produits",
    amount_tnd=150, input_source="Voice"))
achat = create_transaction(TransactionCreate(
    user_id=1, transaction_type="Expense", category="Matières premières",
    amount_tnd=60, input_source="Voice"))
# -> statut "Pending", date du jour par défaut ; renvoyer vente et achat au frontend pour confirmation
```

Une catégorie inconnue n'empêche pas l'enregistrement : elle devient « Ventes produits »
(revenu) ou « Autres charges » (dépense).

## Module OCR : facture scannée

```python
from backend.common.schemas import EvidenceCreate, TransactionCreate
from backend.common.transactions import add_evidence, create_transaction

tx = create_transaction(TransactionCreate(
    user_id=1, transaction_type="Expense", category="Matières premières",
    amount_tnd=84.5, input_source="OCR", transaction_date="2026-11-20"))
add_evidence(tx["transaction_id"], EvidenceCreate(evidence_type="Invoice",
                                                  verification_method="OCRValidated"))
```

## Frontend : routes HTTP

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/transactions/categories?transaction_type=Expense` | Liste des catégories |
| POST | `/transactions` | Créer une transaction (corps = `TransactionCreate`) |
| GET | `/transactions/user/1?status=Pending` | Opérations à confirmer par Baya |
| POST | `/transactions/{id}/confirm` | Baya valide |
| DELETE | `/transactions/{id}` | Baya refuse (mal compris) |
| POST | `/transactions/{id}/evidence` | Ajouter un justificatif |
| GET | `/dashboard/1?period=2026-11` | Tout le dashboard |
| POST | `/assistant/ask` | Question à l'assistant IA |

Documentation interactive : http://localhost:8000/docs

## Écrire sa propre requête

```python
from backend.common import db

db.query("SELECT * FROM v_kpi_mensuel WHERE user_id = %s ORDER BY mois", (1,))
db.execute("UPDATE orders SET order_status = 'Delivered' WHERE order_id = %s", (5,))
```

Toujours passer les valeurs dans le deuxième argument avec `%s`, jamais dans une f-string
(protection contre les injections SQL).

## Power BI

Obtenir les données → Base de données PostgreSQL, avec l'hôte, le port (5432) et
l'utilisateur `postgres.xxxx` du Session pooler. Charger les vues `v_kpi_mensuel`,
`v_kpi_global`, `v_categories_mensuel`, `v_commandes`.
