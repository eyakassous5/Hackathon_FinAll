# Frontend RIZ9I (React + Vite + Recharts)

Tableau de bord et page « Mon assistant vocal » pour l'artisane : indicateurs,
graphique mensuel, assistant IA,
opérations à confirmer, dépenses par catégorie, fiabilité du profil, commandes et transactions.

## Lancer

Le backend doit tourner (`uvicorn backend.main:app --reload`, port 8000), puis :

```bash
cd frontend
npm install        # la première fois
npm run dev        # http://localhost:5173
```

La navigation permet de passer du tableau de bord à `/assistant-vocal`. Pour modifier
l'adresse du backend, règle `VITE_API_URL` dans `frontend/.env.local` (redémarre Vite
après toute modification).

La page vocale enregistre avec `MediaRecorder`, envoie le fichier à
`POST /voice/transcribe`, puis transmet la transcription réelle à `POST /voice/chat`.
La langue parlée est réglable, avec le tunisien sélectionné par défaut pour guider
Whisper (`ar`). La page affiche aussi la langue détectée. Elle accueille l'utilisateur
en tunisien et lit les réponses avec la voix du navigateur ou, en secours, via
`POST /voice/speech` et le moteur vocal local du backend. Une voix arabe doit être
installée sur l'appareil pour entendre les réponses tunisiennes.
Une opération n'est envoyée à `POST /transactions` qu'après confirmation explicite
par la voix ou le bouton ; elle est ensuite confirmée via
`POST /transactions/{id}/confirm`. L'enregistrement en base nécessite `DATABASE_URL`
et une base Supabase configurée. Le backend peut servir le tableau de bord depuis les
CSV sans base, mais ne peut alors pas y sauvegarder de transactions.

## Organisation

- `src/api.js` : tous les appels au backend (adresse réglable dans `.env.local` : `VITE_API_URL`)
- `src/App.jsx` : navigation entre le tableau de bord et l'assistant vocal
- `src/pages/VoiceAssistant.jsx` : enregistrement, transcription, dialogue, confirmation et historique
- `src/voice-assistant.css` : styles responsives et états du microphone
- `src/format.js` : mise en forme des montants (DT), pourcentages et dates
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

L'état des conversations vocales est stocké dans `data/voice_conversations.sqlite3`
et conservé 24 heures après le dernier message, y compris si le backend redémarre.
Le chemin peut être remplacé avec `VOICE_CONVERSATION_DB`.
