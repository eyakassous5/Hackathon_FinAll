import re
import unicodedata
from decimal import Decimal, InvalidOperation
from datetime import date
from difflib import SequenceMatcher

DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹', '01234567890123456789')
NUMBER = r'(?:\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+)(?:[.,]\d{1,3})?'
CURRENCY = r'(?:TND|D\.?\s*T\.?|د\.?\s*ت\.?|دينار\s+تونسي)'
LABELS = {
    'total': ['TOTAL TTC', 'MONTANT TOTAL TTC', 'TOTAL A PAYER', 'MONTANT TOTAL', 'TOTAL', 'MONTANT', 'المبلغ الجملي', 'المجموع'],
    'paid': ['ACOMPTE VERSE', 'ACOMPTE RECU', 'MONTANT PAYE', 'MONTANT RECU', 'RECU', 'ACOMPTE', 'تسبقة', 'المبلغ المدفوع'],
    'remaining': ['RESTE A PAYER', 'RESTE A RECEVOIR', 'SOLDE RESTANT', 'RESTE SOLDE', 'SOLDE', 'RESTE', 'الباقي للخلاص', 'المبلغ المتبقي'],
}


def normalize_digits(text):
    return text.translate(DIGITS).replace('٫', '.').replace('٬', ' ')


def normalize_amount(value):
    return Decimal(re.sub(r'\s+', '', normalize_digits(value)).replace(',', '.'))


def fold(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.upper()) if not unicodedata.combining(c))


def label_key(text):
    text = fold(text).replace('0', 'O')
    return ' '.join(re.sub(r'[^\w ]', ' ', text).split())


def classify_label(text):
    key = label_key(text)
    for kind, labels in LABELS.items():
        if key in labels:
            return kind
    if len(key) >= 6 and ' ' not in key:
        scores = sorted(((SequenceMatcher(None, key, x).ratio(), k) for k, ls in LABELS.items() for x in ls if ' ' not in x and len(x) >= 6), reverse=True)
        if scores and scores[0][0] >= .85 and (len(scores) == 1 or scores[0][0] > scores[1][0]):
            return scores[0][1]
    return None


def parse_tnd_amount(text):
    if not text:
        return None
    matches = list(re.finditer(r'(?<![\d.,])(' + NUMBER + r')\s*' + CURRENCY + r'(?!\w)', normalize_digits(text), re.I))
    return normalize_amount(matches[0].group(1)) if len(matches) == 1 else None


DATE_PATTERN = re.compile(r'(?<!\d)(\d{2})[-/](\d{2})[-/](\d{4}|\d{2})(?!\d)')
DUE = re.compile(r'ECHEANCE|A PAYER AVANT|DATE LIMITE|DUE DATE|تاريخ الاستحقاق')
DELIVERY = re.compile(r'LIVRAISON|DELIVERY|تاريخ التسليم')
INVOICE_DATE = re.compile(r'^(?:DATE(?: DE FACTURATION| DE FACTURE)?|تاريخ الفاتورة)\s*[:=]?\s*$')


def extract_dates(lines):
    invoice_dates, other_dates, due_dates = set(), set(), set()
    for i, line in enumerate(lines):
        current = fold(line)
        previous = fold(lines[i-1]) if i else ''
        following = fold(lines[i+1]) if i+1 < len(lines) else ''
        for m in DATE_PATTERN.finditer(line):
            d, mo, y = map(int, m.groups())
            try:
                value = date(y+2000 if y < 100 else y, mo, d).isoformat()
            except ValueError:
                continue
            # A date on its own line may have a label before or after it.
            standalone = DATE_PATTERN.fullmatch(line.strip()) is not None
            if DUE.search(current) or (standalone and (DUE.search(previous) or DUE.search(following))):
                due_dates.add(value)
            elif DELIVERY.search(current) or (standalone and (DELIVERY.search(previous) or DELIVERY.search(following))):
                continue
            elif re.match(r'^DATE\b', current) or (standalone and INVOICE_DATE.fullmatch(previous)):
                invoice_dates.add(value)
            else:
                other_dates.add(value)
    candidates = invoice_dates or other_dates
    return (next(iter(candidates)) if len(candidates)==1 else None, next(iter(due_dates)) if len(due_dates)==1 else None)


def extract_financial_fields(raw_text):
    text = normalize_digits(raw_text)
    lines = [x.strip() for x in text.splitlines() if x.strip()]
    groups = {k: [] for k in LABELS}
    warnings = []
    mixed = bool(re.search(r'(?im)^\s*FACTURE\b', text) and re.search(r'(?im)^\s*TICKET\b', text))
    if mixed:
        warnings.append('Plusieurs documents possibles : analyser separement.')
    tail = r'(' + NUMBER + r')\s*(' + CURRENCY + r')?\s*[.;]?\s*'
    for i, line in enumerate(lines):
        m = re.fullmatch(r'(.+?)(?:\s*[:=]\s*|\s+)' + tail, line, re.I)
        if m:
            label, number, currency = m.groups()
        elif i+1 < len(lines) and classify_label(line):
            m = re.fullmatch(tail, lines[i+1], re.I)
            if not m:
                continue
            label = line
            number, currency = m.groups()
        else:
            continue
        kind = classify_label(label)
        if not kind:
            continue
        try:
            value = normalize_amount(number)
        except InvalidOperation:
            continue
        if value < 0:
            continue
        # Keep the OCR source as it appeared, including punctuation.
        source = m.group(0) if label == line else line
        groups[kind].append((value, source, bool(currency)))
    foreign = bool(re.search(r'(?i)\b(?:EUR|USD|GBP|CAD|MAD|DZD|SAR|AED|CHF)\b|[€$£]', text))
    totals = groups['total']
    total = source = None
    if totals and len({v for v, _, _ in totals}) == 1 and any(c for _, _, c in totals) and not mixed and not foreign:
        total, source, _ = next(t for t in totals if t[2])
        if total <= 0:
            total = source = None
    elif totals:
        warnings.append('Total ou devise ambigu : verification necessaire.')
    def unique(kind):
        vals = {v for v, _, _ in groups[kind]}
        if len(vals)>1:
            warnings.append('Plusieurs montants pour '+kind+' : a verifier.')
        return next(iter(vals)) if len(vals)==1 else None
    paid = unique('paid') if total is not None else None
    remaining = unique('remaining') if total is not None else None
    status = None
    if paid is not None and remaining is not None and total is not None:
        if paid + remaining == total:
            status = 'Paid' if remaining == 0 else 'Pending' if paid == 0 else 'Partial'
        else:
            warnings.append('Total, paiement et reste contradictoires.')
    if status is None:
        paid = None
    transaction_date, due_date = extract_dates(lines)
    if mixed:
        transaction_date = due_date = None
    if due_date and not transaction_date:
        warnings.append('Date de facturation non identifiable : a confirmer.')
    return dict(total_tnd=total, amount_source=source, paid_amount_tnd=paid,
                remaining_amount_tnd=remaining, payment_status=status,
                transaction_date=transaction_date, due_date=due_date,
                multiple_documents=mixed, warnings=warnings)


def extract_total_tnd(raw_text):
    return extract_financial_fields(raw_text)['total_tnd']


if __name__ == '__main__':
    from pathlib import Path
    import json
    p = Path(__file__).resolve().parents[2] / 'data/ocr/results/facture_001_ocr.json'
    print('Montant detecte :', extract_total_tnd(json.loads(p.read_text(encoding='utf-8'))['raw_text']), 'TND')
