"""
Vision analysis routes for face detection and deepfake analysis
"""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse
from typing import Optional, Dict, Any
import logging
import tempfile
import os
from pathlib import Path
import cv2
import numpy as np

from app.services.vision_service import VisionService
from app.services.face_service import FaceDetector
from app.services.deepfake_service import DeepfakeDetector

vision_router = APIRouter()
vision_service = VisionService()
face_detector = FaceDetector()
deepfake_detector = DeepfakeDetector()

logger = logging.getLogger(__name__)


@vision_router.post("/analyze/video", summary="Analyze video for deepfake detection using MediaPipe face detection")
async def analyze_video(
    file: UploadFile = File(..., description="Video file to analyze"),
    max_frames: Optional[int] = Form(default=30, description="Maximum frames to analyze from video")
) -> Dict[str, Any]:
    """
    Analyze video for deepfake detection using MediaPipe face detection and EfficientNet model.
    
    - **file**: Video file to analyze
    - **max_frames**: Maximum number of frames to extract from video (default: 30)
    
    Returns:
    - frames_processed: Number of frames analyzed
    - faces_detected: Total number of faces detected across all frames
    - deepfake_score: Average deepfake probability (0.0 = real, 1.0 = fake)
    - is_fake: Boolean indicating if content is likely fake
    - confidence: Confidence in the prediction
    """
    
    try:
        # Validate file type
        allowed_video_types = ['video/mp4', 'video/avi', 'video/mov', 'video/wmv', 'video/flv']
        
        if file.content_type not in allowed_video_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid video type. Allowed types: {', '.join(allowed_video_types)}"
            )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Open video file
            cap = cv2.VideoCapture(temp_file_path)
            if not cap.isOpened():
                raise HTTPException(
                    status_code=400,
                    detail="Could not open video file"
                )
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Calculate frame interval
            if total_frames <= max_frames:
                frame_interval = 1
            else:
                frame_interval = total_frames // max_frames
            
            # Process video frames
            all_scores = []
            total_faces_detected = 0
            frames_processed = 0
            
            frame_count = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % frame_interval == 0:
                    # Detect faces using MediaPipe
                    face_crops = face_detector.detect_faces(frame)
                    
                    if face_crops:
                        total_faces_detected += len(face_crops)
                        
                        # Run deepfake detection on each face
                        for face_crop in face_crops:
                            try:
                                score = deepfake_detector.predict_face(face_crop)
                            except Exception as e:
                                logger.warning(f"Deepfake prediction failed for face: {e}")
                                score = 0.5  # Fallback score
                            
                            all_scores.append(score)
                    
                    frames_processed += 1
                    if frames_processed >= max_frames:
                        break
                
                frame_count += 1
            
            cap.release()
            
            # Aggregate scores
            if all_scores:
                deepfake_score = sum(all_scores) / len(all_scores)
                confidence = max(0.0, min(1.0, abs(deepfake_score - 0.5) * 2))  # Convert to confidence
                is_fake = deepfake_score > 0.5
            else:
                # No faces detected - return safe default
                deepfake_score = 0.0
                confidence = 0.0
                is_fake = False
            
            result = {
                "frames_processed": frames_processed,
                "faces_detected": total_faces_detected,
                "deepfake_score": float(deepfake_score),
                "is_fake": is_fake,
                "confidence": float(confidence),
                "file_info": {
                    "filename": file.filename,
                    "content_type": file.content_type,
                    "file_size": len(content),
                    "total_frames": total_frames,
                    "fps": fps
                }
            }
            
            logger.info(f"Successfully analyzed video: {file.filename}, frames: {frames_processed}, faces: {total_faces_detected}")
            return result
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except:
                pass
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Video analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Video analysis failed: {str(e)}"
        )


@vision_router.post("/analyze/vision", summary="Analyze image or video for faces and deepfake detection")
async def analyze_vision(
    file: UploadFile = File(..., description="Image or video file to analyze"),
    analysis_type: str = Form(default="image", description="Type of analysis: 'image' or 'video'"),
    max_frames: Optional[int] = Form(default=10, description="Maximum frames to analyze from video (for video analysis)")
) -> Dict[str, Any]:
    """
    Analyze uploaded image or video for face detection and deepfake detection.
    
    - **file**: Image or video file to analyze
    - **analysis_type**: "image" for single image analysis, "video" for video analysis
    - **max_frames**: Maximum number of frames to extract from video (default: 10)
    
    Returns:
    - face_detected: Boolean indicating if faces were found
    - num_faces: Number of faces detected
    - deepfake_score: Deepfake probability (0.0 = real, 1.0 = fake)
    - faces: Detailed face analysis results
    """
    
    try:
        # Validate file type
        allowed_image_types = ['image/jpeg', 'image/png', 'image/bmp', 'image/tiff']
        allowed_video_types = ['video/mp4', 'video/avi', 'video/mov', 'video/wmv', 'video/flv']
        
        if analysis_type == "image":
            if file.content_type not in allowed_image_types:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid image type. Allowed types: {', '.join(allowed_image_types)}"
                )
        elif analysis_type == "video":
            if file.content_type not in allowed_video_types:
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid video type. Allowed types: {', '.join(allowed_video_types)}"
                )
        else:
            raise HTTPException(
                status_code=400,
                detail="analysis_type must be 'image' or 'video'"
            )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name
        
        try:
            # Perform analysis
            if analysis_type == "image":
                result = vision_service.analyze_image(temp_file_path)
            else:  # video
                result = vision_service.analyze_video(temp_file_path, max_frames)
            
            # Add file information
            result["file_info"] = {
                "filename": file.filename,
                "content_type": file.content_type,
                "file_size": len(content),
                "analysis_type": analysis_type
            }
            
            logger.info(f"Successfully analyzed {analysis_type}: {file.filename}")
            return result
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
            except:
                pass
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Vision analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Vision analysis failed: {str(e)}"
        )


@vision_router.get("/analyze/vision/info", summary="Get vision service information")
async def get_vision_info() -> Dict[str, Any]:
    """
    Get information about the vision service and loaded models.
    
    Returns:
    - Model loading status
    - Available detection methods
    - Configuration parameters
    """
    try:
        return vision_service.get_model_info()
    except Exception as e:
        logger.error(f"Failed to get vision info: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get vision service info: {str(e)}"
        )


@vision_router.post("/analyze/vision/base64", summary="Analyze base64 encoded image")
async def analyze_vision_base64(
    image_data: Dict[str, str],
    analysis_type: str = "image"
) -> Dict[str, Any]:
    """
    Analyze base64 encoded image for face detection and deepfake detection.
    
    - **image_data**: Dictionary containing 'base64' key with base64 encoded image
    - **analysis_type**: Currently only supports "image"
    
    Returns:
    - face_detected: Boolean indicating if faces were found
    - num_faces: Number of faces detected
    - deepfake_score: Deepfake probability (0.0 = real, 1.0 = fake)
    - faces: Detailed face analysis results
    """
    
    try:
        import base64
        
        if 'base64' not in image_data:
            raise HTTPException(
                status_code=400,
                detail="Missing 'base64' field in image_data"
            )
        
        # Decode base64
        base64_data = image_data['base64']
        
        # Remove data URL prefix if present
        if 'base64,' in base64_data:
            base64_data = base64_data.split('base64,')[1]
        
        # Decode to bytes
        image_bytes = base64.b64decode(base64_data)
        
        # Analyze image
        result = vision_service.analyze_image(image_bytes)
        
        # Add metadata
        result["file_info"] = {
            "input_format": "base64",
            "analysis_type": analysis_type,
            "data_size": len(image_bytes)
        }
        
        logger.info("Successfully analyzed base64 encoded image")
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Base64 vision analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Base64 vision analysis failed: {str(e)}"
        )
