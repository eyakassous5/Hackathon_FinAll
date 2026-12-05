from fastapi import APIRouter

router = APIRouter(
    prefix="/ocr",
    tags=["OCR"]
)


@router.get("/test")
def test_ocr():
    return {
        "module": "OCR",
        "status": "success",
        "message": "Scan des factures fonctionne"
    }