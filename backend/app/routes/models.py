"""
Model management routes
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from typing import Dict, Any, List
from pathlib import Path

models_router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_ROOT = PROJECT_ROOT / "models"
SUPPORTED_FORMATS = {
    "vision": ["onnx", "tflite", "pt", "pth"],
    "audio": ["onnx", "tflite", "pt", "pth"],
    "vlm": ["onnx", "tflite", "pt", "pth"],
    "llm": ["gguf", "onnx", "pt", "pth"],
}


def _scan_model_directory(model_type: str) -> List[Dict[str, Any]]:
    model_dir = MODELS_ROOT / model_type
    if not model_dir.exists():
        return []

    models: List[Dict[str, Any]] = []
    for file_path in sorted(model_dir.rglob("*")):
        if not file_path.is_file():
            continue

        suffix = file_path.suffix.lstrip(".").lower()
        if suffix not in SUPPORTED_FORMATS.get(model_type, []):
            continue

        models.append(
            {
                "name": file_path.stem,
                "path": str(file_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
                "format": suffix,
                "size": file_path.stat().st_size,
            }
        )

    return models


@models_router.get("/models")
async def list_models() -> Dict[str, Any]:
    """List available AI models"""
    return {
        "models": {
            "vision": _scan_model_directory("vision"),
            "audio": _scan_model_directory("audio"),
            "vlm": _scan_model_directory("vlm"),
            "llm": _scan_model_directory("llm"),
        }
    }


@models_router.post("/models/upload")
async def upload_model(
    model_type: str,
    file: UploadFile = File(...),
    metadata: Dict[str, Any] = None
) -> Dict[str, Any]:
    """Upload a new AI model"""
    # TODO: Implement model upload logic
    return {
        "message": f"Model upload endpoint for {model_type}",
        "filename": file.filename,
        "status": "pending"
    }


@models_router.get("/models/{model_type}/{model_name}")
async def get_model_info(model_type: str, model_name: str) -> Dict[str, Any]:
    """Get information about a specific model"""
    # TODO: Implement model info retrieval
    return {
        "model_type": model_type,
        "model_name": model_name,
        "status": "not_found"
    }


@models_router.delete("/models/{model_type}/{model_name}")
async def delete_model(model_type: str, model_name: str) -> Dict[str, Any]:
    """Delete a specific model"""
    # TODO: Implement model deletion
    return {
        "message": f"Model {model_name} of type {model_type} deleted",
        "status": "success"
    }
