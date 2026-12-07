# Finance v2 — procédure d’application et contrôle

**À exécuter uniquement après autorisation explicite et répétition sur le clone.** La procédure utilise `psql` 17, une connexion PostgreSQL directe ou le pooler Supabase en mode **session** sur 5432. L’installation actuelle utilise le pooler session. Cette méthode conserve le code SQL versionné, s’arrête sur la première erreur et produit un statut exploitable. L’éditeur SQL convient à une inspection en lecture seule. Pour cette migration et les sauvegardes, préférer la session `psql`. Le mode transaction sur 6543 ne convient pas à cette procédure. [Connexions PostgreSQL Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres)

## Préparer les connexions et la sauvegarde

1. Préparer deux profils libpq nommés `riz9i_source` et `riz9i_clone`, dans un fichier de service local hors Git. Vérifier le projet dans le panneau **Connect**. Utiliser TLS et, si l’autorité de certification est disponible, `sslmode=verify-full` et `sslrootcert`. Saisir les mots de passe sur demande ou utiliser un `pgpass.conf` local protégé. Ne placer aucun mot de passe dans un argument, des notes, un dump de rôles ou Git.
2. Choisir un dossier hors dépôt, privé et chiffré. Arrêter les écrivains applicatifs pour la fenêtre de déploiement et refaire une sauvegarde de référence juste avant application. Garder le dump complet de la base et un dump `public` pour la répétition métier. L’archive complète et celle du schéma public doivent être prises pendant le même gel des écritures, ou exporter un snapshot partagé depuis une transaction en lecture seule tant que les deux dumps s’exécutent. Vérifier le code de retour et le TOC, puis protéger et horodater les archives et conserver leurs SHA-256. Pour un retour après incident, conserver aussi les sauvegardes gérées Supabase disponibles et la configuration des rôles. Les fichiers Storage sont à sauvegarder séparément. [Sauvegardes Supabase](https://supabase.com/docs/guides/platform/backups)

   ```powershell
   $backup = 'D:\SauvegardesChiffrees\RIZ9I'
   $env:PGOPTIONS = '-c default_transaction_read_only=on'
   pg_dump --format=custom --file "$backup\full.dump" "service=riz9i_source"
   if ($LASTEXITCODE) { throw 'Échec du dump complet' }
   pg_dump --format=custom --schema=public --file "$backup\public.dump" "service=riz9i_source"
   if ($LASTEXITCODE) { throw 'Échec du dump public' }
   pg_restore --list "$backup\full.dump"
   if ($LASTEXITCODE) { throw 'Archive complète non lisible' }
   pg_restore --list "$backup\public.dump"
   if ($LASTEXITCODE) { throw 'Archive publique non lisible' }
   Get-FileHash "$backup\full.dump","$backup\public.dump" -Algorithm SHA256
   Remove-Item Env:PGOPTIONS
   ```

3. Restaurer le dump `public` dans une base PostgreSQL 17 vide et **isolée** avec les rôles attendus pour les ACL. Vérifier le total de chaque table et les lignes historiques, puis répéter montée, vérifications, tests et rollback. La restauration complète qui inclut les services gérés doit être répétée dans un environnement Supabase compatible avec leurs extensions et rôles. Le dump logique PostgreSQL ne transporte ni les rôles du cluster ni la clé racine Vault. Ne jamais utiliser le profil source pour `pg_restore`.

   Pour la répétition complète, si le projet a des sauvegardes physiques et que la création d’un projet facturé est autorisée, utiliser **Database → Backups → Restore to a New Project**. Vérifier avant la copie les tâches et fonctions capables d’appeler l’extérieur, car elles peuvent redémarrer sur le clone. Si cette option n’est pas disponible ou si ces automatisations doivent être neutralisées, suivre la procédure de restauration logique Supabase vers un projet isolé, avec traitement explicite des rôles gérés et des clés Vault. [Créer un clone Supabase](https://supabase.com/docs/guides/platform/clone-project) [Restauration logique Supabase](https://supabase.com/docs/guides/platform/migrating-within-supabase/backup-restore)

   ```powershell
   # Le clone vient d’être créé. RESTRICT bloque si son schéma public contient déjà des objets.
   psql -X -v ON_ERROR_STOP=1 "service=riz9i_clone" -c "DROP SCHEMA public RESTRICT;"
   if ($LASTEXITCODE) { throw 'Le schéma public du clone doit être vide.' }
   pg_restore --exit-on-error --dbname "service=riz9i_clone" "$backup\public.dump"
   if ($LASTEXITCODE) { throw 'Échec de la restauration du clone' }
   psql -X -v ON_ERROR_STOP=1 "service=riz9i_clone" -f database/migrations/20261207_finance_v2_up.sql
   if ($LASTEXITCODE) { throw 'Échec de la migration du clone' }
   psql -X -v ON_ERROR_STOP=1 "service=riz9i_clone" -f database/migrations/20261207_finance_v2_verify.sql
   if ($LASTEXITCODE) { throw 'Contrôle du clone en échec' }
   psql -X -v ON_ERROR_STOP=1 "service=riz9i_clone" -f database/tests/finance_v2.sql
   if ($LASTEXITCODE) { throw 'Tests isolés en échec' }
   psql -X -v ON_ERROR_STOP=1 "service=riz9i_clone" -f database/migrations/20261207_finance_v2_down.sql
   if ($LASTEXITCODE) { throw 'Retour arrière du clone en échec' }
   ```

## Préparer le bucket et les rôles

- Créer plus tard, après accord et d’abord sur un environnement Supabase isolé, le bucket **privé** `riz9i-justificatifs-v2` dans **Storage → New bucket**. Régler **Public bucket** sur désactivé, la taille à **10 Mio** et les MIME à `application/pdf,image/jpeg,image/png`. Le SQL de migration installe les métadonnées et n’écrit pas dans le catalogue Storage. [Buckets Supabase](https://supabase.com/docs/guides/storage/buckets/fundamentals)
- Garder les opérations d’upload, de vérification d’objet et de signature côté serveur. Les clients ne doivent avoir aucune politique générique donnant l’accès à ce bucket. Le serveur contrôle l’identité et le couple utilisateur/transaction avant de signer une URL courte. Une clé `service_role` contourne RLS dans les opérations autorisées et reste dans le gestionnaire des secrets du serveur. Prévoir sur le clone quatre essais avec un fichier fictif : refus anonyme, refus connecté autre compte, accès du propriétaire via l’API, expiration de l’URL. [Contrôle d’accès Storage](https://supabase.com/docs/guides/storage/security/access-control)
- `anon`, `authenticated` et `service_role` n’ont aucun accès SQL au schéma financier v2. RLS sans règle sur les nouvelles tables et `security_invoker` sur les nouvelles vues. Sur l’existant, les rôles API n’ont pas SELECT ni INSERT sur `transactions`, mais disposent d’un droit TRUNCATE historique au catalogue. RLS ne couvre pas TRUNCATE. Ne pas leur donner de connexion SQL et faire approuver le retrait de ce droit séparément avant toute ouverture client. L’audit n’a exécuté aucun test TRUNCATE.
- La connexion FastAPI actuelle est propriétaire. À la bascule, utiliser un rôle dédié authentifié côté serveur, avec `USAGE` sur le schéma v2 et droits limités par table et colonne. Un rôle BI a uniquement besoin d’USAGE et SELECT sur les vues et les dépendances nécessaires à `security_invoker`, avec les politiques RLS de lecture adaptées. Un écrivain des paiements doit avoir INSERT, SELECT ciblé pour la relecture, et EXECUTE sur `valid_tnd(numeric)` pour la contrainte. Il ne doit pas pouvoir mettre à jour le compteur. Le trigger `apply_payment()` est propriétaire, avec `search_path` fixe et EXECUTE révoqué aux rôles API. En l’absence de correspondance entre Supabase Auth et les artisanes, laisser les rôles navigateur fermés.

## Appliquer seulement après feu vert

### Gel des écritures

1. Confirmer qui contrôle chaque écrivain. Le parcours OCR, la confirmation Voice et la saisie manuelle partagent les écritures FastAPI. Dans la fenêtre approuvée, mettre hors service les écrivains FastAPI connus, suspendre les imports, automations et scripts externes, et arrêter les modifications manuelles depuis la console Supabase. Conserver l'accès PostgreSQL réservé à la migration et aux lecteurs.
2. Exécuter le preflight en lecture seule, attendre la fin des transactions d'écriture en cours et le rejouer. Le compteur de verrous doit être nul. Ce compteur ne constate qu'un instant et ne remplace pas l'arrêt opérationnel des écrivains. Abandonner la fenêtre si un écrivain ne peut pas être identifié ou suspendu.
3. Refaire la sauvegarde commune et noter les comptages. Garder le gel jusqu'au succès du contrôle post-migration, puis rouvrir uniquement les parcours historiques.

Appliquer **uniquement** le fichier ascendant avec le propriétaire constaté `postgres`. Le script commence et termine sa propre transaction. Une dépendance de vue inconnue, une ACL différente ou un verrou non disponible doit interrompre le changement et être diagnostiqué avant reprise.

```powershell
psql -X -v ON_ERROR_STOP=1 "service=riz9i_source" -c "SELECT current_database(), current_user, current_setting('server_version');"
psql -X -v ON_ERROR_STOP=1 "service=riz9i_source" -f database/migrations/20261207_finance_v2_preflight.sql
if ($LASTEXITCODE) { throw 'Contrôle avant migration en échec.' }
# Exécuter la sauvegarde décrite plus haut après le gel et contrôler sa réussite.
psql -X -v ON_ERROR_STOP=1 "service=riz9i_source" -f database/migrations/20261207_finance_v2_up.sql
if ($LASTEXITCODE) { throw 'Migration interrompue. Ne pas rouvrir les écrivains.' }
psql -X -v ON_ERROR_STOP=1 "service=riz9i_source" -f database/migrations/20261207_finance_v2_verify.sql
if ($LASTEXITCODE) { throw 'Contrôle post-migration en échec.' }
```

Le script de vérification est **en lecture seule**. Avant toute écriture v2, comparer les compteurs au snapshot du moment. Au dernier relevé, attendre 154 transactions, 15 partielles historiques dont 15 avec payé et restant inconnus, 86 justificatifs historiques, 6 commandes, 6 coûts et zéro versement ou fichier privé v2. La vérification contrôle index, contraintes, RLS, droits, et correspondance compteur–registre. Tester le parcours existant en lecture et rafraîchir Power BI via le rôle réel. Exécuter les tests qui écrivent uniquement sur le clone. Garder les nouvelles écritures désactivées tant que les API v2 et les droits Storage ne sont pas validés.

## Retour arrière

- Échec avant COMMIT : PostgreSQL annule le lot. Comparer le catalogue et les comptages avant de réouvrir l’application.
- Après COMMIT et avant tout usage v2 : geler les écritures, refaire une sauvegarde, puis exécuter `20261207_finance_v2_down.sql` avec `psql -X -v ON_ERROR_STOP=1`, seulement après approbation. Le script vérifie l’absence de données v2, rétablit la précision historique et recrée les vues. Le bucket, s’il a été provisionné, reste privé.
- Après des écritures v2 : revenir aux lecteurs historiques et couper les écrivains v2. Conserver le schéma, les paiements et les objets. Le script inverse refuse la conversion destructrice. Pour analyser ou corriger, restaurer dans un clone, jamais sur la base active.

Les principaux risques sont le verrou de DDL pendant la recréation des vues, les montants arrondis à deux décimales par des consommateurs actuels, la différence entre ACL de clone et rôles gérés, et l’absence de test Power BI ou Storage de bout en bout. La sauvegarde sert à restaurer dans un environnement isolé avant une reprise planifiée.
## Impacts précis et adaptations avant activation des écritures v2

Les changements suivants sont à préparer dans un lot applicatif séparé. Conserver la réponse actuelle des routes historiques. Exposer un DTO v2 opt-in ou des routes versionnées pour éviter de changer silencieusement le type JSON des montants.

| Périmètre | Contrat actuel observé | Modification nécessaire avant utilisation de v2 |
| --- | --- | --- |
| Transactions communes | `POST /transactions` accepte un `float` et initialise `payment_status` à Paid. La réponse et les lectures utilisent `::float`. Confirmer est un appel distinct. | Dans `common/schemas.py`, `common/transactions.py` et le routeur, valider les montants TND avec `Decimal` à trois décimales et sérialiser les champs v2 en chaînes décimales. Exiger une clé de requête stable, vérifier son propriétaire et détecter le rejeu divergent avec 409. Confirmer opération et versement initial dans la même transaction si ce dernier est connu. Exposer séparément ajout de versement, liste, historique vérifié et reste éventuel. Garder les routes v1 pour Voice et OCR. Traduire les erreurs de contraintes en réponses métier 409/422. |
| OCR | `POST /ocr/confirm` accepte une facture entièrement payée à deux décimales. Sa clé et ses résultats sont gardés en mémoire. Le routeur convertit le montant en flottant avant création. | Aucune modification pendant la migration. Dans un lot ultérieur, conserver la clé stable jusqu’à la confirmation serveur, utiliser le writer v2 et vérifier les versements déjà connus. Préserver le refus des factures partielles de la route v1. Une validation OCR ne crée pas de fichier privé sans upload confirmé. |
| Voice français et autres entrées Voice | `POST /voice/chat` prépare un brouillon. L’interface appelle ensuite `POST /transactions` puis `POST /transactions/{id}/confirm` et traduit les états de paiement existants. | Le texte, la transcription et l’analyse française peuvent rester sur v1. Une adaptation future touche seulement l’adaptateur de persistance commun après confirmation. Ne créer une ligne de versement que si son montant et sa date sont attestés. Préserver les champs de réponse historiques. |
| Mon argent | `GET /transactions/user/{id}?limit=500` fournit une fenêtre récente et les déclarations de paiement. L’interface en déduit ses totaux et convertit les montants avec `Number`. | Ajouter une lecture de détail paginée et des totaux distincts sur `v_transactions` et `v_financial_summary`. Retourner des champs explicites pour connu, inconnu, échéance et source. Filtrer côté serveur avec l’identité authentifiée, sans faire confiance au seul ID de l’URL. |
| Dashboard, passeport et assistant | `GET /dashboard/{id}`, `/assistant/resume/{id}` et `/assistant/ask` utilisent `dashboard/data.py` et `dashboard/kpis.py`. Les agrégats convertissent en flottant, arrondissent à deux décimales et trouvent des créances par différence avec les ventes déclarées payées. | Lire les vues v2 de synthèse et de trésorerie séparément. Ajouter les compteurs des restes inconnus. Les vues regroupent les versements par date réelle. Retirer les arrondis à deux décimales sur les montants à stocker et corriger le formatage des KPI en dinars entiers dans React. Garder les clés historiques le temps de basculer les composants et le résumé vocal. |
| Jumeau numérique | `GET /financial-twin/{id}/orders` lit commandes, coûts et avances héritées. `POST /financial-twin/calculate` valide et arrondit les montants à deux décimales. | Pour la pré-saisie, brancher `v_twin_orders` et conserver une valeur NULL si le coût ou les avances ne sont pas vérifiés. Ajouter si nécessaire un contrat de simulation à trois décimales pour les montants TND, en conservant les limites des pourcentages et l’absence d’écriture. |
| Microfinance et scoring | `GET /scoring/{id}` agrège transactions confirmées et preuves. `POST /scoring/simulate-financing` fixe deux décimales aux champs monétaires. | Ajouter les indicateurs de couverture issus de `v_microfinance_evidence`, puis présenter trésorerie connue et qualité documentaire séparément. Ne pas substituer le montant encaissé connu à la capacité de remboursement. Si trois décimales sont admises dans la simulation, versionner ses DTO et sa politique d’arrondi de la mensualité. Les taux gardent leur précision propre. |
| Justificatifs et Power BI | `POST /transactions/{id}/evidence` crée une ligne de métadonnées. Power BI interroge les cinq vues publiques. | Ajouter plus tard un parcours serveur d’upload et de lecture privée avec vérification du propriétaire et URL signée courte. Pour Power BI, tester rafraîchissement avec le rôle réel après le changement de typmod, contrôler le type Décimal fixe et la totalité des mesures historiques avant de brancher les vues v2. Adapter explicitement les définitions DAX de créance et de trésorerie. |

Les contraintes SQL protègent les valeurs stockées. Tant que l’API v2 est désactivée, les limites et les déclarations historiques des anciens clients restent celles qui sont documentées. La séparation Baya/conseiller demeure une interface de démonstration jusqu’au contrôle d’accès côté serveur.
