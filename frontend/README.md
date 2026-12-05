# Frontend RIZ9I (React + Vite + Recharts)

Page « Tableau de bord » de l'artisane : indicateurs, graphique mensuel, assistant IA,
opérations à confirmer, dépenses par catégorie, fiabilité du profil, commandes et transactions.

## Lancer

Le backend doit tourner (`uvicorn backend.main:app --reload`, port 8000), puis :

```bash
cd frontend
npm install        # la première fois
npm run dev        # http://localhost:5173
```

## Organisation

- `src/api.js` : tous les appels au backend (adresse réglable dans `.env` : `VITE_API_URL`)
- `src/i18n.jsx` : **toutes les traductions français / arabe**, le sens de lecture (droite à gauche en arabe) et la mise en forme des montants, pourcentages et dates. Pour ajouter un texte : une clé dans `fr` et dans `ar`, puis `t("ma.cle")` dans le composant.
- `src/pages/Dashboard.jsx` : la page, qui assemble les composants
- `src/components/` : un fichier par bloc de l'écran
  - `MonthSummary` : « Ton mois en bref », 3 phrases de l'IA en français ou en tunisien, lues à voix haute
  - `KpiCards`, `MonthlyChart` (Recharts), `CategoryBars`, `Reliability`
  - `Assistant` : questions à l'IA (`POST /assistant/ask`) et lecture à voix haute
  - `PendingPanel` : opérations dictées ou scannées que l'artisane confirme ou refuse
  - `OrdersTable`, `TransactionsTable`

## Données

La page lit `GET /dashboard/1`. Le backend prend les données dans Supabase si
`DATABASE_URL` est dans `.env`, sinon dans les CSV. Le bloc « À confirmer » n'apparaît
rempli qu'avec Supabase.
