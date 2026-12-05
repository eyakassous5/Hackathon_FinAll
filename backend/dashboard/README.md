# Modules DASHBOARD et ASSISTANT

## Lancer le backend

```bash
pip install -r requirements.txt
cp .env.example .env        # puis coller la clé LLM dans .env
uvicorn backend.main:app --reload
```

Documentation interactive : http://localhost:8000/docs

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/dashboard/{user_id}?period=all` | Tout l'écran du dashboard en un appel (année entière) |
| GET | `/dashboard/{user_id}?period=2026-10` | Même chose pour un mois, avec comparaison au mois précédent |
| GET | `/assistant/resume/{user_id}?period=2026-11&lang=fr` | Résumé du mois en 3 phrases (`lang=ar` : tunisien) |
| GET | `/assistant/suggestions` | Questions d'exemple à afficher en boutons |
| POST | `/assistant/ask` | Question de Baya → réponse de l'IA |

Utilisateur de démo : Baya Ben Salem, Atelier Baya. Avec Supabase son identifiant est `1`
(`/dashboard/1`) ; l'ancien code `CL001` est aussi accepté.

## Source des données

- `DATABASE_URL` renseignée dans `.env` : le backend lit la base **Supabase**, en direct
  (une transaction ajoutée par la voix ou l'OCR apparaît immédiatement dans le dashboard).
- `DATABASE_URL` absente : le backend lit les CSV de `backend/data/` (pratique hors ligne).

Exemple d'appel à l'assistant :

```json
POST /assistant/ask
{
  "user_id": "CL001",
  "question": "Combien j'ai gagné en octobre ?",
  "historique": [ { "question": "…", "reponse": "…" } ]
}
→ { "reponse": "En octobre, tu as gagné 5 200 DT…", "source": "llm" }
```

`source` vaut `"secours"` si le LLM ne répond pas (pas de clé, pas d'internet) :
la démo continue avec les chiffres clés calculés en Python.

## Organisation

- `dashboard/data.py` : lecture des données, depuis Supabase ou depuis les CSV.
- `dashboard/kpis.py` : calcul des indicateurs (mêmes définitions que les mesures DAX du pack BI).
- `dashboard/router.py` : endpoint du dashboard.
- `assistant/context.py` : prépare les données envoyées au LLM (totaux déjà calculés, pour éviter les erreurs de calcul de l'IA).
- `assistant/summary.py` : résumé du mois (faits calculés en Python, phrases rédigées par l'IA, modèle de secours sans IA).
- `assistant/llm.py` : appel au LLM (API compatible OpenAI : Groq, OpenAI, Mistral, Ollama…).
- `assistant/router.py` : endpoint de questions-réponses.

## À savoir

- Données fictives de démonstration (janvier à novembre 2026, en TND).
- « Créances » suit la définition DAX : un paiement *partiel* est compté en entier
  comme non encaissé. Il faudrait une colonne « montant déjà payé » pour un chiffre exact.
