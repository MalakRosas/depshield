from fastapi import APIRouter, UploadFile, File
import json
from pipeline.analyze_pipeline import analyze_package_json

router = APIRouter()

@router.post("/analyze")
async def analyze(file: UploadFile = File(...)):

    content = await file.read()
    package_json = json.loads(content)

    result = analyze_package_json(package_json)

    return {"results": result}
