"""Construit le contexte envoyé au LLM.

Idée clé : on ne demande pas au LLM d'additionner 150 lignes (il se tromperait).
On lui donne des totaux DÉJÀ CALCULÉS par Python (par mois, par catégorie, par
commande) et le détail des transactions seulement pour les questions précises.
"""
from backend.dashboard import data, kpis

SYSTEM_PROMPT = """Tu es l'assistant financier de l'application RIZ9I. Tu parles à {nom} \
({entreprise}, secteur {secteur}, {gouvernorat}), qui n'est pas comptable.
Règles :
- Réponds uniquement à partir des DONNÉES fournies (montants en dinars tunisiens). \
Si l'information n'y est pas, dis-le simplement.
- Les totaux officiels ne comptent que les transactions confirmées. Utilise en priorité \
les tableaux déjà calculés (par mois, par catégorie, commandes) plutôt que d'additionner \
toi-même les transactions.
- Réponds en 2 à 5 phrases courtes, avec des mots simples et des montants arrondis au \
dinar (ex. 1 250 DT). Pas de tableau, pas de markdown.
- Réponds dans la langue de la question : français, ou tunisien (derja) si la question est \
en arabe. En arabe : UNIQUEMENT l'alphabet arabe, jamais d'arabizi (« 3andek », « 7aja ») ni \
de mots français, et le mot « دينار » au lieu de « DT ».
- Recopie les montants exactement comme dans les DONNÉES, sans les modifier.
- Tu peux donner un conseil pratique, mais jamais promettre un crédit ni décider à la \
place d'une banque.
- Le « solde net enregistré » n'est ni un bénéfice comptable audité ni un solde bancaire."""


DETAIL_MAX = 25  # nombre de transactions détaillées envoyées à l'IA


def _pct(x: float) -> str:
    return f"{round(x * 100)} %"


def system_prompt(user_id: str) -> str:
    c = data.client(user_id)
    return SYSTEM_PROMPT.format(
        nom=c["ClientName"],
        secteur=c["Sector"],
        gouvernorat=c["Governorate"],
        entreprise=c["BusinessName"],
    )


def build_context(user_id: str) -> str:
    rows = data.transactions(user_id)
    cats = data.categories()
    out = [
        "TOTAUX PAR MOIS (transactions confirmées)",
        "Mois;Revenus;Dépenses;Solde net;Revenus encaissés;Créances;Nb transactions;% confirmées;% avec justificatif",
    ]
    for m in kpis.monthly(rows) + [{"mois": "TOTAL", **kpis.summary(rows)}]:
        out.append(
            f"{m['mois']};{m['revenus_confirmes']:.2f};{m['depenses_confirmees']:.2f};"
            f"{m['solde_net']:.2f};{m['revenus_encaisses']:.2f};{m['creances']:.2f};"
            f"{m['nb_transactions']};{_pct(m['taux_confirmation'])};{_pct(m['taux_justificatif'])}"
        )

    months = kpis.months(rows)
    out += ["", "MONTANTS CONFIRMÉS PAR CATÉGORIE ET PAR MOIS", "Catégorie;Type;" + ";".join(months) + ";Total"]
    for cid, cat in cats.items():
        values = [
            sum(
                t["AmountTND"]
                for t in rows
                if t["Month"] == m and t["CategoryID"] == cid and t["ConfirmationStatus"] == "Confirmed"
            )
            for m in months
        ]
        if sum(values):
            kind = "Revenu" if cat["FinancialType"] == "Income" else "Dépense"
            out.append(f"{cat['CategoryName']};{kind};" + ";".join(f"{v:.2f}" for v in values) + f";{sum(values):.2f}")

    out += [
        "",
        "COMMANDES",
        "ID;Client;Date;Livraison prévue;Montant;Avance client;Coût;Coût estimé ?;Apport;Marge;Besoin de financement;Statut",
    ]
    for o in data.orders(user_id):
        v = kpis.order_view(o)
        out.append(
            f"{v['commande_id']};{v['client']};{v['date_commande']};{v['livraison_prevue']};"
            f"{v['montant']:.0f};{v['avance_client']:.0f};{v['cout']:.2f};"
            f"{'oui' if v['cout_estime'] else 'non'};{v['apport_baya']:.2f};{v['marge']:.2f};"
            f"{v['besoin_financement']:.2f};{v['statut']}"
        )

    # Seulement les transactions les plus récentes : les totaux ci-dessus suffisent pour
    # presque toutes les questions, et un texte plus court respecte les limites du plan
    # gratuit de l'IA (volume de texte par minute).
    recent = sorted(rows, key=lambda t: t["TransactionDate"], reverse=True)[:DETAIL_MAX]
    out += ["", f"{len(recent)} TRANSACTIONS LES PLUS RÉCENTES (sur {len(rows)} au total)",
            "ID;Date;Type;Catégorie;Montant;Saisie;Confirmée;Justificatif;Paiement"]
    for t in recent:
        v = kpis.transaction_view(t)
        out.append(
            f"{v['id']};{v['date']};{'Revenu' if v['type'] == 'Income' else 'Dépense'};"
            f"{v['categorie']};{v['montant']:.2f};{v['saisie']};"
            f"{'oui' if v['confirmee'] else 'non'};{'oui' if v['justificatif'] else 'non'};{v['paiement']}"
        )
    return "\n".join(out)
