# Développement financier sur PostgreSQL local

Depuis la racine du dépôt, dans PowerShell, sélectionner les exécutables PostgreSQL 17. Le script réserve `127.0.0.1:55432` à son clone et stocke les données sous `%LOCALAPPDATA%\RIZ9I\Postgres17-V2`. Le mot de passe local est généré, chiffré par DPAPI et lu par le même compte Windows. Le clone de développement contient les données historiques. Garder son dossier privé.

```powershell
# Utiliser cette commande si les outils 17 extraits lors de la validation sont toujours présents.
$pg = (Get-ChildItem "$env:TEMP/riz9i-pg17-edb*" -Filter pg_ctl.exe -Recurse |
    Select-Object -First 1).DirectoryName
# Avec une installation PostgreSQL 17 standard, la valeur est généralement C:\Program Files\PostgreSQL\17\bin.
```

Le clone validé existe déjà sur cette machine. Pour préparer un nouveau clone sur un poste disposant de la sauvegarde métier validée et du compte DPAPI correspondant, exécuter une seule fois la commande suivante. Le script refuse d’écraser un dossier existant et vérifie le SHA-256 avant restauration.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File database/local_v2.ps1 -PgBin $pg -Action prepare -Backup "$env:LOCALAPPDATA/RIZ9I/Backups/finance-v2-7e1edv0t"
```

## Démarrer l’application

Pour démarrer les deux serveurs V2 avec un seul lanceur, depuis la racine du dépôt, utiliser l'une de ces commandes. Le backend écoute sur `127.0.0.1:8012` et l’interface sur `http://127.0.0.1:5174`. Le lanceur vérifie le mode du backend avant de démarrer Vite.

```powershell
.\start-demo-v2.bat
.\start-demo-v2.bat -BrowserTest
```

`-BrowserTest` est destiné aux essais avec des pièces identifiables, par exemple des références `PHASE4-135` et `PHASE4-450`. Le backend conserve toutes les écritures PostgreSQL dans une seule transaction. Fermer la console backend de test à la fin pour tout annuler, puis fermer la console Vite. Les opérations historiques restent en place. Réserver cette session de test à une personne et éviter de faire d’autres écritures V2 pendant les essais. Dans les deux modes du lanceur, si l’API locale est indisponible, l’interface signale l’erreur et attend le backend V2.

Choisir une commande backend. Avec V2, l’application ignore `DATABASE_URL` et fixe l’hôte, le port, la base et le compte locaux. Avec V1, les routes financières v2 renvoient 503 et les routes historiques conservent leur fonctionnement. Éviter de lancer simultanément les deux modes sur le même port.

```powershell
# PostgreSQL local V2
powershell -NoProfile -ExecutionPolicy Bypass -File database/local_v2.ps1 -PgBin $pg -Action serve

# Supabase V1, dans une autre session PowerShell lorsque le backend V2 est arrêté
$env:RIZ9I_DB_MODE = 'supabase_v1'
.\venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Lancer le frontend dans une autre console depuis la racine. Vérifier le message Vite et utiliser le port 5173 autorisé par CORS. Ouvrir la documentation interactive sur `http://127.0.0.1:8000/docs`. Garder le serveur V2 accessible uniquement en boucle locale. Les identifiants d’artisane dans l’API servent au filtrage métier.

```powershell
$env:VITE_API_URL = 'http://127.0.0.1:8000'
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

## Utiliser les API V2

| Méthode et route | Action |
|---|---|
| POST `/finance/v2/operations` | Préparer un brouillon sans insertion et afficher les candidats. |
| POST `/finance/v2/operations/duplicates` | Rechercher les rapprochements possibles. |
| POST `/finance/v2/operations/confirm` | Envoyer le brouillon dans `operation` avec `confirmed: true`. Si Baya confirme que les candidats sont des opérations distinctes, transmettre leurs identifiants dans `acknowledged_duplicates`. |
| POST `/finance/v2/operations/{id}/payments?user_id=…` | Envoyer `payment` et `confirmed: true`. |
| GET `/finance/v2/operations/{id}/payments?user_id=…` | Consulter les versements enregistrés. |
| GET `/finance/v2/operations/{id}/balance?user_id=…` | Consulter le montant connu, le restant et le statut. `Income` désigne une créance et `Expense` une dette. |

Générer un UUID par opération ou versement et réutiliser le même UUID lors d’une relance technique. Envoyer les montants en chaînes JSON, par exemple `"523.440"`. Dans un brouillon, `payments: []` indique que Baya a confirmé l’absence de versement. Omettre `payments` ou envoyer `null` laisse l’historique inconnu. L’ajout d’un versement sur un solde historique inconnu requiert d’abord une procédure de rapprochement, qui reste à préparer.

Les routes historiques restent disponibles dans les deux modes. En V2, les nouvelles confirmations OCR et Voice et le formulaire de Mon argent utilisent le service V2. En V1, les parcours existants restent disponibles.

## Scénarios navigateur V2

1. Démarrer `start-demo-v2.bat -BrowserTest`. Ouvrir `http://127.0.0.1:5174` et déplier **Mode développeur**. Le mode doit afficher **V2 · PostgreSQL local**.
2. Scanner la facture test de 135 DT dans **Scanner une facture**. Confirmer qu’elle concerne l’activité. Si des informations manquent, compléter les champs signalés. Corriger le montant si nécessaire, puis confirmer le total et l’état du paiement. Si la facture a été payée, renseigner le jour réel du paiement. Sélectionner **Vérifier avant d’enregistrer**, puis **Confirmer et enregistrer**. Après confirmation du serveur, l’application ouvre **Mon argent** et met en évidence l’opération.
3. Dans **Assistant vocal**, sélectionner **Français**. Au premier clic sur le micro, choisir **Autoriser** pour ce site. Si la demande a été refusée, utiliser l’icône des paramètres du site dans la barre d’adresse, régler **Microphone → Autoriser**, puis recharger. Dicter le même achat, avec la même date et la même catégorie. Vérifier la transcription puis confirmer le brouillon dans l’assistant. Choisir **Nouvelle opération** et lancer la vérification. Choisir **Utiliser l’opération existante**. Contrôler dans **Mon argent** qu’une seule ligne existe.
4. Scanner la vente test de 450 DT. Vérifier le type **Vente**, le statut **Payé en partie**, l’acompte de 150 DT et la date réelle du paiement. Le résumé doit montrer **300 DT à recevoir** avant confirmation. Confirmer et enregistrer, puis retrouver la vente mise en évidence dans **Mon argent**.
5. Refaire une confirmation en double-cliquant. Reprendre un brouillon puis choisir **Annuler** avant la dernière confirmation. Vérifier qu’aucune ligne supplémentaire n’apparaît.
6. Pour un règlement vocal, nommer le paiement, confirmer le brouillon de conversation, choisir **Régler une opération existante**, sélectionner la vente et indiquer la date du versement. Vérifier que le solde diminue et que le nombre d’opérations reste identique.
7. Fermer la console backend de test, puis Vite, pour annuler les écritures de cette session.

Le fichier envoyé à l’OCR sert à l’extraction. Le rattachement à un stockage privé reste à valider, y compris quand Baya choisit une opération existante.

## Vérifier le clone

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File database/local_v2.ps1 -PgBin $pg -Action test
```

La commande exécute les assertions SQL et les tests HTTP en mémoire sur le clone, avec annulation des lignes de test. Pour arrêter le serveur PostgreSQL dédié après avoir fermé le backend V2, utiliser la commande suivante.

```powershell
& (Join-Path $pg 'pg_ctl.exe') -D "$env:LOCALAPPDATA/RIZ9I/Postgres17-V2/data" -m fast -w stop
```
