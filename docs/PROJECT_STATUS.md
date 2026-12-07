# RIZ9I — État du projet au 6 décembre 2026

## Phase 2 — Développement sur le clone local V2

Le déploiement Supabase reste en **NO GO**. Le clone jetable de validation n’était plus actif. Un clone de développement PostgreSQL **17.12** a été recréé sur `127.0.0.1:55432` à partir du dump métier chiffré et vérifié par SHA-256. La montée v2 et son contrôle ont retrouvé 154 transactions, 15 paiements partiels historiques inconnus, 86 justificatifs, 6 commandes et 6 coûts. Le clone et son secret DPAPI sont hors Git. Aucun test de cette intervention ne s’est connecté à Supabase.

- Le backend sélectionne `supabase_v1` ou `local_v2`. En mode V2, toutes les connexions PostgreSQL partagées visent le clone local et ignorent `DATABASE_URL`. Le lanceur stocke aussi l’état des conversations du backend V2 dans un fichier SQLite dédié. En V1, les routes V2 sont bloquées avant connexion.
- Le service commun et les six routes `/finance/v2` couvrent le brouillon sans insertion, la confirmation humaine, la recherche de doublons, les versements et la consultation des soldes. Une confirmation insère atomiquement l’opération et ses versements. Les montants utilisent `Decimal`, les clés UUID distinguent un rejeu technique et les candidats métier demandent une décision de Baya. Références, descriptions, contreparties, échéances et modes de paiement sont conservés lorsqu’ils sont fournis.
- Un solde inconnu reste NULL. Le service refuse un nouveau versement sur ce solde tant qu’il n’a pas été établi. Pour une opération nouvelle, une liste de versements explicitement vide indique que l’absence de paiement a été confirmée. Les écrans existants continuent à utiliser les routes historiques. Le raccordement des parcours OCR, Voice et saisie à la confirmation V2 reste à faire lors de l’intégration des interfaces.
- Les assertions SQL de la migration et les quatre tests HTTP ont réussi sur le clone. Ils couvrent l’achat de 135 DT entièrement payé, la vente de 450 DT avec acompte de 150 DT puis versement de 100 DT, son reste de 200 DT, la précision de 523,440 DT, le rejet d’un dépassement et d’une précision excessive, le rejeu, le doublon entre sources, l’annulation d’un enregistrement atomique en erreur et les 15 soldes inconnus. Les données de test ont été annulées. Le contrôle Git a réussi. Le build React n’a pas pu démarrer car npm est absent du PATH de cet environnement. Aucun fichier du frontend n’a été modifié.

Les commandes de démarrage et le contrat des API sont dans le [guide PostgreSQL local](../database/LOCAL_V2.md).

## Phase 2 — Bilan de déploiement du 7 décembre 2026

**NO GO sur Supabase.** La migration a réussi sur un clone PostgreSQL 17.12 des données métier. L’éligibilité du projet au clonage physique Supabase reste à confirmer et la restauration complète des schémas gérés reste à éprouver sur une cible compatible. La base active a été consultée en lecture seule.

- Le contrôle préalable a retrouvé PostgreSQL 17.12, 154 transactions, 15 statuts partiels historiques, 86 justificatifs, 6 commandes et 6 coûts. Les empreintes des sept tables publiques correspondent au précédent instantané. Le schéma v2 est absent. Aucun verrou d’écriture n’était visible au moment du relevé. Le gel reste à organiser.
- Deux dumps actualisés issus du même instantané, leurs sommes SHA-256 et le manifeste ont été vérifiés. Les fichiers chiffrés par DPAPI pour le compte Windows courant se trouvent dans `%LOCALAPPDATA%\RIZ9I\Backups\finance-v2-7e1edv0t`, hors dépôt et sous ACL privée. Git ne suit aucun fichier de cette sauvegarde. Prévoir une copie chiffrée restaurable sur une autre machine selon les accès de récupération retenus.
- Le dump métier a été restauré localement avec sept empreintes identiques. Les assertions SQL, les ACL et la migration ont été vérifiées. Les quinze paiements et restants inconnus sont restés NULL. Le test de concurrence a accepté un versement et rejeté celui qui dépassait le solde. Le rollback a conservé les sept empreintes sur le schéma v2 vierge et a été refusé après une écriture v2.
- Le dump complet a passé le contrôle d’archive. Sa restauration sur PostgreSQL standard a échoué faute d’extension `supabase_vault`. Vault et Storage étaient vides lors du relevé. Une restauration dans un Supabase isolé reste nécessaire pour valider la récupération complète. Le clonage physique requiert un plan payant et des sauvegardes physiques activées. Si l’option manque, préparer une restauration logique compatible Supabase et vérifier séparément les réglages gérés et les fichiers Storage. [Clonage Supabase](https://supabase.com/docs/guides/platform/clone-project) · [Restauration logique Supabase](https://supabase.com/docs/guides/platform/migrating-within-supabase/backup-restore)
- RLS est actif sur les sept tables publiques. Les cinq vues historiques utilisent `security_invoker`. Le clone a confirmé l’absence d’accès direct des rôles API au schéma privé v2 et à ses fonctions. Le contrôle préalable a relevé des droits historiques `TRUNCATE` sur les trois rôles API pour `public.transactions`. Examiner leur portée avant toute évolution des accès. Aucun bucket, objet ni politique de stockage n’a été relevé. L’accès réel aux futurs justificatifs reste à éprouver sur un bucket privé avec des identités distinctes avant son ouverture.
- La migration cible les schémas métier. Les six déclencheurs DDL gérés étaient actifs et la base active n’a signalé aucun rattachement des tables métier aux publications Realtime examinées. Les vérifications en clone n’exercent pas les déclencheurs de la plateforme. Les quatre GET historiques et les cinq résultats SQL BI avaient été comparés lors de la validation précédente. Le rafraîchissement Power BI Desktop reste à vérifier.
- La procédure de gel, de reprise, de contrôle et de rollback est dans le [guide de déploiement](../database/migrations/20261207_finance_v2_deploiement.md). Le [contrôle préalable SQL](../database/migrations/20261207_finance_v2_preflight.sql) a été exécuté sur la source en lecture seule. Prochaine décision après confirmation de l’abonnement et répétition de la restauration isolée.

## Phase 2 — Proposition de migration financière

La migration a été préparée dans le dépôt. Supabase a été interrogé **en lecture seule** et aucune migration, remise à zéro ni insertion de test n’y a été exécutée.

- PostgreSQL Supabase 17.12, 154 transactions, 86 lignes de justificatifs, 6 commandes et 6 lignes de coûts. Quinze opérations portent le statut historique partiel, sans montant réglé. Les cinq vues héritées utilisent `security_invoker`. La lecture du graphe n’a trouvé que ces cinq vues dépendantes dans le périmètre examiné, aucun privilège par colonne sur les vues publiques, et aucun rattachement commande–transaction entre artisanes. Storage est vide et le schéma ne fournit pas de correspondance avec Supabase Auth.
- La proposition augmente la précision TND à trois décimales sans arrondi implicite, ajoute un registre de versements successifs et sépare les montants vérifiés des montants inconnus. Références, fournisseurs, clients, descriptions, échéances, moyens de paiement et métadonnées d’archives privées ont leurs emplacements. Les données historiques sont conservées sans versements reconstruits.
- Le schéma v2 prépare les clés de rejeu et les candidats au rapprochement OCR, Voice et Manual. Il propose des vues séparant opérations, versements par mois de paiement, restants et inconnues. Les anciennes vues publiques sont conservées comme contrat de transition et gardent leurs définitions.
- La migration ascendante, le rollback protégé, le plan de sauvegarde/restauration et la matrice des impacts sont détaillés dans [la proposition](../database/migrations/20261207_finance_v2.md). Les assertions SQL sont dans `database/tests/finance_v2.sql`. Le test d’intégration a réussi sur PostgreSQL 16.8 local et jetable, y compris versements concurrents, rollback vierge et refus du rollback après écriture v2. Suite backend : 98 réussis, 11 ignorés, 45 sous-tests réussis. Vérifier ensuite la sauvegarde et le déploiement sur un clone Supabase 17 avant toute demande d’application.
- La prochaine décision est l’approbation du schéma et de la stratégie de déploiement. L’intégration de l’API, la bascule BI et le provisionnement du bucket privé restent à effectuer après accord. Voice français et les autres modules applicatifs n’ont pas été modifiés dans cette intervention.

### Validation finale avant autorisation — 7 décembre 2026

- La source est PostgreSQL **17.12** sur un pooler en mode session. Les deux dumps ont été produits depuis le même snapshot Supabase en lecture seule. Les archives ont été chiffrées et déchiffrées avec Windows DPAPI (utilisateur courant), puis relues avec `pg_restore --list` et vérifiées par SHA-256. Le dossier privé hors Git est `%LOCALAPPDATA%\RIZ9I\Backups\finance-v2-bdbmcj4n`. Il contient `full.dump.dpapi`, `public.dump.dpapi` et `snapshot.json.dpapi`.
- Le dump `public` a été restauré sur un PostgreSQL **17.12** local et jetable. Les sept tables ont conservé leurs empreintes et leurs comptages. Après migration sur le clone, les **154 transactions** et les **15 statuts partiels** restent identiques. Pour les 15 lignes, payé et restant sont NULL. Les ACL des vues historiques et les résultats SQL des cinq vues BI sont identiques avant et après. Les quatre GET de transactions, dashboard, jumeau et scoring ont répondu 200 avec les mêmes données, avec des connexions applicatives forcées en lecture seule au clone.
- Les tests du clone valident trois décimales, rejet de la quatrième, clés de rejeu, versements successifs et concurrents, appartenance des commandes et des tiers, privé par défaut pour les nouveaux objets et rôle d’écriture limité. L’écriture contrôlée ne nécessite aucun droit direct sur le compteur de l’opération. Le retour arrière a réussi sur le clone avant écriture v2 et a refusé de s’exécuter après l’enregistrement d’un versement.
- Le dump complet de la base est lisible et son empreinte est vérifiée. La restauration complète sur PostgreSQL standard s’arrête sur l’extension gérée `supabase_vault`, absente du clone local. La répétition complète exige un environnement Supabase compatible, avec son mécanisme de gestion des extensions et des rôles. Le stockage avait zéro bucket et zéro objet. L’application Power BI, les tests d’accès au futur bucket et la reprise du dump complet restent à valider avant activation réelle.
- Le [guide d’application](../database/migrations/20261207_finance_v2_deploiement.md) contient les commandes `psql`, le contrôle en lecture seule, la préparation du bucket et le détail des évolutions API. Supabase n’a reçu aucune DDL ni aucune écriture. Voice et OCR restent inchangés. La migration réelle attend toujours l’autorisation explicite.

## Expérimentation indépendante — Whisper Small tunisien

L’essai s’exécute dans `venv_asr` avec Python 3.10.8. Le `venv` principal contient déjà Faster Whisper 1.2.1, CTranslate2 4.9.2, PyAV 17.1.0 et PaddleOCR 3.2.0. Transformers et PyTorch ne font pas partie de cet environnement principal.

- Modèle public `awaxsama/whisper-small-tunisian-arabic`, révision `102843a06146e1c05c7cba888171e3b722153eae`. Le dépôt annonce 41,5 Go avec les checkpoints d’entraînement. Le téléchargement vise les poids Safetensors d’environ 967 Mo et les seuls fichiers nécessaires à l’inférence. Licence du modèle Apache-2.0. [Fichiers publiés par l’auteur](https://huggingface.co/awaxsama/whisper-small-tunisian-arabic/tree/main)
- Versions choisies : torch 2.9.1 (roue Windows x64 disponible pour CPython 3.10), Transformers 4.57.6, Faster Whisper 1.2.1, CTranslate2 4.9.2 et PyAV 17.1.0. [PyTorch sur PyPI](https://pypi.org/project/torch/2.9.1/) [Transformers sur PyPI](https://pypi.org/project/transformers/4.57.6/)
- `backend/voice/experiments/test_tunisian_asr.py` charge les modèles depuis leurs dossiers locaux et traite les clips mono à 16 kHz en CPU. Chaque moteur reçoit les mêmes échantillons, la langue `ar`, la tâche `transcribe`, quatre threads et un beam de cinq par défaut. Le VAD est désactivé pour les références Faster Whisper afin de faire traiter le même signal. La comparaison porte sur les sorties complètes et les temps de chaque moteur. Transformers charge le modèle PyTorch et Faster Whisper utilise le calcul int8. Les latences incluent donc les différences de moteur et de précision. Le décodage du fichier est chronométré séparément.
- Le nouvel environnement, les poids, la conversion et les prises placées dans `.local-asr/` sont ignorés par Git. Aucun import de l’application principale, appel Qwen ou accès à Supabase dans le script.

### Enregistrer et comparer une prise réelle

Depuis la racine du dépôt, créer le dossier privé et ouvrir l’Enregistreur vocal Windows. Dans l’application, autoriser le microphone, cliquer sur le bouton d’enregistrement, prononcer la phrase puis arrêter. Ouvrir l’emplacement du fichier depuis la prise et copier cette dernière sous `.local-asr\prise-01.m4a` en gardant son extension réelle. [Aide de l’Enregistreur Windows](https://support.microsoft.com/en-us/windows/apps/sound-recorder-app-for-windows-faq)

```powershell
New-Item -ItemType Directory -Force .local-asr | Out-Null
explorer.exe 'shell:AppsFolder\Microsoft.WindowsSoundRecorder_8wekyb3d8bbwe!App'
```

Enregistrer le texte exact prononcé en UTF-8 dans `.local-asr\prise-01.txt`. Exemple à adapter à la phrase réellement prononcée :

```powershell
'شريت قماش بخمسين دينار.' | Set-Content -Encoding UTF8 .local-asr\prise-01.txt
.\venv_asr\Scripts\python.exe -B backend\voice\experiments\test_tunisian_asr.py .local-asr\prise-01.m4a --compare --reference .local-asr\prise-01.txt
```

Retirer `--compare` pour essayer uniquement le modèle tunisien Transformers, ou `--reference` si le texte n’a pas été préparé. Chaque ligne JSON contient la transcription, la durée audio, les temps et, avec une référence, le WER et le CER. Peser séparément les erreurs sur les montants et les mots métier en relisant les transcriptions. La ponctuation et la casse sont ignorées par les métriques, mais les chiffres et les nombres en toutes lettres restent distincts.


## Expérience Voice — Small pour le tunisien uniquement

- Sauvegarde locale vérifiée de 27 fichiers dans `.local-backups/voice-stable-before-tunisian-small/` avec inventaire SHA-256. Aucun secret ni modèle dupliqué dans la sauvegarde.
- `WHISPER_TUNISIAN_MODEL=tiny` est le réglage par défaut et réutilise le modèle principal Tiny. `WHISPER_TUNISIAN_MODEL=small` sélectionne le Small multilingue déjà installé uniquement lorsque la langue parlée est **Tunisien**. Whisper reçoit `ar`. Une valeur invalide ou un dossier Small absent produit une erreur explicite pour ce parcours. Aucun téléchargement automatique.
- Le mode développeur affiche, pour une transcription tunisienne, le dossier du modèle effectivement chargé, le texte original et le temps de traitement côté serveur, chargement du modèle compris. La transcription reste éditable avant **Analyser**. Pour le français, le modèle principal, la langue `fr`, le beam, le VAD, le calcul et le flux sont identiques.
- Le code Qwen, les prompts, les règles financières et le dialogue ont été vérifiés par empreinte avec la sauvegarde. Le fichier `.env` local reste intact. 98 tests réussis, 11 tests Ollama facultatifs ignorés et 45 sous-tests réussis. Le build React passe.

Sur le WAV français synthétique conservé, la version sauvegardée et la version actuelle ont donné le même JSON et utilisé exactement le même modèle Tiny et les mêmes paramètres, avec Small activé pour le tunisien. Un essai technique avec ce même clip français et la langue forcée ar a chargé Small et renvoyé ses métadonnées en 36,144 s, chargement inclus. Cet essai vérifie le routage du modèle, pas la qualité sur le tunisien.

### Comparer sur une même prise tunisienne

1. Dans `.env`, choisir `WHISPER_TUNISIAN_MODEL=tiny`, démarrer le backend et garder le même fichier audio pour les deux essais.
2. Soumettre l’enregistrement au transcripteur sans analyse. Exemple PowerShell depuis le dossier du projet, en remplaçant le nom de fichier :

   ```powershell
   curl.exe -sS -F "language=TUNISIAN_ARABIC" -F "audio=@prise-tunisienne.webm" http://127.0.0.1:8000/voice/transcribe
   ```

3. Passer la variable à `small`, redémarrer le backend et rejouer **la même commande et le même fichier**. Relever `model_name`, `text` et `processing_seconds`. Comparer chaque texte avec la phrase réellement prononcée, en distinguant le montant et les autres mots. Dans l’interface, la section **Mode développeur** permet la même lecture en choisissant **Tunisien** comme langue parlée.
4. Pour revenir au comportement stable, remettre `tiny` ou retirer la variable, puis redémarrer le backend.

Aucun enregistrement tunisien réel n’était disponible pour cette intervention. L’expérience ne tranche pas la qualité respective des modèles sur la derja. Aucun changement d’OCR, écriture en base, téléchargement, migration, commit ou push.


## Restauration ciblée de Voice — 7 décembre 2026

Le reflog de la branche et les checkpoints de l’hôte ne contenaient pas de commit métier de phase 1. Le contenu exact a été retrouvé dans l’arbre Git `ae62bc1c4c98b08174bfbc9274c9d9431c143ee5`. Son rapport ne contient que la phase 1. L’arbre `2df5148` a servi de référence de fin de phase 1.1. Les fichiers à restaurer ont été comparés aux blobs de phase 1.1 puis aux empreintes de la sauvegarde. Après restauration, leur contenu a été vérifié contre l’arbre de phase 1, avant le correctif de langue.

- La sauvegarde locale se trouve sous `.local-backups/voice-phase-1.1-before-restore/`. Elle contient les fichiers modifiés et non suivis, un patch Git binaire, un inventaire SHA-256 et les quatre fichiers Voice retirés de l’application. Le fichier `.env` local est resté en place.
- Restaurés depuis phase 1 : `backend/voice/{dialogue_manager,extraction,prompts,router,schemas,transcription_service}.py`, `frontend/src/pages/VoiceAssistant.jsx` et les variables d’exemple de Whisper. Retirés du code actif et archivés : normalisation, règles financières additionnelles, script d’évaluation phase 1.1 et ses tests. La restauration remet notamment les réglages Whisper beam 5 avec VAD, ainsi que la relecture de la transcription avant analyse.
- Les corrections de démarrage, les dépendances, les dossiers locaux Tiny et Small et l’environnement réel ont été conservés. Le petit contrôle des catégories Voice dans l’API commune a été conservé : il intervient seulement avant une écriture explicitement confirmée. OCR, données OCR, dashboard, jumeau et scoring sont identiques à l’état précédant cette intervention.
- Le correctif de langue utilise une option indépendante `response_language` pour les routes Voice. Les réponses destinées à Baya sont rendues à partir de l’état du dialogue, en français ou en tunisien écrit en arabe. Le navigateur transmet séparément la langue parlée au transcripteur. Le texte libre du modèle n’est plus repris comme réponse visible dans ce parcours. Aucun prompt, paramètre de modèle ni calcul financier n’a été ajouté à la restauration.

### Comparaison isolée sur le même fichier

La comparaison a utilisé le transcripteur rétabli, CPU, int8, quatre threads, beam 5, VAD et langue `fr`. Aucun appel d’analyse pendant cette mesure. Le fichier est le WAV français synthétique conservé du précédent essai, avec la référence « J’ai acheté du tissu pour quatre-vingts dinars ».

| Modèle | Transcription obtenue | WER | CER | Nombre reconnu | Temps total avec chargement |
| --- | --- | ---: | ---: | ---: | ---: |
| Tiny | J’ai acheté du tissu pour 80 d’inheur. | 33,3 % | 39,5 % | 80 | 6,988 s |
| Small | J’ai acheté du tissu pour 80 dinars. | 22,2 % | 31,6 % | 80 | 83,646 s |

Le temps inclut la charge de la machine pendant cette exécution. L’écart sur une seule prise ne constitue pas une mesure stable de latence. Le WER/CER compte l’écart entre les mots « quatre-vingts » et les chiffres « 80 ». Tiny reste configuré. La comparaison au micro en français et en tunisien reste en attente de deux prises réelles avec leurs références écrites. Les essais textuels d’Ollama sont indépendants de ces mesures audio.


### Validations et limites

- Pytest standard `venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend tests -q` : 97 réussis, 11 tests Ollama opt-in ignorés dans cette suite, 45 sous-tests réussis. Le build React passe avec l’avertissement existant sur le volume du bundle.
- Ollama en direct, sans accès à Supabase : dépense française de 80 DT (1 opération, catégorie matières premières, HTTP 200 en 32,16 s), dépense tunisienne de 80 DT (1 opération, même catégorie, réponse en arabe, HTTP 200 en 34,02 s), salutation Arabizi avec interface française (0 opération, réponse française, HTTP 200 en 14,72 s).
- Pour vérifier à la main, démarrer `start-demo.bat`, ouvrir l’assistant vocal, choisir **Français** ou **تونسي** pour les réponses et sélectionner séparément la langue parlée. Relire la transcription avant **Analyser** et annuler après vérification si l’essai doit rester sans écriture. Les réponses sur les intentions courantes utilisent des formulations fixes. La richesse des réponses libres est réduite pour garantir la langue. Les essais n’établissent pas l’absence de doublons sur toutes les formulations.
- Aucun commit, push, reset, changement de schéma ni insertion de test. Les sections ci-dessous constituent l’historique. Les commandes propres à la phase 1.1 n’appartiennent plus au code actif.

## Phase 1.1 — Reconnaissance française et tunisienne

### Réglages et parcours

- Le modèle Small multilingue a été téléchargé avec autorisation dans `models/faster-whisper-small`. Tiny reste sélectionné dans l’environnement et sert de repli local configurable si le modèle principal ne se charge pas. CPU, calcul int8 et quatre threads sont les paramètres usuels. Le backend demande une transcription, avec `fr` en français, `ar` en tunisien et détection de langue en mode mixte.
- Faster Whisper décode les conteneurs du navigateur via PyAV et rééchantillonne en mono 16 kHz. Chaque requête traite un clip court avec `condition_on_previous_text=False`. Le beam, le VAD et le prompt lexical sont réglables. Le prompt est désactivé par défaut avant comparaison sur des voix réelles.
- Le service garde le texte original et produit une version normalisée. Il convertit les montants reconnus explicitement en dinars ou millimes, notamment « 80 d'inheur » après un nombre. Il laisse les formulations ambiguës sans montant exploitable. Les écritures restent soumises à la précision de deux décimales de la base.
- Voice affiche un résumé à confirmer, avec correction du montant ou du type et possibilité de reparler. Les transcriptions et le temps de traitement sont dans le détail développeur. Les catégories de Voice sont contrôlées côté serveur contre celles de la base avant écriture. La mention d’un acompte, d’un remboursement ou d’une dette donne lieu à une question de rapprochement avant toute nouvelle opération.
- Aucun changement du module OCR pendant cette phase, aucune écriture de test ni migration sur Supabase.

### Protocole de comparaison reproductible

Enregistrer localement au moins trois prises par langue, avec le même microphone et des pauses naturelles. Utiliser les **mêmes fichiers** sur les deux modèles, sans retoucher le son. Inclure une deuxième prise avec bruit ambiant ou diction rapide, et séparer les enregistrements microphone des fichiers synthétiques.

| Langue | Phrase de référence | Attendu pour l’analyse |
| --- | --- | --- |
| Français | J’ai acheté du tissu pour quatre-vingts dinars. | 1 achat, 80 DT, matières premières |
| Tunisien | شريت قماش بخمسين دينار. | 1 achat, 50 DT, matières premières |
| Tunisien | بعت شكارة بمية دينار. | 1 vente, 100 DT, ventes produits |
| Mixte | خلّصت transport vingt dinars. | 1 dépense, 20 DT, transport |
| Tunisien | صرفت ثمانين دينار في القماش وعشرين دينار في النقل. | 2 dépenses, 80 et 20 DT |
| Mixte | قبضت une avance de cinquante dinars. | 0 nouvelle opération, une question de rapprochement |
| Français | J’ai acheté du fil pour environ trente dinars. | Montant à demander |

Préparer un manifeste JSON privé, dans le même dossier que les fichiers. Chaque ligne objet contient `id`, `source` (`microphone` ou `synthetic`), `audio`, `reference`, `language` (`fr`, `ar` ou `null`) et, pour l’analyse, `expected`. Exemple d’objet dans un tableau JSON :

```json
{"id":"fr01","source":"microphone","audio":"fr01.webm","reference":"J’ai acheté du tissu pour quatre-vingts dinars.","language":"fr","expected":[{"amount_tnd":80,"type":"expense","category":"materials"}]}
```

```powershell
venv\Scripts\python.exe -B -m backend.voice.evaluate_audio chemin/manifest.json --model models/faster-whisper-tiny --model models/faster-whisper-small --profile beam5-vad --profile beam1-vad --profile beam5-no-vad --profile beam5-prompt --analyze
```

Le script écrit les résultats JSON par prise sur la sortie standard et n’enregistre aucune transaction. WER et CER comparent la transcription originale avec la référence, après normalisation de casse et de ponctuation. Le CER exclut les espaces. Les formes « quatre-vingts » et « 80 » peuvent donc différer en WER/CER tout en donnant un montant exact. Avec `--analyze`, Ollama évalue chaque transcription et le script indique temps d’analyse, montant, type, catégorie et nombre d’opérations exacts. Le temps Whisper inclut le chargement à froid et le décodage. Rapporter la médiane des temps, le taux de résultats exacts et les erreurs fréquentes par langue. Pour le mixte, rejouer aussi la même prise avec `ar` et `fr` dans le manifeste pour comparer à la détection automatique.

### Résultats de la phase 1.1

Un fichier français synthétique de la voix Windows a servi de **test technique**. Référence « J’ai acheté du tissu pour quatre-vingts dinars ». Ce n’est pas un enregistrement au micro. Les durées incluent le chargement et dépendent de l’état du cache du système. Le premier essai Tiny inclut aussi le coût d’initialisation de la bibliothèque.

| Modèle | Réglage | WER | CER | Temps | Montant après normalisation |
| --- | --- | ---: | ---: | ---: | --- |
| Tiny | Beam 5, VAD | 33,3 % | 39,5 % | 9,065 s | 80 DT |
| Tiny | Beam 1, VAD | 33,3 % | 47,4 % | 2,758 s | Non reconnu |
| Tiny | Beam 5, sans VAD | 33,3 % | 39,5 % | 1,901 s | 80 DT |
| Tiny | Beam 5, VAD et prompt | 55,6 % | 39,5 % | 1,672 s | Non reconnu |
| Small | Beam 5, VAD | 22,2 % | 31,6 % | 8,691 s | 80 DT |
| Small | Beam 1, VAD | 22,2 % | 31,6 % | 7,641 s | 80 DT |
| Small | Beam 5, sans VAD | 22,2 % | 31,6 % | 8,003 s | 80 DT |
| Small | Beam 5, VAD et prompt | 22,2 % | 31,6 % | 10,158 s | 80 DT |

Les deux modèles ont chargé et transcrit sur CPU en int8. Small a écrit « 80 dinars » dans les quatre essais, contre « 80 d’inheur » pour Tiny avec beam 5 et VAD. Le WER/CER compte également l’écart entre « quatre-vingts » et « 80 ». Le test ne permet pas de conclure sur la qualité en tunisien ou en situation mixte. Tiny et beam 5 avec VAD restent activés tant que les prises au micro n’ont pas été comparées. Pour essayer Small à la main sans changer le fichier de configuration, définir `$env:WHISPER_MODEL_PATH = './models/faster-whisper-small'` avant de démarrer le backend depuis la même console.

**Vérification de l’analyse sur texte avec Qwen réel** (`/voice/chat`, accès Supabase bloqué pendant l’essai) : « J’ai acheté du tissu pour 80 d’inheur » → 1 achat de 80 DT, matières premières, 32,04 s. « شريت قماش بخمسين دينار » → 1 achat de 50 DT, matières premières, 27,74 s. « خلّصت transport vingt dinars » → 1 dépense de 20 DT, transport, 31,10 s. Ces temps couvrent l’appel à l’API Voice sur texte, sans phase de transcription.

**Régressions.** Pytest standard : 100 réussis, 11 scénarios Ollama ignorés dans cette exécution, 54 sous-tests réussis. Le build Vite réussit. L’avertissement sur la taille du bundle principal demeure. `git diff --check` réussit et les résultats OCR suivis restent identiques.

**Validation restante.** Aucun fichier microphone de référence n’était disponible pour cette intervention. La prochaine étape est de mesurer WER/CER et exactitude métier sur les mêmes prises réelles avant de choisir le modèle par défaut. Le vocabulaire des nombres reste un ensemble de formes reconnues et les montants incertains exigent une réponse de Baya. Le rapprochement d’un paiement avec une dette ou une transaction existante reste à traiter dans le parcours financier.

## Phase 1 — Stabilisation technique et Voice

### Corrections appliquées

- Le lanceur utilise `venv\Scripts\python.exe`, vérifie les ports 8000 et 5173 et laisse en place les processus qui les occupent. Vite utilise un port fixe. L’API autorise les origines locales de Vite et de Vite Preview.
- `batch_test.py` charge PaddleOCR et lance le traitement uniquement en exécution directe. La collecte pytest standard peut se dérouler sans régénérer les résultats suivis.
- Le venv utilise Python 3.10.8. Installation de Faster Whisper 1.2.1, PyAV 17.1.0 et pyttsx3 2.99, avec pywin32 312 pour Windows. Le manifeste déclare également httpx, que l’OCR importe directement. `pip check` réussi.
- Ajout des seules variables Voice absentes dans la configuration locale, avec Qwen2.5 3B Instruct déjà installé et le modèle `models/faster-whisper-tiny` existant. La configuration de l’assistant du passeport reste indépendante. Un chemin Whisper relatif est résolu depuis la racine du projet.
- La saisie permet de tester Ollama seul et de reprendre après un échec du micro. Le texte transcrit est proposé à la correction avant analyse. Les erreurs de capture, transcription, analyse et lecture sont affichées en français ou en tunisien. Les détails techniques restent côté API.
- Dans le cas d’une seule opération, un « hier » explicite fixe la veille quand la phrase ne contient pas aussi « aujourd’hui ». Lorsque le statut de paiement manque à la confirmation, Voice pose la question avant l’écriture. Le client bloque une précision monétaire incompatible avec la base.
- La synthèse Windows produit le WAV via SAPI. Le navigateur et le backend vérifient la langue avant de choisir une voix, y compris pour un message mixte contenant de l’arabe. Une voix forcée doit correspondre à la langue.

### Résultats mesurés

| Vérification | Résultat |
| --- | --- |
| Ollama seul | Modèle local `qwen2.5:3b-instruct` détecté. Appel direct à `/api/generate` réussi. Aucun modèle téléchargé. |
| Voice texte | `/voice/chat` a extrait une dépense de 80 DT pour le bois et un revenu de 500 DT pour une vente. Les deux réponses signalent une écriture non tentée. |
| Transcription réelle | Chargement du modèle Whisper local sur CPU en environ 6 secondes. `/voice/transcribe` a répondu 200 pour WAV, WebM/Opus, Ogg/Opus et MP4/AAC, à partir d’un échantillon français généré par la voix Windows. Les quatre transcriptions ont mal reconnu « quatre-vingts », d’où la relecture avant analyse. |
| Synthèse Windows | Deux WAV français générés sur la même série de tests. Les réponses tunisienne et mixte arabe ont signalé l’absence de voix adéquate. |
| Démarrage | Uvicorn et Vite ont répondu sur leurs ports usuels. Les pages accueil, Voice, OCR, Mon argent, passeport, jumeau et financement renvoient HTTP 200. Avec 8000 occupé, le lanceur a quitté avec le code 1 et le processus en écoute répondait toujours. |
| CORS et données | Prévols des origines locales sur 5173 et 4173 acceptés, origine externe rejetée. Transactions, passeport, commandes et scoring ont répondu HTTP 200 avec des connexions Supabase forcées en lecture seule. Les deux simulateurs ont répondu HTTP 200. |
| Compilation | Build Vite réussi. Avertissement sur le bundle principal au-dessus de 500 kB. |
| Pytest standard | `venv\Scripts\python.exe -B -m pytest -p no:cacheprovider backend tests -q` : 96 réussis, 11 Ollama ignorés dans cette exécution, 43 sous-tests réussis. Les fichiers `data/ocr/results/` sont identiques à leur état initial. |
| Date de vente | Nouvel appel réel avec « j’ai reçu 500 DT hier » : revenu de 500 DT, date du 5 décembre pour une exécution le 6 décembre. |
| OCR réel | `POST /ocr/extract` HTTP 200 pour une facture française du projet, avec PaddleOCR et Qwen. Connexion à la base interdite pendant l’essai. |
| Premier passage Ollama en direct | 7 réussis, 4 échecs sur les corrections de montant, l’annulation, le libellé de la dépense et la séparation de deux dépenses en derja. Après ce passage, traitement déterministe des actions et corrections explicites, conservation du contexte bois dans le libellé, exemple de deux dépenses dans le prompt et température fixée à zéro. |
| Deuxième passage Ollama en direct | 9 réussis, 2 échecs. La correction, l’annulation et le libellé de dépense ont passé. Le modèle a encore renvoyé un résultat invalide pour un achat sans montant et n’a pas séparé deux dépenses explicites en derja. Des règles limitées aux formulations reconnues traitent désormais ces deux cas sans inventer de montant. |
| Relance ciblée finale | Les 2 cas en échec ont réussi, avec 9 tests désélectionnés. La dernière suite standard complète compte 96 réussites. |

### Tester Voice dans le navigateur

1. Dans PowerShell, lancez `ollama list`. Les modèles doivent inclure `qwen2.5:3b-instruct`. Si le serveur ne répond pas, ouvrez Ollama ou exécutez `ollama serve` dans une fenêtre séparée.
2. Lancez `start-demo.bat`, puis ouvrez `http://127.0.0.1:5173/assistant-vocal`. Sélectionnez **Français** ou **تونسي**. Dans **Écrire à la place**, entrez « Aujourd’hui, j’ai dépensé 80 DT pour acheter du bois », puis cliquez sur **Analyser**. Vérifiez le montant et le type dans le résumé. Cliquez sur **Annuler** pour une vérification sans écriture.
3. Cliquez sur le micro. Dans l’autorisation du navigateur, choisissez **Autoriser**. Si elle a été refusée, ouvrez les paramètres du site via l’icône à gauche de l’adresse, réglez **Microphone** sur **Autoriser**, puis rechargez la page. Vérifiez également l’accès au microphone pour les applications de bureau dans **Paramètres Windows → Confidentialité → Microphone**.
4. Parlez, arrêtez l’enregistrement, puis corrigez la transcription, en particulier le montant. Cliquez sur **Analyser**. Essayez ensuite en tunisien avec « اليوم صرفت ثمانين دينار على الخشب ». Une réponse écrite reste disponible quand la voix arabe manque.

### Limites et étape suivante

Le microphone navigateur réel, un enregistrement de derja par une personne et l’écriture bout en bout dans une base de test restent à valider. La reconnaissance de montants par le modèle tiny reste variable. Les limites de reprise après une coupure réseau et de détection des doublons du rapport initial restent des travaux P1. Aucune transaction de test n’a été insérée en base partagée. Aucun changement de schéma, modèle remplacé, commit ou push.

## Audit initial — référence avant la phase 1

## Diagnostic

Le backend répond, React compile et Supabase est accessible en lecture seule. Mon argent, le passeport, la liste des commandes et le scoring reçoivent des données de la base. Les deux simulateurs renvoient des résultats cohérents sur les exemples vérifiés. **Voice est bloqué dans cet environnement** dès la configuration de la transcription et du dialogue. **L’OCR peut confirmer une facture entièrement payée dans les tests avec base simulée**. Une extraction complète avec Ollama et une écriture réelle restent à valider.

Audit sur `feature/ocr_eya`, HEAD `d864a34` (`scoring`). Aucun conflit dans l’index et aucun changement de branche. État local initial d’après `git status` : `frontend.zip` supprimé, `AGENTS.md` et `requirements.zip` non suivis. La comparaison à la branche distante repose sur la référence Git locale. Aucun code métier, schéma ou contenu de la base n’a été modifié. Aucun commit ni push.

## Architecture et intégration

| Couche | Architecture constatée |
| --- | --- |
| Application | `backend/main.py` monte sept routeurs FastAPI. `frontend/src/App.jsx` assemble accueil, Mon argent, passeport, OCR, Voice, jumeau et financement. Vite produit `index.html` et une entrée OCR autonome `ocr.html`. |
| Données | `backend/common/db.py` charge la configuration PostgreSQL. `common/transactions.py` mutualise catégories, opérations et justificatifs. Le dashboard, le jumeau et le scoring disposent aussi de données CSV de démonstration selon leur configuration. Mon argent appelle directement le routeur transactions. |
| IA | OCR : OpenCV et PaddleOCR, analyse financière et contrôles déterministes, Ollama. Voice : MediaRecorder, Faster Whisper, conversation avec Ollama, lecture navigateur et pyttsx3. L’assistant du passeport a son propre fournisseur dans `backend/assistant/llm.py`. |
| BI et vérification | Scripts SQL dans `database/`, notes BI dans `README_BI.txt` et `backend/dashboard/README.md`. Aucun livrable Power BI suivi trouvé sous `powerbi/`. Tests sous `backend/tests` et dans les modules OCR, Voice, Common, jumeau et Scoring. |

### Routes FastAPI

OpenAPI expose 26 chemins. `GET /`, `GET /health`, `GET /openapi.json`, `GET /voice/test` et `GET /ocr/test` répondent 200 via TestClient. Les routes `/test` répondent avec un message fixe.

| Domaine | Contrats relevés |
| --- | --- |
| Voice | POST `/voice/chat`, `/voice/transcribe`, `/voice/audio`, `/voice/speech`. GET `/voice/test`. |
| OCR | POST `/ocr/extract`, `/ocr/confirm`. GET `/ocr/test`. |
| Transactions | GET `/transactions/categories`, `/transactions/user/{user_id}`. POST `/transactions`, `/transactions/{id}/confirm`, `/transactions/{id}/evidence`. DELETE `/transactions/{id}`. |
| Passeport et assistant | GET `/dashboard/test`, `/dashboard/{user_id}`, `/assistant/test`, `/assistant/suggestions`, `/assistant/resume/{user_id}`. POST `/assistant/ask`. |
| Simulateurs | GET `/financial-twin/{user_id}/orders`, `/scoring/{user_id}`. POST `/financial-twin/calculate`, `/scoring/simulate-financing`. |

Le client principal et celui de l’OCR ciblent `VITE_API_URL` ou `http://localhost:8000`. Les contrôles CORS simulés passent pour `http://localhost:5173` et échouent pour `http://127.0.0.1:5173` et `http://localhost:4173`. Un serveur Uvicorn lancé sur un port local éphémère a répondu HTTP 200 sur `/health`, puis a été arrêté. L’intégration dans un navigateur reste à valider.

### Supabase et précision monétaire

`SELECT 1` a réussi avec `transaction_read_only=on`. Les lectures applicatives ont également été exécutées avec des connexions forcées en lecture seule. Résultats HTTP 200 pour catégories (10), transactions du compte de démonstration (152), dashboard, commandes du jumeau (6) et scoring (source Supabase). L’agrégat comprend 144 confirmations, dont 126 paiements intégraux, 13 paiements partiels et 5 paiements en attente. Huit opérations restent en attente de confirmation. Ces volumes décrivent le jeu accessible pendant l’audit. Sa provenance métier n’a pas été vérifiée.

Le schéma déployé stocke `transactions.amount_tnd` en `numeric(10,2)`. Le même format est utilisé pour prix et avances de commandes ainsi que leurs coûts et apports. `transactions` contient le type, la source et les statuts, sans devise par ligne, référence documentaire ni montant partiel. `evidence` contient des métadonnées, sans image ni lien de stockage. `135.000 DT` doit être interprété comme 135 DT. Un montant réellement à trois décimales, tel `135.001 DT`, dépasse la précision actuelle.

## Problèmes et corrections proposées

Les niveaux « bloquante », « élevée », « moyenne » et « faible » expriment l’impact sur le parcours ou la fiabilité des données. Les corrections ci-dessous restent à réaliser.

| Priorité et gravité | Constat et cause | Fichiers concernés | Correction proposée |
| --- | --- | --- | --- |
| P0 · Bloquante | Voice audio répond 503. `WHISPER_MODEL_PATH` est absent. `models/faster-whisper-tiny` contient notamment `model.bin`, la configuration et le tokenizer. `faster-whisper`, `av` et `pyttsx3` manquent au venv. Le chargement du modèle reste à tester. | `requirements.txt`, `backend/voice/transcription_service.py`, `backend/voice/router.py` | Rétablir les dépendances déjà déclarées après vérification de leur compatibilité Windows/Python, pointer vers le modèle local, puis tester un WAV français et un WAV tunisien sans téléchargement. Mesurer la latence du rechargement par prise. |
| P0 · Bloquante | Voice texte répond 503, `OLLAMA_MODEL` absent. La sonde du serveur Ollama par défaut échoue. `OLLAMA_BASE_URL` est absent et Voice utilise par défaut le loopback sur 11434. `LLM_MODEL` est présent mais concerne l’assistant du passeport. L’OCR utilise `OCR_LLM_MODEL` et son URL locale définie dans le code. | `backend/voice/llm_provider.py`, `backend/assistant/llm.py`, `backend/ocr/llm_client.py`, `.env.example` | Tester le service et la liste des modèles déjà installés, documenter chaque variable, valider la saisie texte Voice en français et derja avant le microphone. |
| P0 · Élevée | Le navigateur capture via `getUserMedia` et MediaRecorder, envoie un multipart à `/voice/transcribe`, puis le texte à `/voice/chat`. Le backend contrôle suffixe et taille (20 Mo). Permission micro, format réel et reconnaissance tunisienne restent à vérifier. La langue tunisienne passe par la détection de Whisper. | `frontend/src/pages/VoiceAssistant.jsx`, `frontend/src/api.js`, `backend/voice/router.py` | Tester depuis localhost avec micro autorisé puis refusé, relever séparément upload, transcription et extraction. Valider chiffres et mélange français/derja sur enregistrements connus. |
| P0 · Élevée | `POST /voice/speech` répond 503 avec `language=FRENCH` faute de pyttsx3. Une voix forcée via `VOICE_TTS_VOICE_ID` est choisie sans contrôler sa langue et le mode mixte accepte aussi une voix française ou anglaise. | `backend/voice/speech_service.py`, `frontend/src/pages/VoiceAssistant.jsx` | Vérifier les voix Windows et navigateur. Exiger une voix arabe pour le texte arabe. Garder la réponse visible et indiquer simplement si la lecture est indisponible. |
| P0 · Élevée | L’origine CORS est unique. Un port choisi automatiquement par Vite, l’adresse 127.0.0.1 côté frontend ou Vite Preview bloquent les requêtes. Le lanceur peut tuer les processus sur les ports 8000 et 5173 et utilise le Python courant. | `backend/main.py`, `frontend/vite.config.js`, `start-demo.bat` | Documenter une origine de référence, rendre les origines locales autorisées configurables, réserver le port Vite et faire pointer le lanceur vers le venv en signalant les conflits de port. |
| P0 · Moyenne | `pip check` vérifie les relations entre paquets installés. Il laisse passer l’écart avec les dépendances Voice déclarées. `httpx` est installé et importé directement par l’OCR mais absent des manifestes examinés. | `requirements.txt`, `backend/ocr/requirements.txt`, `backend/ocr/llm_client.py` | Vérifier l’environnement contre les manifestes et déclarer la dépendance directe. Ajouter un contrôle d’import et de disponibilité par module. |
| P0 · Moyenne | Pytest avec découverte par défaut importe `batch_test.py`. Ce script lance PaddleOCR à l’import et réécrit des résultats suivis. | `backend/ocr/batch_test.py`, `data/ocr/results/` | Encadrer le script par un point d’entrée explicite, configurer la découverte et écrire les évaluations dans un dossier de sortie dédié. |
| P0 si exposition hors démo · Élevée | L’identité vient du client ou de l’URL. Les opérations par identifiant et les lectures de dossier n’appliquent pas de vérification d’appartenance dans les routeurs. Le bouton conseiller est une séparation d’interface signalée comme telle. | `frontend/src/main.jsx`, `backend/transactions/router.py`, `backend/common/transactions.py`, `backend/scoring/router.py`, `frontend/src/pages/MicrofinanceReadiness.jsx` | Réserver la configuration actuelle à la démonstration locale. Avant exposition, dériver l’utilisateur de sa session et contrôler l’appartenance et le rôle côté API. |
| P1 · Élevée | OCR propose extraction, correction humaine, confirmation du rôle et du paiement. L’API limite la sauvegarde aux factures entièrement payées et égales au montant réglé. L’image est temporaire. La confirmation n’appelle pas le rattachement de justificatif. | `backend/ocr/router.py`, `backend/ocr/schemas.py`, `frontend/src/ocr/OCRScanner.jsx`, `backend/common/transactions.py` | Valider une facture payée avec une base simulée. Expliquer les limites dès le début du parcours. Conserver le blocage des documents ambigus, devis et justificatifs de paiement isolés tant que leur traitement métier n’est pas validé. |
| P1 · Élevée | La création commune accepte un montant en `float` sans garde sur deux décimales, laisse la date vide devenir la date courante et remplace certaines catégories inconnues. Voice peut mapper un état de paiement non reconnu vers `Paid`. OCR valide la précision en amont, puis reconvertit en flottant. | `backend/common/schemas.py`, `backend/common/transactions.py`, `backend/ocr/router.py`, `frontend/src/pages/VoiceAssistant.jsx` | Centraliser validation `Decimal`, limites PostgreSQL, date, type, catégorie et état de paiement. Faire confirmer les champs incertains. Préserver le contrat JSON des lecteurs existants. |
| P1 · Élevée | La confirmation OCR crée puis confirme via deux écritures et conserve les clés de rejeu en mémoire. Voice fait aussi deux appels réseau et garde certains identifiants dans des références React. Après rechargement, panne ou changement d’instance un rejeu peut recréer une opération. Aucune recherche de doublon métier commune aux trois sources. | `backend/ocr/router.py`, `frontend/src/pages/VoiceAssistant.jsx`, `backend/transactions/router.py`, `backend/common/transactions.py` | Rendre atomique l’écriture d’une opération déjà confirmée, et expliciter les garanties de rejeu possibles avec le schéma. Chercher les doublons potentiels sur utilisateur, montant, date, type, catégorie et référence si disponible. Demander confirmation avant une seconde écriture. |
| P1 · Élevée | Le passeport additionne correctement les revenus et charges confirmés et distingue les ventes totalement réglées. `creances` fait ventes moins ventes payées et compte donc intégralement les ventes partielles. `solde_net` est un écart comptable. Les totaux Mon argent portent sur 500 lignes maximum, contrairement au passeport. | `backend/dashboard/kpis.py`, `backend/dashboard/router.py`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/pages/Money.jsx`, `frontend/src/api.js` | Donner des noms explicites aux totaux, distinguer ventes payées, en attente et partielles de reliquat inconnu. Centraliser les agrégats dans le backend et paginer les opérations. Afficher la provenance des données et le statut documentaire sans promettre un fichier absent. |
| P1 · Moyenne | Le dashboard convertit les valeurs PostgreSQL en flottants et calcule sur ces valeurs. Son mode CSV est sélectionné en l’absence de configuration, sans champ de provenance explicite dans la réponse du dashboard. | `backend/dashboard/data.py`, `backend/dashboard/kpis.py`, `backend/dashboard/router.py`, `frontend/src/pages/Dashboard.jsx` | Agréger en SQL numérique ou avec Decimal, afficher la provenance dans le passeport, et utiliser les mêmes définitions dans Power BI. |
| P2 · Moyenne | Le jumeau expose quatre scénarios et réutilise les avances et apports connus. La quantité, le prix unitaire et la ventilation matériaux/autres restent à saisir ensemble, même pour certains cas où seuls coûts globaux et avances suffiraient. Le CSV de commandes utilise une seule ligne de coût par identifiant. | `frontend/src/pages/FinancialTwin.jsx`, `backend/financial_twin/router.py`, `backend/dashboard/data.py` | Demander une donnée à la fois et par scénario. Calculer le besoin dès que coûts globaux, avance et apport sont connus. Garder le coût estimé clairement marqué et traiter les coûts multiples pareil dans les deux sources. |
| P2 · Moyenne | Le prêt utilise de l’intérêt simple sur le capital initial, avec frais répartis dans le total. Les frais inconnus sont proposés à zéro et l’interface affiche intérêt et frais séparés. Le jumeau a ses propres paramètres de durée. | `backend/scoring/financing_simulation.py`, `frontend/src/pages/MicrofinanceReadiness.jsx`, `backend/financial_twin/calculations.py`, `backend/financial_twin/schemas.py` | Afficher le coût complet intérêt + frais, l’hypothèse de frais zéro si inconnus et la méthode. Vérifier les écarts d’arrondi entre total et mensualité multipliée par la durée. Harmoniser ou expliquer les durées des deux simulateurs. |
| P2 · Moyenne | Le score pondère cinq dimensions sur 12 mois et renormalise sur celles évaluables. Une couverture faible réduit la portée du score. La qualité documentaire repose sur des enregistrements et méthodes déclarées. La capacité de remboursement dépend d’hypothèses renseignées. | `backend/scoring/config.py`, `backend/scoring/calculations.py`, `backend/scoring/data.py`, `frontend/src/pages/MicrofinanceReadiness.jsx` | Garder couverture et données manquantes au premier plan. Décrire exactement ce que documente une métadonnée. Présenter le score comme préparation du dossier et la capacité comme hypothèse à vérifier. |
| P3 · Moyenne | Les pages principales utilisent le dictionnaire global et le RTL. Voice conserve de nombreux états, boutons et erreurs en français, parfois en anglais depuis l’API. Jumeau et sections conseiller demandent plusieurs chiffres à l’écran. Le contrôle visuel et audio sur navigateur reste à faire. | `frontend/src/i18n.jsx`, `frontend/src/pages/VoiceAssistant.jsx`, `frontend/src/pages/FinancialTwin.jsx`, `frontend/src/pages/MicrofinanceReadiness.jsx` | Traduire les états Voice en derja, afficher une action principale à la fois, réserver le détail au conseiller ou au mode développeur. Vérifier clavier, contraste, petits écrans et RTL. |
| P4 · Faible | Le build signale un bundle principal de 542,67 kB minifié. Les pages sont importées au démarrage. | `frontend/src/App.jsx`, `frontend/vite.config.js` | Mesurer le chargement et différer les pages lourdes si nécessaire après stabilisation. |

## Vérifications exécutées

- Python 3.10.8 du venv. `pip check` réussi. Versions observées : FastAPI 0.162.5, Uvicorn 0.54.0, Pydantic 2.14.4, psycopg 3.2.13, PaddleOCR et PaddlePaddle 3.2.0, PaddleX 3.2.1, OpenCV contrib 4.10.0.84, pytest 9.2.0.
- Node 22.16.0 et npm 10.9.2. `npm ls --depth=0 --prefix frontend` réussi : React/React DOM 19.3.1, Recharts 3.11.3, Vite 8.4.1 et plugin React 6.3.1. Le build a produit les deux entrées HTML et signalé la taille du bundle principal.
- `venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -o 'python_files=test_*.py' backend tests -q` : **93 réussis, 11 ignorés, 41 sous-tests réussis**. Les tests ignorés exigent Ollama en direct et une activation explicite. Un avertissement de dépréciation OpenTelemetry remonte de FastAPI.
- Une première collecte trop large a lancé le script OCR par import et régénéré six JSON suivis. Le processus lancé pour cette collecte a été arrêté et les six résultats ont été remis à leur état initial. Cette collecte ne compte pas dans le résultat de la suite.
- OCR : une image invalide reçoit HTTP 400. Confirmation couverte par les tests avec écritures simulées. Aucun test de persistance réelle en base partagée.
- Jumeau : 10 produits à 30 DT, 100 DT de matières, 50 DT d’autres coûts, 50 DT d’avance et 20 DT d’apport. Avec +10 % sur les matières, le gain estimé passe de 150 à 140 DT et le besoin de financement de 80 à 90 DT.
- Financement : 1 000 DT sur 12 mois à 12 %, avec 20 DT de frais. Intérêt 120 DT, remboursement total 1 140 DT, mensualité estimée 95 DT. La capacité reste indéterminée quand les trois hypothèses mensuelles manquent.
- Scoring : HTTP 200 sur Supabase, score indicatif 79,4 avec couverture de 100 % pour ce jeu et cette fenêtre. Ce résultat dépend des données et de la date d’évaluation.
- Vérifications restantes : microphone et synthèse réels, compréhension Ollama sur français et derja, extraction PaddleOCR suivie de l’analyse Ollama, validation navigateur des vues et comparaison des mesures Power BI avec les agrégats API.

## Ordre de reprise et validation manuelle

1. **P0 — Voice et démarrage local.** Depuis la racine, lancer `venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000` après contrôle du port. Depuis `frontend/`, lancer `npm.cmd run dev`, ouvrir `http://localhost:5173` et vérifier `/health` et `/docs`. Après correction de la configuration Voice, tester une dépense et une vente en texte sans les enregistrer. Refaire les deux avec le micro, tester un refus de permission et vérifier qu’une réponse arabe reste lisible si aucune voix arabe n’est disponible.
2. **P1 — Écritures et nombres fiables.** Sur une base de test autorisée ou avec persistance simulée, scanner une facture JPEG payée de 135.000 DT, vérifier le type, le montant, la date et le paiement, puis confirmer. Simuler un double clic, un échec réseau et un rejeu par Voice. Vérifier la présence d’une seule opération confirmée et la cohérence entre Mon argent et le passeport. Tester aussi une facture partielle, un devis, un bordereau et un montant de 135.001 DT.
3. **P2 — Simulations.** Rejouer les deux exemples chiffrés du rapport, tester une avance absente ou des coûts inconnus et vérifier l’absence d’écriture. Vérifier le score avec une couverture partielle et les hypothèses de remboursement manquantes.
4. **P3 — Démo.** Parcourir en français et en derja les vues quotidiennes et conseiller, au clavier et à largeur réduite. Vérifier les écrans vides, les messages d’erreur, la provenance des données et la lisibilité RTL.

La prochaine intervention prioritaire est le rétablissement de Voice en commençant par `/voice/chat` en texte et `/voice/transcribe` avec un fichier local. Ces deux contrôles permettent de diagnostiquer chaque service avant de mobiliser le micro et la confirmation.

## Phase 4 — Stabilisation OCR et opérations financières — 7 décembre 2026

Cette section remplace, pour les parcours OCR, Voice et saisie manuelle, les constats antérieurs indiquant que leur raccordement à `/finance/v2` restait à faire. La base Supabase et les modèles PaddleOCR, Whisper et Qwen n’ont pas été modifiés.

- En `local_v2`, OCR peut poursuivre les factures et les `Receipt` après clarification du rôle du document. Un ticket commercial peut passer par la correction et la confirmation financière; un justificatif de versement doit être rapproché d’une opération existante. Il ne crée pas une nouvelle transaction. Devis, bons de livraison et transactions non professionnelles ne sont pas autorisés comme écritures. En `supabase_v1`, la restriction historique aux factures est conservée.
- Répondre oui au caractère professionnel mène aux informations manquantes et à la revue financière, sans écrire en base. Les tickets et versements restent sur `/finance/v2`, sans repli vers `/ocr/confirm`. L’identifiant du document est présenté comme une référence de document en V2.
- FinanceReview conserve le choix humain et la confirmation finale. Les identifiants de rejeu sont conservés après une erreur réseau; les soumissions et les sélections d’opération existante sont protégées contre les doubles clics. Choisir une opération pour un versement ne crée pas une deuxième opération. Aucun rattachement ou archivage de fichier n’est annoncé par ces parcours.
- Les soldes inconnus restent inconnus : `payments: null` n’est pas assimilé à `payments: []`. Les catégories sont traduites uniquement à l’affichage; leurs valeurs canoniques envoyées à l’API ne changent pas. Les composants financiers existants et la correction CTranslate2 avant PaddleOCR dans `backend/main.py` sont conservés.

### Validation de phase 4

- `venv\Scripts\python.exe -m unittest discover -s backend\tests -v` : **8 tests réussis**.
- `database\local_v2.ps1 -PgBin <PostgreSQL 17 bin> -Action test -ApiPort 8012` : assertions SQL annulées par `ROLLBACK` et **6 tests**, dont un garde V1 et cinq tests HTTP V2; couvre notamment 523,440 TND / 300,000 TND / reste 223,440 TND, les doublons, les rejeux, et la distinction entre paiement inconnu et zéro confirmé. Une première invocation sans `-PgBin` a échoué avant les tests; la commande relancée avec le chemin PostgreSQL local a terminé avec succès.
- `C:\nvm4w\nodejs\npm.cmd --prefix frontend run build` : réussi. Avertissement de taille préexistant : bundle principal 536,87 kB minifié.
- `venv\Scripts\python.exe -m unittest discover -s tests -v` : **0 test découvert**; ce n’est pas une validation réussie.
- Le navigateur a exercé avec réponses API simulées le ticket partiellement payé en OCR, le rejeu après erreur avec les mêmes identifiants, le blocage du double clic, le doublon Voice et le choix d’une opération existante sans confirmation de nouvelle transaction. La saisie manuelle a montré payé et reste « Inconnu » et a été annulée avant écriture. Ces essais ne valident ni la vraie extraction IA ni la persistance navigateur.
- Non validés de bout en bout dans cette intervention : OCR réel avec un document lisible, justificatif de versement visuel relié à une opération, facture entièrement payée visuellement, rejet non professionnel, correction de montant en Voice, ordre Voice puis OCR et écriture depuis chaque interface. Les tests backend ne remplacent pas ces parcours navigateur.

### Vérifications manuelles restantes

Avec le lanceur local V2, vérifier `/environment` = `local_v2`, backend `127.0.0.1:8012`, frontend `127.0.0.1:5174`, et confirmer qu’aucun test n’écrit sur Supabase. Dans l’interface, parcourir successivement : un ticket commercial partiellement payé avec type/catégorie/rôle à confirmer; une facture entièrement payée; un justificatif de versement rattaché à une opération existante; un document non professionnel; correction de montant; annulation; doublon potentiel; double clic et rejeu après erreur; saisie manuelle. Vérifier qu’aucun parcours incomplet n’annonce une écriture réussie et qu’un versement existant ne crée pas une opération supplémentaire.

## Finalisation — accès unifié aux modes de collecte — 7 décembre 2026

- L’accueil présente maintenant une carte principale « Enregistrer une opération » / « نسجّل عملية » et conserve les quatre espaces Mon argent, Passeport financier, Tester une idée et Préparer mon financement.
- La carte commune ouvre une sélection bilingue et RTL/LTR : Scanner un document, Parler avec l’assistant ou Écrire une opération. Les deux premiers réutilisent leurs pages existantes; le troisième ouvre Mon argent avec le formulaire ManualFinance existant développé. La navigation interne garde correctement la route avec son ancre.
- Les trois modes restent des parcours séparés : le brouillon OCR n’est pas encore partagé avec Voice ou Manual. Cette intégration impliquerait de mutualiser leur état et les validations/idempotences; elle est laissée hors de cette finalisation pour éviter les doubles écritures.
- Le test navigateur local, avec réponses OCR simulées et sans appel d’extraction IA ni confirmation d’écriture, a vérifié qu’une facture et un `Receipt` clarifié comme ticket commercial sont acceptés par le parcours V2 et que le bouton « Oui » ouvre les champs de correction. Montant, fournisseur/client, référence, date, type, catégorie et paiement sont accessibles. Pour le ticket témoin, l’aperçu affiche 523,44 DT, 300 DT payés et 223,44 DT restants. La date de facture 05/12/2026 est conservée, tandis que la date de paiement reste vide. Continuer sans cette date affiche l’instruction de la saisir et n’appelle pas `/finance/v2/operations`.
- Les tests locaux V2 couvrent aussi la vente de 450 DT, avance de 150 DT et reste de 300 DT, ainsi que le ticket partiel de 523,440 DT et son doublon Voice; les scénarios sont annulés par le harness de test.

### Validation de cette finalisation

- `venv\Scripts\python.exe -m unittest discover -s backend\tests -v` : **8 réussis**.
- `venv\Scripts\python.exe -m unittest discover -s backend\ocr\tests -v` : **7 réussis**, incluant les restrictions du contrat historique `/ocr/confirm` sur reçus, versements, paiements partiels et montants.
- `database\local_v2.ps1 -PgBin <PostgreSQL 17 bin> -Action test -ApiPort 8012` : assertions SQL avec `ROLLBACK`, **6 tests réussis** (garde V1 et cinq tests HTTP V2).
- `C:\nvm4w\nodejs\npm.cmd --prefix frontend run build` : réussi; avertissement de bundle principal à 539,46 kB minifié.
- Navigateur sur `127.0.0.1:5174` : accueil à cinq cartes, sélection des trois modes en français et en arabe (RTL), et accès au formulaire manuel ouvert sur Mon argent. `/environment` sur `127.0.0.1:8012` a confirmé `local_v2`; PostgreSQL répond sur `127.0.0.1:55432`.
- `git diff --check` : réussi. Aucun test de persistance navigateur ni d’extraction PaddleOCR réelle n’a été exécuté. La séquence complète Voice puis OCR et le partage d’un brouillon ne sont pas validés. CTranslate2 reste importé avant les routeurs qui initialisent PaddleOCR dans `backend/main.py`; aucun modèle, prompt, dépendance, schéma, migration ou configuration Supabase n’a été modifié.

## Passeport financier — indicateurs V2 et chatbot local — 7 décembre 2026

- En `local_v2`, le dashboard lit les opérations de `riz9i_finance.v_transactions` et les agrégats de `riz9i_finance.v_dashboard_monthly`. Les KPI distinguent ventes et dépenses confirmées, leur différence, encaissements et décaissements par date de paiement, restes connus à recevoir/à payer et le nombre d’opérations dont l’historique de paiement reste inconnu. Les montants gardent jusqu’à trois décimales. La différence ventes-dépenses est explicitement présentée comme différente de la trésorerie disponible.
- Mon argent utilise le dashboard V2 sans refaire sa page; les détails montrent le total, le réglé et le restant, avec « Ajouter un versement » uniquement quand un solde confirmé est connu. Le formulaire de versement existant est ciblé sur cette transaction; il garde l’idempotence après erreur réseau et recharge les indicateurs après la réponse serveur. Les montants historiques inconnus restent affichés comme inconnus.
- Le chatbot utilise uniquement Ollama sur une adresse loopback et le modèle `OLLAMA_MODEL` (par défaut `qwen2.5:3b-instruct`); l’ancien réglage d’URL LLM externe est ignoré et les hôtes externes sont refusés avant toute requête. Les cinq questions prédéfinies sont calculées depuis les opérations, les vues V2 et Python, sans appel au modèle. Une demande non calculable retourne une limite explicite au lieu d’un résumé annuel hors sujet. Le résumé du passeport distingue également la différence comptable de la trésorerie.
- Validation locale V2 : 14 tests ciblés dashboard, assistant et Finance V2 réussis; le test Finance V2 a annulé ses écritures. Un `TestClient` en lecture seule a répondu 200 sur `/dashboard/1` et `/assistant/ask`; mode observé `local_v2`, champs de règlements présents et source de réponse `calcul`. Les tests Ollama mockés ont accepté `localhost` et refusé une URL externe sans requête réseau.
- Build React depuis `frontend/` : réussi; Vite signale un chunk principal supérieur à 500 kB. Aucune écriture n’a été faite sur Supabase, aucune migration, dépendance ou modèle n’a été modifié. Le test d’ajout de versement depuis l’interface reste à faire après redémarrage du backend local V2.
- Le navigateur avait confirmé le RTL et l’affichage des détails de règlement inconnus. Lors de cette correction, le backend actif sur `8012` a de nouveau été vérifié : `/environment` renvoie `local_v2` et `/dashboard/1` contient les champs de règlement attendus. Il n’a pas été redémarré. Aucun versement n’a été soumis depuis le navigateur.

## Correction finale — confirmation OCR V2 et retour Mon argent — 7 décembre 2026

- En local V2, les factures et les tickets commerciaux clarifiés passent par Finance V2. Les champs obligatoires absents ouvrent le formulaire de correction avec la liste des éléments à vérifier; une devise manquante peut être renseignée explicitement. Les devis affichent maintenant pourquoi ils ne peuvent pas devenir des dépenses réelles. Le contrat OCR historique reste réservé à Supabase V1.
- FinanceReview affiche « Confirmer et enregistrer » pour le parcours OCR et, à la différence des parcours Voice et Manual, expose le message réel de l’API V2. Les doublons, l’annulation, le verrou contre les doubles clics et les clés d’idempotence conservées lors d’un rejeu restent actifs.
- Après le succès de Finance V2, l’interface rejoint automatiquement `/mon-argent?transaction_id=…`; la transaction cible est défilée à l’écran et mise en évidence. `database/LOCAL_V2.md` décrit le nouveau libellé et le retour automatique.
- PostgreSQL local V2 a été vérifié sur `127.0.0.1:55432`; `/environment` sur `127.0.0.1:8012` a retourné `local_v2`. Les tests Finance confirment par insertion réelle dans le clone local, puis annulent les écritures. Les fixtures couvrent Mercerie Amina (135 DT payé), Boutique Jasmin (vente 450 DT, avance 150 DT), et Tissus El Medina (référence 78452, 523,440 DT, 300 DT payés, reste 223,440 DT).
- Essais navigateur sur `127.0.0.1:5174`, avec réponses OCR et Finance simulées sans écriture : parcours payé et redirection/surlignage; ticket clarifié avec les montants 523,440 / 300 / 223,440; erreur API affichée puis rejeu avec les mêmes identifiants d’opération et de versement; devis DV-122 de 890 DT sans appel Finance V2 ni legacy; champs de date, type et catégorie affichés pour un document incomplet. Les dates de paiement saisies durant ces essais étaient des valeurs de test uniquement, pas des dates extraites ou enregistrées.

### Validation de la correction OCR

- `database\local_v2.ps1 -PgBin <PostgreSQL 17 bin> -Action test -ApiPort 8012` : assertions SQL avec `ROLLBACK`, **6 tests réussis** sur le clone V2; les tests HTTP confirment les insertions et vérifient les soldes dans leurs transactions annulées.
- `C:\nvm4w\nodejs\npm.cmd --prefix frontend run build` : réussi. Avertissement de taille préexistant : bundle principal 543,26 kB minifié.
- `git diff --check` : réussi.
- Aucun nouvel essai PaddleOCR réel ni aucune écriture navigateur persistante. Les dates de paiement doivent toujours être confirmées à partir du justificatif ou de Baya; l’application ne les déduit pas de la date de facture. Aucun modèle, prompt, dépendance, schéma, migration ou accès Supabase n’a été modifié.
