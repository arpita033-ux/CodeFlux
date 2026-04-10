"""
Sentinel X Omega - Offline AI Platform
Main FastAPI Application
"""

from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
from typing import Dict, Any
from datetime import datetime
from pathlib import Path
import time

import numpy as np
import cv2
import psutil

from app.services.database_service import DatabaseService
from app.services.auth_service import AuthService
from app.services.admin_service import AdminService
from app.services.profile_service import ProfileService
from app.services.deepfake_service import DeepfakeService
from app.services.vlm_service import VLMService
from app.services.audio_service import AudioService
from app.services.optimized_deepfake_service import OptimizedDeepfakeDetector
from app.routes.auth import auth_router
from app.routes.admin import admin_router
from app.routes.profile import profile_router
from app.routes.reasoning import reasoning_router
from app.routes.agents import agents_router
from app.routes.models import models_router
from app.services.face_service import FaceDetector
from app.config import Config
from app.utils.network_blocker import enforce_offline_mode

# Enforce offline mode at startup
enforce_offline_mode()

# Initialize services
deepfake_service = DeepfakeService()
vlm_service = VLMService()
audio_service = AudioService()
face_detector = FaceDetector()
optimized_detector = OptimizedDeepfakeDetector()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logging.info("Starting Sentinel X Omega...")
    db_service = DatabaseService()
    await db_service.initialize()
    app.state.db = db_service
    
    # Initialize auth service
    auth_service = AuthService(db_service)
    app.state.auth_service = auth_service
    
    # Initialize admin service
    admin_service = AdminService(db_service)
    await admin_service.initialize_admin()
    app.state.admin_service = admin_service
    
    # Initialize profile service
    profile_service = ProfileService(db_service)
    app.state.profile_service = profile_service
    
    logging.info("Database, auth, admin, and profile services initialized successfully")
    
    yield
    
    # Shutdown
    logging.info("Shutting down Sentinel X Omega...")
    if hasattr(app.state, 'db'):
        await app.state.db.close()
    logging.info("Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Sentinel X Omega",
    description="Production-grade offline AI platform with authentication",
    version="1.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Include auth router
app.include_router(auth_router, tags=["authentication"])

# Include admin router
app.include_router(admin_router, tags=["admin"])

# Include profile router
app.include_router(profile_router, tags=["profile"])

# Include reasoning router
app.include_router(reasoning_router, tags=["reasoning"])
# Include agents router
app.include_router(agents_router, tags=["agents"])
# Include models router
app.include_router(models_router, tags=["models"])



@app.get("/favicon.ico")
async def favicon():
    """Return empty response for favicon to avoid 404 errors"""
    from fastapi.responses import Response
    return Response(content=b"", media_type="image/x-icon")


@app.get("/")
async def root() -> Dict[str, Any]:
    """Root endpoint"""
    return {
        "message": "Sentinel X Omega - Offline AI Platform",
        "version": "2.0.0",
        "status": "operational",
        "features": [
            "deepfake_detection",
            "video_analysis",
            "audio_analysis",
            "image_analysis",
            "vlm_explanation",
            "authentication",
            "admin_dashboard",
            "user_profiles",
            "edge_optimization"
        ],
        "endpoints": {
            "analysis": [
                "POST /analyze/image - Image deepfake detection",
                "POST /analyze/video - Video deepfake detection",
                "POST /analyze/audio - Audio deepfake detection",
                "POST /analyze/vlm - VLM-based explanation",
                "POST /analyze/vision - Legacy vision endpoint",
                "POST /analyze/reason - Combined reasoning",
                "POST /analyze/full - Full agent pipeline",
                "POST /analyze/optimized - Edge-optimized analysis (NEW)"
            ],
            "optimization": [
                "GET /optimize/info - Optimization configuration",
                "GET /optimize/benchmark - Performance benchmark"
            ],
            "auth": [
                "POST /auth/signup - User registration",
                "POST /auth/login - User login with OTP",
                "POST /auth/verify-otp - OTP verification"
            ],
            "profile": [
                "GET /profile - Get user profile",
                "PUT /profile/update - Update profile",
                "PUT /profile/change-password - Change password"
            ],
            "admin": [
                "GET /admin/dashboard - Admin dashboard",
                "GET /admin/users - List all users",
                "GET /admin/detections - Detection history"
            ]
        }
    }


@app.get("/health")
async def health() -> Dict[str, Any]:
    """Simple health check endpoint"""
    return {"status": "ok", "service": "sentinel-x-omega"}


@app.get("/health/detailed")
async def detailed_health() -> Dict[str, Any]:
    """Detailed health check endpoint for the frontend dashboard."""
    disk_root = Path.cwd().anchor or str(Path.cwd())
    db_status = {"status": "disconnected", "error": "Database not initialized"}
    if hasattr(app.state, "db"):
        db_status = await app.state.db.health_check()

    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(disk_root)

    return {
        "status": "healthy",
        "timestamp": time.time(),
        "service": "sentinel_x_omega",
        "version": "2.0.0",
        "system": {
            "cpu_percent": psutil.cpu_percent(interval=0.1),
            "memory_percent": memory.percent,
            "memory_available_gb": memory.available / (1024 ** 3),
            "disk_percent": disk.percent,
            "disk_free_gb": disk.free / (1024 ** 3),
        },
        "database": db_status,
    }


@app.post("/analyze/vision")
async def analyze_vision(file: UploadFile = File(...)):
    """
    Vision analysis endpoint with YOLOv8 face detection and deepfake analysis.
    
    - Detects faces using YOLOv8
    - Runs deepfake detection on detected faces
    - Returns bounding boxes and deepfake scores
    """
    contents = await file.read()

    # Convert bytes → numpy image
    np_arr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if img is None:
        return {"error": "Could not decode image", "face_detected": False}

    # Step 1: Detect faces using MediaPipe
    face_crops = face_detector.detect_faces(img)

    faces = []
    face_regions = []
    
    for i, face_crop in enumerate(face_crops):
        faces.append({
            "face_id": i,
            "confidence": 1.0  # MediaPipe doesn't provide confidence
        })
        face_regions.append(face_crop)

    # Step 2: Run deepfake detection if faces found
    deepfake_score = 0.0
    is_fake = False
    
    if face_regions:
        # Analyze the largest face
        largest_face = max(face_regions, key=lambda f: f.shape[0] * f.shape[1])
        _, img_encoded = cv2.imencode('.jpg', largest_face)
        face_bytes = img_encoded.tobytes()
        
        detection_result = await deepfake_service.analyze_image(face_bytes)
        deepfake_score = detection_result.get("deepfake_score", 0.0)
        is_fake = detection_result.get("is_fake", False)

    return {
        "face_detected": len(faces) > 0,
        "num_faces": len(faces),
        "faces": faces,
        "deepfake_score": round(float(deepfake_score), 4),
        "is_fake": bool(is_fake),
        "filename": file.filename
    }


import tempfile
import os

@app.post("/analyze/video")
async def analyze_video(file: UploadFile = File(...)):
    """
    Upload and analyze video file for deepfake detection.
    Shows "Choose File" button in Swagger UI.
    Uses EfficientNet model for face-based deepfake detection.
    """
    # Save temp file
    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
    temp.write(await file.read())
    temp.close()

    try:
        # Use deepfake service for analysis
        result = await deepfake_service.analyze_video(temp.name)
        result["filename"] = file.filename
        
        return result
        
    finally:
        # Clean up temp file
        try:
            os.unlink(temp.name)
        except:
            pass


@app.post("/analyze/audio")
async def analyze_audio(file: UploadFile = File(...)):
    """
    Upload and analyze audio file for deepfake detection.
    
    **Features:**
    - MFCC feature extraction
    - Spectrogram analysis
    - Spectral features
    - Wav2Vec2 or fallback model
    
    **Supported formats:** WAV, MP3, FLAC, M4A, AAC
    
    **Output:**
    ```json
    {
      "audio_fake_score": 0.75,
      "is_fake": true,
      "model_used": "wav2vec2|fallback",
      "features": {...}
    }
    ```
    """
    # Determine file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ['.wav', '.mp3', '.flac', '.m4a', '.aac']:
        return {"error": "Unsupported audio format. Use WAV, MP3, FLAC, M4A, or AAC."}
    
    # Read audio bytes
    audio_bytes = await file.read()
    
    # Analyze using dedicated audio service
    result = await audio_service.analyze_audio_from_bytes(audio_bytes, ext)
    result["filename"] = file.filename
    
    return result


@app.get("/audio/info")
async def audio_info():
    """
    Get information about the audio service status and capabilities
    """
    return audio_service.get_model_info()


@app.post("/analyze/image")
async def analyze_image(file: UploadFile = File(...)):
    """
    Upload and analyze image file for deepfake detection.
    Shows "Choose File" button in Swagger UI.
    Supports JPEG, PNG, BMP formats.
    """
    # Read image bytes
    contents = await file.read()
    
    # Use deepfake service for analysis
    result = await deepfake_service.analyze_image(contents)
    result["filename"] = file.filename
    
    return result


@app.post("/analyze/vlm")
async def analyze_vlm(
    file: UploadFile = File(..., description="Image file to analyze and explain"),
    include_explanation: bool = True
):
    """
    Upload image and get VLM-based explanation of deepfake detection.
    
    This endpoint:
    1. Detects deepfakes using artifact analysis
    2. Generates natural language explanation using VLM or rule-based engine
    3. Provides scene reasoning and anomaly descriptions
    
    **Features:**
    - Offline inference (no cloud required)
    - Lightweight fallback when VLM unavailable
    - Detailed anomaly explanations
    - Scene context reasoning
    
    **Example Response:**
    ```json
    {
      "detection": {...},
      "explanation": {
        "summary": "Face shows unnatural blending near jawline...",
        "scene_reasoning": "Single subject portrait with suspicious artifacts",
        "anomaly_details": [...],
        "is_fake": true,
        "confidence": 0.85
      }
    }
    ```
    """
    # Read image bytes
    contents = await file.read()
    
    # Step 1: Run deepfake detection
    detection_result = await deepfake_service.analyze_image(contents)
    
    # Step 2: Generate VLM explanation
    explanation_result = None
    if include_explanation:
        explanation_result = await vlm_service.explain_detection(
            contents, 
            detection_result
        )
    
    return {
        "filename": file.filename,
        "detection": detection_result,
        "explanation": explanation_result.get("explanation") if explanation_result else None,
        "model_info": vlm_service.get_model_info(),
        "timestamp": datetime.now().isoformat()
    }


@app.get("/vlm/info")
async def vlm_info():
    """
    Get information about the VLM service status and capabilities
    """
    return vlm_service.get_model_info()
@app.get("/optimize/info")
async def optimize_info():
    """
    Get optimization configuration and status
    """
    return optimized_detector.get_optimization_info()


@app.post("/analyze/optimized")
async def analyze_optimized(file: UploadFile = File(...)):
    """
    Edge-optimized analysis with ONNX/TFLite models
    Uses frame skipping and batch processing for < 2s inference
    
    **Features:**
    - INT8 quantized models (4x smaller)
    - Frame skipping for video
    - Batch processing
    - < 2 second target inference
    - Works offline
    """
    contents = await file.read()
    
    result = await optimized_detector.analyze_image_optimized(contents)
    result["filename"] = file.filename
    
    return result




if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
