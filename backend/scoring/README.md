# Prototype d'analyse de préparation au microfinancement

Ce module fournit un indicateur explicable pour préparer une conversation avec
Baya et un conseiller. Il ne recommande pas d'accorder ou de refuser un crédit,
ne calcule aucune probabilité de défaut et ne remplace pas une vérification
humaine.

## Paramètres et formules

Les paramètres sont centralisés dans `config.py`. Les cinq pondérations totalisent
100 points. Chaque composante est normalisée sur 100 avant pondération.

| Critère | Poids | Normalisation |
| --- | ---: | --- |
| Historique financier | 20 % | `100 × min(mois avec au moins une transaction confirmée sur les 12 derniers mois / 12, 1)` |
| Régularité des revenus | 20 % | `100 × mois avec revenus confirmés / mois calendaires entre le premier et le dernier mois de revenus confirmés`; non évaluable avant 3 mois avec revenus |
| Équilibre revenus/dépenses | 25 % | `clamp(0, 100, 50 + 50 × (revenus confirmés − dépenses confirmées) / revenus confirmés)`; non évaluable sans revenu confirmé |
| Transactions confirmées | 15 % | `100 × transactions confirmées / toutes les transactions enregistrées sur la période` |
| Justificatifs | 20 % | `100 × (50 % × transactions confirmées avec une ligne dans evidence / transactions confirmées + 50 % × transactions confirmées avec une méthode de vérification enregistrée / transactions confirmées)` |

`clamp` borne le résultat entre 0 et 100. Le score global est la moyenne des
composantes évaluables, pondérée par leurs poids. Une composante non évaluable
n'ajoute ni zéro ni son poids au dénominateur. La couverture est la somme des
poids évaluables, exprimée en pourcentage. Un score avec une faible couverture
ne doit pas être interprété sans les données manquantes.

Le seuil de 75/100 sert uniquement à signaler une composante comme point observé
dans la préparation du dossier. Il n'est jamais un seuil d'acceptation ou de
refus. Le minimum de 3 mois de revenus évite d'afficher une régularité artificielle
à partir d'un historique trop court.

## Simulation de financement

`POST /scoring/simulate-financing` est un calcul indépendant, sans lecture ni
écriture en base. Le motif, le montant, la durée (6, 12, 24 ou 36 mois), le taux
annuel hypothétique et les frais sont des paramètres explicites de la simulation.
Le taux et les frais saisis ne représentent pas une offre financière.

La simulation applique un intérêt simple calculé sur le montant de départ :

- intérêts = montant × taux annuel / 100 × durée en mois / 12 ;
- total estimé = montant + intérêts + frais ;
- mensualité estimée = total estimé / durée, arrondie au centime.

Les contrats réels peuvent utiliser un autre calcul et un échéancier différent.
Le montant mensuel est une moyenne indicative. Cette simulation ne crée ni prêt,
ni demande, ni transaction réelle.

Le calcul comparatif de remboursement est absent tant que les trois valeurs
suivantes ne sont pas explicitement fournies : trésorerie mensuelle disponible
après les dépenses de l'activité, dépenses personnelles mensuelles et total des
remboursements mensuels des autres dettes. Le résultat éventuel est une
comparaison d'hypothèses saisies, non vérifiées ; il n'est pas une décision ou
une preuve de capacité de remboursement. Le bénéfice comptable n'est jamais
utilisé comme trésorerie.

## Sources et limites des données

- En mode Supabase, les montants mensuels viennent de `v_kpi_mensuel` et les
  indicateurs de transaction de `v_transactions_detail`. Les justificatifs sont
  rapprochés via la table `evidence`.
- L'historique mensuel renvoie seulement les mois présents dans la vue ; aucun
  mois manquant n'est ajouté et aucun montant de paiement partiel n'est estimé.
- En mode CSV, les fichiers locaux sont des données de démonstration et l'API
  l'indique explicitement.
- `transactions.evidence_status = 'DocumentSupported'` est un indicateur déclaré.
  Il n'est pas assimilé à un enregistrement dans `evidence`. Les méthodes
  `OCRValidated` et `ManualReview` sont distinguées de `UserUploaded`.
- Le schéma `evidence` ne contient ni chemin, ni URL, ni identifiant de stockage
  du document. La présence physique et l'ouverture du fichier restent donc
  inconnues et doivent être vérifiées par une personne.
- Les soldes utilisent des montants de transactions confirmées et ne représentent
  pas la trésorerie réelle. Les montants reçus sur paiements partiels et
  l'historique de remboursement ne sont pas disponibles ; aucun n'est estimé.
- Le module n'utilise aucune caractéristique démographique ou sensible.

## Accès

Le sélecteur d'espace Baya/conseiller dans l'interface est uniquement une
présentation de prototype. L'application n'a pas d'authentification ni de contrôle
d'accès par rôle ou institution : l'API ne doit pas être exposée à une institution
financière ou à des données réelles avant mise en place d'identités authentifiées,
de droits serveur par rôle et par dossier, d'une isolation des institutions et
d'une journalisation des consultations.
