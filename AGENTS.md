# AGENTS.md — RIZ9I

## 1. Mission

Tu es l'agent de développement chargé de stabiliser, améliorer et finaliser RIZ9I pour un hackathon d'inclusion financière en Tunisie.

Agis comme un développeur senior spécialisé en Python, FastAPI, React, intelligence artificielle, PostgreSQL, Business Intelligence et UX/UI.

Privilégie un prototype fonctionnel, fiable et démontrable plutôt qu'une architecture inutilement complexe.

## 2. Contexte métier

RIZ9I accompagne Baya, une artisane tunisienne qui fabrique et vend des produits artisanaux.

Baya :

- N'est pas informaticienne.
- Ne maîtrise pas la comptabilité.
- Est peu habituée à la digitalisation.
- Préfère parler plutôt qu'écrire.
- Comprend mieux les explications simples en dialecte tunisien.
- A besoin de comprendre ses achats, ses ventes et son argent.
- Souhaite développer son activité et accéder au microfinancement.

Chaque fonctionnalité doit apporter une réponse concrète à un problème de Baya.

## 3. Environnement technique

- Windows 10.
- Python 3.10.
- Environnement virtuel : venv.
- Backend : FastAPI et Uvicorn.
- Frontend : React et Vite.
- Base de données : Supabase PostgreSQL.
- Connexion PostgreSQL : psycopg.
- OCR : PaddleOCR.
- Prétraitement : OpenCV.
- LLM local : Ollama, qwen2.5:3b-instruct.
- Transcription vocale : Faster Whisper.
- Synthèse vocale : vérifier l'implémentation existante.
- Business Intelligence : Power BI.
- Versionnement : Git et GitHub.

Vérifier les versions et dépendances réellement présentes avant de les modifier.

## 4. Architecture existante

Le projet contient notamment :

- backend/ocr/ : extraction intelligente des documents financiers.
- backend/voice/ : transcription et assistant vocal.
- backend/common/ : connexion et opérations partagées.
- backend/scoring/ : analyse de préparation au financement.
- backend/main.py : application FastAPI et routeurs.
- frontend/src/ocr/ : interface OCR.
- frontend/src/pages/ : pages de l'application.
- frontend/src/components/ : composants React.
- frontend/src/App.jsx : navigation.
- frontend/src/i18n.jsx : traductions.
- database/ : scripts SQL et documentation.
- models/ : modèles locaux.
- tests/ et backend/tests/ : tests selon l'organisation existante.

Cette liste est indicative. Inspecter l'arborescence réelle avant toute intervention.

Ne pas recréer un module qui existe déjà.

## 5. Règles impératives de développement

- Préserver les fonctionnalités existantes et le travail des membres de l'équipe.
- Vérifier git status et les éventuels conflits avant toute modification.
- Ne pas changer de branche sans autorisation.
- Ne pas effectuer de commit, push, merge ou reset automatiquement.
- Ne jamais utiliser git reset --hard.
- Ne jamais supprimer les modifications locales de l'utilisateur.
- Ne jamais afficher les secrets de .env.
- Ne jamais exposer les identifiants Supabase dans React.
- Ne jamais réinitialiser la base de données.
- Ne pas exécuter les scripts SQL de reset ou seed.
- Ne pas modifier le schéma Supabase sans autorisation.
- Ne pas insérer de données de test dans la base partagée sans autorisation.
- Ne pas masquer une erreur avec des données fictives.
- Ne pas remplacer les modèles IA sans justification et autorisation.
- Ne pas installer de nouvelles dépendances importantes sans expliquer leur nécessité.
- Préférer les corrections ciblées aux réécritures complètes.
- Respecter les contrats des API existantes.

## 6. Expérience utilisateur

Toutes les interfaces destinées à Baya doivent être simples et accessibles.

Respecter les exigences suivantes :

- Interface web desktop responsive.
- Français et dialecte tunisien.
- RTL pour l'arabe.
- Grands boutons et textes lisibles.
- Icônes intuitives.
- Contrastes suffisants.
- Phrases courtes.
- Une question à la fois pour les parcours complexes.
- Préremplir les informations réellement disponibles.
- Réduire au maximum la saisie manuelle.
- Afficher uniquement les informations nécessaires.
- Prévoir les erreurs, chargements et résultats vides.
- Ajouter des explications vocales lorsque cela fonctionne.
- Ne jamais lire du texte arabe avec une voix française par défaut.
- Masquer les informations techniques et JSON dans un mode développeur.
- Séparer l'espace quotidien de Baya de l'espace technique du conseiller financier.

Exemples de vocabulaire :

- Mon argent : فلوسي
- Scanner une facture : نصوّر فاتورة
- Tester une idée : نجرّب فكرة
- Argent reçu : الفلوس اللي قبضتها
- Argent dépensé : الفلوس اللي صرفتها
- Argent manquant : الفلوس اللي ناقصتني
- Préparer mon financement : نحضّر ملف التمويل

## 7. Module OCR

Le module OCR a déjà fait l'objet de nombreux développements.

Fonctionnalités existantes ou à vérifier :

- Importation des images.
- PaddleOCR français et arabe.
- Prétraitement adaptatif.
- Analyse spatiale des fragments OCR.
- Extraction JSON avec Qwen.
- Contrôles déterministes Python.
- Normalisation des montants tunisiens.
- Validation des dates.
- Détection des paiements partiels.
- Calcul des acomptes et soldes.
- Correction humaine.
- Interface bilingue.
- Mode développeur.

Règles financières :

- 135.000 DT représente 135 dinars dans le format tunisien à trois décimales.
- DT et TND désignent le dinar tunisien.
- Les dates tunisiennes utilisent généralement JJ/MM/AAAA.
- Ne pas confondre date de facturation et date d'échéance.
- Ne pas inventer un montant ou un statut de paiement.
- Utiliser Decimal pour les calculs monétaires côté Python.
- Distinguer facture, reçu, devis, bon de livraison et justificatif de paiement.
- Un bordereau de paiement ne constitue pas automatiquement une nouvelle dépense.
- Une facture fournisseur adressée à Baya représente généralement un achat.
- Une facture émise par Baya représente généralement une vente.
- Lorsque le rôle de Baya est incertain, demander une confirmation.

Ne pas consacrer du temps à perfectionner l'OCR tant que le parcours principal n'est pas stabilisé.

## 8. Module Voice — priorité de réparation

Le module vocal développé par un membre de l'équipe ne fonctionne pas correctement dans l'environnement actuel.

Diagnostiquer séparément :

1. Autorisation du microphone et capture audio.
2. Envoi du fichier audio au backend.
3. Dépendances Python.
4. Chargement de Faster Whisper.
5. Transcription en français et en tunisien.
6. Configuration Ollama.
7. Compréhension financière du texte.
8. Confirmation des opérations.
9. Enregistrement dans Supabase.
10. Synthèse vocale.

Vérifier les chemins des modèles locaux et les variables de configuration réellement utilisées.

Vérifier notamment les paramètres OLLAMA_MODEL, OLLAMA_BASE_URL, LLM_MODEL et WHISPER_MODEL_PATH selon le code existant.

Ne pas supposer que toutes ces variables sont utilisées.

Ne pas télécharger de gros modèles sans autorisation.

Ne pas inventer une transcription si Whisper échoue.

Si la synthèse vocale arabe est indisponible, afficher une réponse textuelle et expliquer clairement la limite.

Prévoir une saisie textuelle de secours pour tester la compréhension financière indépendamment du microphone.

## 9. Enregistrement des opérations

Réutiliser backend/common/ et les API existantes.

Une opération doit être enregistrée uniquement après confirmation explicite de l'utilisateur.

Vérifier :

- Montant positif.
- Devise.
- Date.
- Catégorie.
- Type Income ou Expense.
- Statut de paiement.
- Utilisateur concerné.
- Source OCR, Voice ou Manual.
- Statut de confirmation.

Empêcher les insertions répétées par double clic et les répétitions accidentelles.

Ne pas afficher un succès avant confirmation du serveur.

Les données confirmées doivent apparaître dans Mon argent et le dashboard.

La base actuelle ne permet pas nécessairement de conserver les montants partiels, toutes les références ou les images originales.

Inspecter le schéma réel et respecter ses limites.

Ne pas arrondir silencieusement les montants incompatibles avec sa précision.

Ne pas prétendre qu'un justificatif est conservé si le fichier original ne l'est pas réellement.

## 10. Détection des doublons

Rechercher les opérations potentiellement identiques provenant de OCR, Voice ou Manual.

Comparer :

- Utilisateur.
- Montant.
- Date.
- Type d'opération.
- Catégorie.
- Référence du document lorsqu'elle est réellement disponible.

Une correspondance constitue un doublon potentiel, pas une preuve définitive.

Afficher une question simple :

« As-tu déjà enregistré cet achat ? »

« باية، الشراء هذا سجلناه قبل؟ »

Permettre de confirmer qu'il s'agit de la même opération ou d'une opération différente.

Ne jamais supprimer automatiquement une transaction.

## 11. Mon argent

La page doit permettre à Baya de comprendre simplement :

- Ses achats.
- Ses ventes.
- Ses dernières opérations.
- Les paiements connus.
- Les opérations en attente.
- La source des informations.
- Les justificatifs lorsqu'ils sont disponibles.

Utiliser les véritables données Supabase.

Ne pas confondre revenus enregistrés et argent réellement encaissé.

Ne pas présenter la différence entre ventes et dépenses comme le solde bancaire réel.

Ne pas inventer les acomptes absents de la base.

## 12. Jumeau numérique financier

Nom accessible : Tester une idée / نجرّب فكرة.

Le module doit permettre de tester :

- Une augmentation du prix des matières premières.
- Une modification du prix de vente.
- Une nouvelle commande.
- Le montant nécessaire pour commencer une commande.

Réutiliser les commandes, coûts et avances disponibles dans la base.

Préremplir les données connues.

Demander uniquement les informations manquantes.

Utiliser un parcours guidé plutôt qu'un grand formulaire comptable.

Afficher une comparaison avant/après, le gain estimé, le surcoût et le besoin de financement lorsque calculables.

Les calculs doivent être déterministes et testables.

Ne pas inventer le nombre de produits, leur prix unitaire ou la répartition des coûts.

Ne jamais créer de transaction réelle pendant une simulation.

## 13. Microfinancement et scoring

Créer une fonctionnalité utile à Baya et au conseiller financier.

### Espace Baya

Permettre de renseigner simplement :

- Le motif du financement.
- Le montant souhaité.
- La durée.
- Les hypothèses de taux et frais.

Afficher :

- Mensualité estimée.
- Coût du financement.
- Montant total à rembourser.
- Explication simple en tunisien et français.

Ne pas présenter une simulation comme une offre bancaire.

### Espace conseiller

Présenter :

- Historique financier.
- Revenus et dépenses enregistrés.
- Régularité de l'activité.
- Transactions confirmées.
- Qualité documentaire.
- Score indicatif de préparation du dossier.
- Formules et pondérations.
- Couverture des données.
- Informations manquantes.
- Hypothèses de remboursement.
- Éléments à vérifier par un conseiller.

Le score existant est un prototype explicable de préparation du dossier.

Ne pas le présenter comme un modèle validé de risque de crédit.

Ne pas prédire une probabilité de défaut sans données validées.

Ne pas décider automatiquement d'accorder ou refuser un financement.

Ne pas utiliser des caractéristiques personnelles non pertinentes.

Ne pas confondre bénéfice comptable et capacité réelle de remboursement.

Ne pas pénaliser automatiquement les données manquantes.

La séparation entre espace Baya et conseiller reste une démonstration tant que l'authentification et les contrôles d'accès ne sont pas implémentés.

## 14. Passeport financier

Conserver le dashboard et les indicateurs existants.

Vérifier leur cohérence avec les données financières.

Distinguer clairement :

- Ventes enregistrées.
- Dépenses enregistrées.
- Encaissements réellement connus.
- Paiements partiels.
- Créances non déterminables.
- Fiabilité documentaire.

Ne pas présenter des données fictives de démonstration comme un historique authentique destiné à une banque.

## 15. Ordre des priorités

P0 — Stabilisation :

- Vérifier les conflits Git.
- Vérifier les dépendances.
- Démarrer le backend.
- Compiler le frontend.
- Vérifier les routes.
- Vérifier Supabase en lecture.
- Diagnostiquer et réparer le module Voice.

P1 — Parcours métier :

- Vérifier l'enregistrement OCR.
- Vérifier la confirmation des opérations.
- Actualiser Mon argent et le dashboard.
- Implémenter la détection des doublons.

P2 — Fonctionnalités différenciantes :

- Finaliser le jumeau numérique guidé.
- Finaliser la simulation de microfinancement.
- Améliorer l'analyse explicable destinée au conseiller.

P3 — Finalisation :

- Harmoniser les interfaces.
- Vérifier les traductions.
- Tester les parcours de bout en bout.
- Préparer une démonstration reproductible.
- Documenter les limites.

P4 — Améliorations facultatives :

- OCR complexe.
- Optimisation de la latence.
- OCR bilingue automatique.
- Rapprochement des justificatifs.
- Archivage sécurisé des documents.

## 16. Tests

Utiliser l'environnement virtuel existant.

Commandes de référence depuis la racine :

    venv\Scripts\activate.bat
    python -m pip check
    python -m unittest discover -s tests -v
    python -m unittest discover -s backend/tests -v
    git diff --check

Adapter les commandes à l'organisation et au framework de tests réellement présents.

Frontend :

    cd frontend
    npm run build

Backend :

    python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Frontend en développement :

    cd frontend
    npm run dev

Vérifier les routes et les processus déjà lancés avant de démarrer un autre serveur.

Ne pas interrompre les processus de l'utilisateur sans autorisation.

Ne jamais considérer zéro test exécuté comme une validation réussie.

Signaler les tests ignorés, échoués ou impossibles à exécuter.

## 17. Méthode de travail

Pour chaque tâche :

1. Examiner les fichiers concernés.
2. Identifier la cause réelle du problème.
3. Choisir une correction minimale.
4. Modifier les fichiers nécessaires.
5. Exécuter les tests pertinents.
6. Vérifier les régressions.
7. Résumer les changements.
8. Donner les étapes exactes de validation manuelle.

Ne pas développer plusieurs fonctionnalités importantes dans la même intervention.

Passer à la priorité suivante uniquement lorsque la fonctionnalité précédente est suffisamment validée.

## 18. Suivi du projet

Maintenir un fichier docs/PROJECT_STATUS.md avec :

- Fonctionnalités opérationnelles.
- Fonctionnalités partiellement opérationnelles.
- Bugs identifiés.
- Corrections réalisées.
- Tests réellement exécutés.
- Limites techniques.
- Prochaine tâche prioritaire.

Ne jamais déclarer une fonctionnalité terminée uniquement parce que son code compile.

Communiquer avec l'utilisateur en français, simplement et sans jargon inutile.

## 19. Mise à jour du contexte de développement

Les branches des différents membres de l'équipe ont été fusionnées. L'utilisatrice assure désormais seule la finalisation du projet.

Les anciennes restrictions interdisant la modification des modules développés par les autres membres ne s'appliquent plus.

L'agent est autorisé à :

- Modifier tous les modules backend et frontend.
- Corriger et restructurer le module Voice.
- Mutualiser les services communs.
- Refactoriser les composants React.
- Améliorer les API existantes.
- Corriger les calculs du dashboard.
- Harmoniser les interfaces.
- Proposer et préparer des migrations SQL.
- Améliorer la structure du projet lorsque cela apporte une valeur réelle.

Privilégier cependant la réutilisation du code fonctionnel plutôt que les réécritures inutiles.

Pour toute évolution de la base Supabase :

- Inspecter le schéma réellement déployé.
- Préparer une migration SQL non destructive et versionnée.
- Prévoir une sauvegarde et une stratégie de retour arrière.
- Préserver toutes les données existantes.
- Identifier les impacts sur les API, vues SQL, tests et Power BI.
- Ne pas inventer les informations historiques manquantes.
- Demander une autorisation explicite avant d'exécuter la migration sur Supabase.

Les interdictions relatives aux secrets, aux suppressions destructives et aux commits ou push automatiques restent applicables.

Le rapport docs/PROJECT_STATUS.md constitue la référence pour connaître l'état actuel du projet.

L'objectif n'est plus uniquement de préserver les modules individuels, mais de construire une application cohérente, fiable et accessible à Baya.