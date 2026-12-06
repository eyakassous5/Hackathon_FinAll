import time
from backend.ocr.adaptive_ocr import adaptive_extract_document
from backend.ocr.extractor import extract_financial_data


def analyze_document(image_path, lang='fr'):
    start = time.perf_counter()
    ocr_result = adaptive_extract_document(image_path, lang=lang)
    llm_result = extract_financial_data(ocr_result['raw_text'])
    financial_data = llm_result['financial_data']
    warnings = list(financial_data.get('warnings') or [])
    warnings.extend(ocr_result['ocr_warnings'])
    if ocr_result['average_confidence'] < .85:
        warnings.append('Confiance OCR faible : verifier le document.')
    financial_data['warnings'] = list(dict.fromkeys(warnings))
    return {
        'ocr': ocr_result,
        'financial_data': financial_data,
        'original_llm_data': llm_result['original_llm_data'],
        'llm_time_seconds': llm_result['llm_time_seconds'],
        'total_time_seconds': round(time.perf_counter()-start,3),
        'requires_user_confirmation': True
    }
