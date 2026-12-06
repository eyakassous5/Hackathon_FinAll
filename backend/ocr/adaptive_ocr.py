import time
from pathlib import Path
from tempfile import TemporaryDirectory
import cv2
from backend.ocr.ocr_engine import extract_document
from backend.ocr.preprocessing import preprocess_image
from backend.ocr.financial_parser import extract_financial_fields
from backend.ocr.layout_parser import reconstruct_rows

FIELDS = ('total_tnd', 'paid_amount_tnd', 'remaining_amount_tnd', 'payment_status', 'transaction_date', 'due_date')


def checks(text):
    return extract_financial_fields(text)


def strength(c):
    return sum(c.get(k) is not None for k in FIELDS)


def conflict(a, b):
    return any(a.get(k) is not None and b.get(k) is not None and a[k] != b[k] for k in FIELDS)


def preserves(a, b):
    return all(a.get(k) is None or b.get(k) == a[k] for k in FIELDS)


def prepare(result, method):
    result = dict(result)
    raw = result['raw_text']
    layout = reconstruct_rows(result['lines'], result['language'])
    a, b = checks(raw), checks(layout)
    # Never use spatial grouping to erase a multiple-document warning.
    use_layout = (not a['multiple_documents'] and not b['multiple_documents']
                  and not conflict(a,b) and preserves(a,b)
                  and strength(b)>strength(a))
    result['original_raw_text'] = raw
    result['layout_text'] = layout
    result['raw_text'] = layout if use_layout else raw
    result['text_order'] = 'layout' if use_layout else 'original'
    result['preprocessing_method'] = method
    return result


def adaptive_extract_document(image_path, lang='fr'):
    start = time.perf_counter()
    original = prepare(extract_document(image_path, lang=lang), 'original')
    selected = original
    a = checks(original['raw_text'])
    warnings = []
    attempts = [{'method':'original','confidence':original['average_confidence']}]
    retry = (not a['multiple_documents'] and
             (original['average_confidence'] < .85 or a['total_tnd'] is None))
    if retry:
        try:
            with TemporaryDirectory() as folder:
                path = Path(folder)/'contrast.png'
                if not cv2.imwrite(str(path), preprocess_image(image_path, 'contrast')):
                    raise IOError('Impossible de sauvegarder le pretraitement')
                candidate = prepare(extract_document(path, lang=lang), 'contrast')
            b = checks(candidate['raw_text'])
            attempts.append({'method':'contrast','confidence':candidate['average_confidence']})
            if conflict(a,b) or b['multiple_documents']:
                warnings.append('Resultats OCR divergents : verifier le document.')
            elif preserves(a,b) and (strength(b)>strength(a) or
                  (strength(b)==strength(a) and candidate['average_confidence'] > original['average_confidence']+.02)):
                selected = candidate
        except Exception:
            warnings.append('Pretraitement indisponible : image originale utilisee.')
    selected['filename'] = Path(image_path).name
    selected['ocr_attempts'] = attempts
    selected['ocr_warnings'] = warnings
    selected['adaptive_time_seconds'] = round(time.perf_counter()-start,3)
    return selected
