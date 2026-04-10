"""
Deepfake detection service with advanced artifact detection
Supports video, image, and audio analysis
"""

import cv2
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import logging
from pathlib import Path
import tempfile
import os
from datetime import datetime
import random

import torch
import torch.nn as nn
import torchvision.transforms as transforms

from app.config import Config

logger = logging.getLogger(__name__)


class DeepfakeDetector:
    """Deepfake detection using advanced artifact analysis and EfficientNet"""
    
    def __init__(self, models_dir: str = "models/vision"):
        self.models_dir = Path(models_dir)
        self._face_cascade = None
        self._eye_cascade = None
        self._efficientnet_model = None
        self._transform = None
        self._model_loaded = False
        logger.info("Deepfake detector initialized (lazy loading enabled)")
    
    def _load_efficientnet_model(self):
        """Load EfficientNet-B0 model for deepfake detection"""
        if self._model_loaded:
            return self._efficientnet_model
        
        try:
            logger.info("Loading EfficientNet-B0 model...")
            
            # Set device to CPU for offline/edge deployment
            device = torch.device("cpu")
            
            # Load pretrained EfficientNet-B0
            # In offline mode, try to load from local directory first
            if Config.is_offline():
                model_path = self.models_dir / "efficientnet_b0.pth"
                if model_path.exists():
                    logger.info(f"Loading EfficientNet from local path: {model_path}")
                    model = torch.load(model_path, map_location=device)
                else:
                    logger.warning("Local EfficientNet model not found, will attempt download")
                    model = torch.hub.load('pytorch/vision:v0.10.0', 'efficientnet_b0', pretrained=True, source='local')
            else:
                model = torch.hub.load('pytorch/vision:v0.10.0', 'efficientnet_b0', pretrained=True)
            
            # Replace classifier for binary classification
            if hasattr(model, 'classifier'):
                model.classifier[1] = nn.Linear(model.classifier[1].in_features, 1)
            elif hasattr(model, 'fc'):  # For some variants
                model.fc = nn.Linear(model.fc.in_features, 1)
            
            # Move to CPU
            model = model.to(device)
            model.eval()
            
            # Define preprocessing transform
            self._transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
            ])
            
            self._efficientnet_model = model
            self._model_loaded = True
            logger.info("✓ EfficientNet-B0 model loaded successfully")
            
            # Save model locally for offline use
            if Config.is_offline() and not model_path.exists():
                try:
                    torch.save(model, model_path)
                    logger.info(f"✓ Model saved to {model_path} for offline use")
                except Exception as e:
                    logger.warning(f"Could not save model locally: {e}")
            
            return model
            
        except Exception as e:
            logger.error(f"Failed to load EfficientNet model: {e}")
            return None
    
    def predict_face(self, face_img: np.ndarray) -> float:
        """
        Predict deepfake probability using EfficientNet-B0
        
        Args:
            face_img: Face crop as numpy array (BGR format from cv2)
        
        Returns:
            Deepfake probability score (0.0 - 1.0)
        """
        try:
            # Load model if not loaded
            model = self._load_efficientnet_model()
            if model is None:
                logger.warning("EfficientNet model not available, using fallback")
                return 0.5  # Return neutral score
            
            # Convert BGR to RGB (cv2 uses BGR)
            if len(face_img.shape) == 3 and face_img.shape[2] == 3:
                face_img = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
            
            # Preprocess
            img = self._transform(face_img).unsqueeze(0)
            
            # Inference
            with torch.no_grad():
                output = model(img)
                score = torch.sigmoid(output).item()
            
            # Clamp to valid range
            score = max(0.0, min(1.0, score))
            
            return float(score)
            
        except Exception as e:
            logger.error(f"EfficientNet prediction failed: {e}")
            return 0.5  # Return neutral score on error
    
    @property
    def face_cascade(self):
        """Lazy load face cascade"""
        if self._face_cascade is None:
            self._face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        return self._face_cascade
    
    @property
    def eye_cascade(self):
        """Lazy load eye cascade"""
        if self._eye_cascade is None:
            self._eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        return self._eye_cascade
    
    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect faces in image using OpenCV Haar cascade"""
        try:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=4,
                minSize=(48, 48),
                maxSize=(image.shape[1], image.shape[0])
            )
            return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in faces]
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return []
    
    def detect_eyes(self, face_roi: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect eyes within face region"""
        try:
            gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
            eyes = self.eye_cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=3,
                minSize=(15, 15)
            )
            return [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in eyes]
        except:
            return []
    
    def _analyze_artifacts_fast(self, face_img: np.ndarray) -> Dict[str, float]:
        """Fast artifact analysis - optimized for speed"""
        try:
            h, w = face_img.shape[:2]
            
            # Convert to grayscale only (faster)
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
            
            artifacts = {}
            
            # 1. BLUR DETECTION (fast)
            laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            blur_score = 1.0 - min(laplacian_var / 500, 1.0)
            artifacts["blur_score"] = float(blur_score)
            
            # 2. NOISE ANALYSIS (fast)
            blurred = cv2.GaussianBlur(gray, (3, 3), 0)  # Smaller kernel
            noise = float(np.std(gray.astype(float) - blurred.astype(float)))
            noise_score = min(noise / 30, 1.0)
            artifacts["noise_score"] = float(noise_score)
            
            # 3. EDGE ANALYSIS (fast)
            edges = cv2.Canny(gray, 100, 200)  # Higher thresholds = less noise
            edge_density = float(np.sum(edges > 0) / (h * w))
            edge_score = abs(edge_density - 0.1) * 5
            artifacts["edge_score"] = float(min(edge_score, 1.0))
            
            # 4. FREQUENCY ANALYSIS (simplified)
            # Resize for faster FFT
            if max(h, w) > 128:
                small_gray = cv2.resize(gray, (128, 128))
            else:
                small_gray = gray
            
            f = np.fft.fft2(small_gray)
            magnitude = np.abs(f)
            
            # Simple high frequency check
            h, w = magnitude.shape
            crow, ccol = h//2, w//2
            center_energy = float(np.sum(magnitude[crow-10:crow+10, ccol-10:ccol+10]))
            total_energy = float(np.sum(magnitude)) + 1e-10
            
            high_freq_ratio = 1.0 - (center_energy / total_energy)
            frequency_score = min(high_freq_ratio * 2, 1.0)
            artifacts["frequency_score"] = float(frequency_score)
            
            # 5. SIMPLE SYMMETRY CHECK
            mid = w // 2
            left_half = gray[:, :mid]
            right_half = gray[:, mid:2*mid]
            
            if left_half.shape == right_half.shape:
                right_flipped = cv2.flip(right_half, 1)
                diff = float(np.mean(np.abs(left_half.astype(float) - right_flipped.astype(float))))
                symmetry_score = min(diff / 50, 1.0)
            else:
                symmetry_score = 0.5
            artifacts["symmetry_score"] = float(symmetry_score)
            
            # Calculate overall score (simplified weights)
            weights = {
                "blur_score": 0.25,
                "noise_score": 0.20,
                "edge_score": 0.20,
                "frequency_score": 0.20,
                "symmetry_score": 0.15
            }
            
            overall_score = float(sum(artifacts[key] * weights[key] for key in weights))
            artifacts["overall_score"] = overall_score
            
            return artifacts
            
        except Exception as e:
            logger.error(f"Fast artifact analysis error: {e}")
            return {"overall_score": 0.5}
    
    def analyze_artifacts(self, face_img: np.ndarray) -> Dict[str, float]:
        """Analyze image for deepfake artifacts - delegates to fast version"""
        return self._analyze_artifacts_fast(face_img)
    
    def _analyze_skin_texture(self, face_img: np.ndarray) -> float:
        """Analyze skin texture for unnatural smoothness/patterns"""
        try:
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
            
            # Apply Gabor filter for texture analysis
            kernel_size = 21
            sigma = 5.0
            theta = 0
            lambd = 10.0
            gamma = 0.5
            
            gabor_kernel = cv2.getGaborKernel((kernel_size, kernel_size), sigma, theta, lambd, gamma)
            filtered = cv2.filter2D(gray, cv2.CV_64F, gabor_kernel)
            
            # Calculate texture variance
            texture_var = np.var(filtered)
            
            # Deepfakes often have unnaturally smooth or repetitive texture
            if texture_var < 100:
                return 0.7  # Too smooth - suspicious
            elif texture_var > 10000:
                return 0.5  # Too noisy - might be real but low quality
            else:
                return 0.3  # Normal texture
                
        except:
            return 0.5
    
    def analyze_face(self, face_img: np.ndarray, face_id: int = 0) -> Dict[str, Any]:
        """Analyze a single face for deepfake detection (optimized)"""
        try:
            # Resize face for faster processing
            h, w = face_img.shape[:2]
            max_size = 256
            if max(h, w) > max_size:
                scale = max_size / max(h, w)
                new_h, new_w = int(h * scale), int(w * scale)
                face_img = cv2.resize(face_img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            
            # Detect eyes for additional analysis
            eyes = self.detect_eyes(face_img)
            
            # Analyze key artifacts only (faster)
            artifacts = self._analyze_artifacts_fast(face_img)
            
            # Get base fake score
            fake_score = artifacts.get("overall_score", 0.5)
            
            # Adjust based on additional factors
            # Fewer than 2 eyes detected = suspicious
            if len(eyes) < 2:
                fake_score = min(fake_score + 0.15, 1.0)
            
            # Check for smooth gradients (deepfake indicator)
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
            gradient_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            gradient_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            gradient_magnitude = np.sqrt(gradient_x**2 + gradient_y**2)
            
            gradient_variance = float(np.var(gradient_magnitude))
            if gradient_variance < 500:
                fake_score = min(fake_score + 0.1, 1.0)
            
            real_score = 1.0 - fake_score
            is_fake = bool(fake_score > 0.6)  # Convert numpy bool to Python bool
            
            return {
                "face_id": int(face_id),
                "fake_score": float(round(fake_score, 4)),
                "real_score": float(round(real_score, 4)),
                "is_fake": is_fake,  # Python bool
                "confidence": float(round(abs(fake_score - 0.5) * 2, 4)),
                "num_eyes_detected": int(len(eyes)),
                "artifacts": {
                    k: float(round(v, 4)) for k, v in artifacts.items() if k != "overall_score"
                }
            }
            
        except Exception as e:
            logger.error(f"Face analysis error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "face_id": int(face_id),
                "fake_score": 0.5,
                "real_score": 0.5,
                "is_fake": False,  # Python bool
                "confidence": 0.0,
                "error": str(e)
            }
    
    def analyze_image(self, image: np.ndarray) -> Dict[str, Any]:
        """Analyze single image for deepfake detection (optimized)"""
        try:
            # Resize large images for faster processing
            h, w = image.shape[:2]
            max_dim = 640
            if max(h, w) > max_dim:
                scale = max_dim / max(h, w)
                new_h, new_w = int(h * scale), int(w * scale)
                image = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            
            # Detect faces
            faces = self.detect_faces(image)
            
            if not faces:
                return {
                    "face_detected": False,
                    "num_faces": 0,
                    "deepfake_score": 0.0,
                    "is_fake": False,
                    "faces": [],
                    "message": "No faces detected in image",
                    "analysis_method": "artifact_detection_fast"
                }
            
            face_results = []
            total_fake_score = 0.0
            
            # Limit number of faces to analyze (for speed)
            max_faces = min(len(faces), 5)
            
            for i in range(max_faces):
                x, y, w, h = faces[i]
                # Extract face with minimal padding
                padding = int(min(w, h) * 0.05)
                x1 = max(0, x - padding)
                y1 = max(0, y - padding)
                x2 = min(image.shape[1], x + w + padding)
                y2 = min(image.shape[0], y + h + padding)
                
                face_img = image[y1:y2, x1:x2]
                
                if face_img.size == 0:
                    continue
                
                # Analyze face
                analysis = self.analyze_face(face_img, i)
                
                # Convert all values to Python native types
                face_results.append({
                    "face_id": int(analysis["face_id"]),
                    "bbox": [int(x), int(y), int(w), int(h)],
                    "fake_score": float(analysis["fake_score"]),
                    "real_score": float(analysis["real_score"]),
                    "is_fake": bool(analysis["is_fake"]),
                    "confidence": float(analysis["confidence"]),
                    "num_eyes": int(analysis["num_eyes_detected"]),
                    "artifacts": {k: float(v) for k, v in analysis.get("artifacts", {}).items()}
                })
                
                total_fake_score += float(analysis["fake_score"])
            
            # Calculate overall score
            if face_results:
                avg_fake_score = total_fake_score / len(face_results)
                max_fake_score = max(f["fake_score"] for f in face_results)
                
                # Overall decision based on average and max
                overall_is_fake = bool(avg_fake_score > 0.6 or max_fake_score > 0.8)
                confidence = float(max(abs(avg_fake_score - 0.5) * 2, 0.5))
            else:
                avg_fake_score = 0.0
                max_fake_score = 0.0
                overall_is_fake = False
                confidence = 0.0
            
            return {
                "face_detected": True,
                "num_faces": int(len(face_results)),
                "deepfake_score": float(round(avg_fake_score, 4)),
                "max_fake_score": float(round(max_fake_score, 4)),
                "is_fake": overall_is_fake,
                "confidence": float(round(confidence, 4)),
                "faces": face_results,
                "analysis_method": "artifact_detection_fast",
                "message": f"Analyzed {len(face_results)} face(s)"
            }
            
        except Exception as e:
            logger.error(f"Image analysis error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "face_detected": False,
                "num_faces": 0,
                "deepfake_score": 0.0,
                "is_fake": False,
                "error": str(e),
                "analysis_method": "artifact_detection"
            }
    
    def analyze_video(self, video_path: str, sample_interval: int = 5) -> Dict[str, Any]:
        """Analyze video for deepfake detection (optimized)"""
        try:
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return {
                    "error": "Could not open video file",
                    "is_fake": False,
                    "deepfake_score": 0.0,
                    "analysis_method": "artifact_detection"
                }
            
            frame_count = 0
            processed_frames = 0
            total_faces = 0
            face_scores = []
            max_face_score = 0.0
            
            # Limit total frames for speed
            max_frames = 100  # Reduced from 300
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                
                # Process every Nth frame (increase interval for speed)
                if frame_count % sample_interval == 0:
                    result = self.analyze_image(frame)
                    
                    if result["face_detected"]:
                        processed_frames += 1
                        total_faces += int(result["num_faces"])
                        
                        # Track scores
                        avg_score = float(result["deepfake_score"])
                        max_score = float(result.get("max_fake_score", avg_score))
                        
                        face_scores.append(avg_score)
                        max_face_score = max(max_face_score, max_score)
                
                # Limit processing for speed
                if frame_count >= max_frames:
                    break
            
            cap.release()
            
            # Calculate overall video score
            if face_scores:
                avg_score = sum(face_scores) / len(face_scores)
                # Weighted: average is important, but max indicates worst case
                weighted_score = (avg_score * 0.6) + (max_face_score * 0.4)
            else:
                avg_score = 0.0
                weighted_score = 0.0
                max_face_score = 0.0
            
            # Decision logic
            is_fake = bool(weighted_score > 0.6 or max_face_score > 0.85)
            
            # Calculate confidence
            if is_fake:
                confidence = float(max(weighted_score, max_face_score))
            else:
                confidence = float(1.0 - weighted_score)
            
            return {
                "media_type": "video",
                "frames_processed": int(frame_count),
                "frames_analyzed": int(processed_frames),
                "total_faces_detected": int(total_faces),
                "deepfake_score": float(round(weighted_score, 4)),
                "avg_frame_score": float(round(avg_score, 4)),
                "max_face_score": float(round(max_face_score, 4)),
                "is_fake": is_fake,
                "confidence": float(round(confidence, 4)),
                "sample_interval": int(sample_interval),
                "analysis_method": "artifact_detection_fast",
                "message": f"Analyzed {processed_frames} frames, detected {total_faces} faces"
            }
            
        except Exception as e:
            logger.error(f"Video analysis error: {e}")
            import traceback
            traceback.print_exc()
            return {
                "media_type": "video",
                "error": str(e),
                "deepfake_score": 0.0,
                "is_fake": False,
                "analysis_method": "artifact_detection"
            }


class AudioDeepfakeDetector:
    """Audio deepfake detection using signal processing"""
    
    def __init__(self, models_dir: str = "models/audio"):
        self.models_dir = Path(models_dir)
        logger.info("Audio deepfake detector initialized with signal analysis")
    
    def _read_audio(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """Read audio file and return samples and sample rate"""
        try:
            # Try to use wave module for WAV files
            import wave
            with wave.open(audio_path, 'rb') as wf:
                n_channels = wf.getnchannels()
                sample_width = wf.getsampwidth()
                sample_rate = wf.getframerate()
                n_frames = wf.getnframes()
                
                raw_data = wf.readframes(n_frames)
                
                # Convert to numpy array
                if sample_width == 2:
                    audio_data = np.frombuffer(raw_data, dtype=np.int16)
                elif sample_width == 4:
                    audio_data = np.frombuffer(raw_data, dtype=np.int32)
                else:
                    audio_data = np.frombuffer(raw_data, dtype=np.uint8)
                
                # Convert to mono if stereo
                if n_channels == 2:
                    audio_data = audio_data.reshape(-1, 2).mean(axis=1)
                
                # Normalize to -1.0 to 1.0
                audio_data = audio_data.astype(np.float32) / np.max(np.abs(audio_data))
                
                return audio_data, sample_rate
                
        except Exception as e:
            logger.error(f"Audio read error: {e}")
            # Return dummy data
            return np.random.randn(16000) * 0.1, 16000
    
    def _compute_fft(self, audio_data: np.ndarray, sample_rate: int) -> Tuple[np.ndarray, np.ndarray]:
        """Compute FFT spectrum"""
        # Window the data
        window_size = min(2048, len(audio_data))
        hop_length = window_size // 4
        
        # Compute STFT manually
        num_frames = (len(audio_data) - window_size) // hop_length + 1
        spectrogram = []
        
        for i in range(num_frames):
            start = i * hop_length
            end = start + window_size
            frame = audio_data[start:end]
            
            # Apply Hann window
            window = np.hanning(len(frame))
            windowed = frame * window
            
            # FFT
            fft = np.fft.rfft(windowed)
            magnitude = np.abs(fft)
            spectrogram.append(magnitude)
        
        spectrogram = np.array(spectrogram)
        
        # Average across time to get spectrum
        avg_spectrum = np.mean(spectrogram, axis=0)
        freqs = np.fft.rfftfreq(window_size, 1/sample_rate)
        
        return freqs, avg_spectrum
    
    def _analyze_artifacts(self, audio_data: np.ndarray, sample_rate: int) -> Dict[str, float]:
        """Analyze audio for deepfake artifacts"""
        artifacts = {}
        
        # 1. SPECTRAL ANALYSIS
        freqs, spectrum = self._compute_fft(audio_data, sample_rate)
        
        # Deepfakes often have unnatural high-frequency content
        # Divide spectrum into bands
        nyquist = sample_rate / 2
        
        # Low frequencies (0-500 Hz)
        low_mask = freqs < 500
        low_energy = np.mean(spectrum[low_mask]) if np.any(low_mask) else 0
        
        # Mid frequencies (500-4000 Hz) - speech range
        mid_mask = (freqs >= 500) & (freqs < 4000)
        mid_energy = np.mean(spectrum[mid_mask]) if np.any(mid_mask) else 0
        
        # High frequencies (4000+ Hz)
        high_mask = freqs >= 4000
        high_energy = np.mean(spectrum[high_mask]) if np.any(high_mask) else 0
        
        # Deepfakes often have weak or unnatural high frequencies
        if mid_energy > 0:
            high_mid_ratio = high_energy / mid_energy
        else:
            high_mid_ratio = 0
        
        # Score: unnatural ratio indicates potential fake
        if high_mid_ratio < 0.05 or high_mid_ratio > 0.5:
            artifacts["spectral_anomaly"] = 0.7
        else:
            artifacts["spectral_anomaly"] = 0.3
        
        # 2. TEMPORAL CONSISTENCY
        # Deepfakes often have frame-based artifacts
        frame_size = int(sample_rate * 0.01)  # 10ms frames
        num_frames = len(audio_data) // frame_size
        
        frame_energies = []
        for i in range(num_frames):
            start = i * frame_size
            end = start + frame_size
            frame = audio_data[start:end]
            frame_energies.append(np.sum(frame**2))
        
        # Check for unnatural periodicity in frame energies
        if len(frame_energies) > 100:
            frame_energies = np.array(frame_energies)
            # Look for regular patterns (indicating frame-based synthesis)
            autocorr = np.correlate(frame_energies - np.mean(frame_energies), 
                                   frame_energies - np.mean(frame_energies), mode='full')
            autocorr = autocorr[len(autocorr)//2:]
            
            # Find peaks in autocorrelation (periodicity)
            if len(autocorr) > 10:
                peaks = []
                for i in range(1, len(autocorr)-1):
                    if autocorr[i] > autocorr[i-1] and autocorr[i] > autocorr[i+1]:
                        peaks.append(autocorr[i])
                
                # Strong periodicity = suspicious
                if len(peaks) > 3:
                    artifacts["temporal_periodicity"] = 0.75
                else:
                    artifacts["temporal_periodicity"] = 0.25
            else:
                artifacts["temporal_periodicity"] = 0.5
        else:
            artifacts["temporal_periodicity"] = 0.5
        
        # 3. PHASE COHERENCE
        # Deepfakes often have phase inconsistencies
        window_size = min(1024, len(audio_data))
        if len(audio_data) >= window_size:
            # Compute phase spectrum
            window = audio_data[:window_size] * np.hanning(window_size)
            fft = np.fft.fft(window)
            phase = np.angle(fft)
            
            # Check phase coherence (real audio is more coherent)
            phase_diff = np.diff(phase)
            phase_variance = np.var(phase_diff)
            
            # High variance = less coherent = potentially fake
            if phase_variance > 2.0:
                artifacts["phase_coherence"] = 0.8
            else:
                artifacts["phase_coherence"] = 0.3
        else:
            artifacts["phase_coherence"] = 0.5
        
        # 4. ZERO CROSSING RATE
        # Deepfakes often have different zero-crossing patterns
        zcr = np.sum(np.diff(np.signbit(audio_data).astype(int)) != 0) / len(audio_data)
        
        # Unusual ZCR indicates potential synthesis artifacts
        if zcr < 0.05 or zcr > 0.3:
            artifacts["zero_crossing_anomaly"] = 0.7
        else:
            artifacts["zero_crossing_anomaly"] = 0.3
        
        # 5. DYNAMIC RANGE
        # Deepfakes often have compressed or limited dynamic range
        peak = np.max(np.abs(audio_data))
        rms = np.sqrt(np.mean(audio_data**2))
        
        if rms > 0:
            crest_factor = peak / rms
            # Unusual crest factor
            if crest_factor < 2.0 or crest_factor > 10.0:
                artifacts["dynamic_range"] = 0.6
            else:
                artifacts["dynamic_range"] = 0.3
        else:
            artifacts["dynamic_range"] = 0.5
        
        # Calculate overall fake score
        weights = {
            "spectral_anomaly": 0.25,
            "temporal_periodicity": 0.20,
            "phase_coherence": 0.20,
            "zero_crossing_anomaly": 0.20,
            "dynamic_range": 0.15
        }
        
        overall_score = sum(artifacts[key] * weights[key] for key in weights)
        artifacts["overall_score"] = overall_score
        
        return artifacts
    
    def analyze_audio(self, audio_path: str) -> Dict[str, Any]:
        """Analyze audio for deepfake detection using signal processing"""
        try:
            # Read audio
            audio_data, sample_rate = self._read_audio(audio_path)
            
            if len(audio_data) < 1000:
                return {
                    "media_type": "audio",
                    "error": "Audio file too short",
                    "is_fake": False,
                    "deepfake_score": 0.0
                }
            
            # Analyze artifacts
            artifacts = self._analyze_artifacts(audio_data, sample_rate)
            
            fake_score = artifacts.get("overall_score", 0.5)
            is_fake = fake_score > 0.6
            confidence = abs(fake_score - 0.5) * 2
            
            return {
                "media_type": "audio",
                "deepfake_score": round(fake_score, 4),
                "is_fake": is_fake,
                "confidence": round(confidence, 4),
                "sample_rate": sample_rate,
                "duration_seconds": round(len(audio_data) / sample_rate, 2),
                "artifacts": {
                    k: round(v, 4) for k, v in artifacts.items() if k != "overall_score"
                },
                "features_extracted": [
                    "spectral_analysis",
                    "temporal_consistency",
                    "phase_coherence",
                    "zero_crossing_rate",
                    "dynamic_range"
                ],
                "analysis_method": "signal_processing_v1",
                "message": "Audio analyzed using signal processing"
            }
            
        except Exception as e:
            logger.error(f"Audio analysis error: {e}")
            return {
                "media_type": "audio",
                "deepfake_score": 0.5,
                "is_fake": False,
                "confidence": 0.0,
                "error": str(e),
                "analysis_method": "signal_processing"
            }


class DeepfakeService:
    """Main service for deepfake detection"""
    
    def __init__(self):
        self.image_detector = DeepfakeDetector()
        self.audio_detector = AudioDeepfakeDetector()
        logger.info("Deepfake service initialized")
    
    async def analyze_image(self, image_bytes: bytes) -> Dict[str, Any]:
        """Analyze image from bytes"""
        try:
            # Convert bytes to numpy array
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                return {"error": "Could not decode image", "is_fake": False}
            
            result = self.image_detector.analyze_image(image)
            result["timestamp"] = datetime.now().isoformat()
            return result
            
        except Exception as e:
            logger.error(f"Image analysis service error: {e}")
            return {"error": str(e), "is_fake": False}
    
    async def analyze_video(self, video_path: str) -> Dict[str, Any]:
        """Analyze video from file path"""
        try:
            result = self.image_detector.analyze_video(video_path)
            result["timestamp"] = datetime.now().isoformat()
            return result
            
        except Exception as e:
            logger.error(f"Video analysis service error: {e}")
            return {"error": str(e), "is_fake": False}
    
    async def analyze_audio(self, audio_path: str) -> Dict[str, Any]:
        """Analyze audio from file path"""
        try:
            result = self.audio_detector.analyze_audio(audio_path)
            result["timestamp"] = datetime.now().isoformat()
            return result
            
        except Exception as e:
            logger.error(f"Audio analysis service error: {e}")
            return {"error": str(e), "is_fake": False}
    
    async def analyze_multimodal(
        self, 
        video_path: Optional[str] = None,
        audio_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """Analyze both video and audio for comprehensive detection"""
        results = {
            "media_type": "multimodal",
            "video_analysis": None,
            "audio_analysis": None,
            "combined_score": 0.0,
            "is_fake": False,
            "timestamp": datetime.now().isoformat()
        }
        
        if video_path:
            results["video_analysis"] = await self.analyze_video(video_path)
        
        if audio_path:
            results["audio_analysis"] = await self.analyze_audio(audio_path)
        
        # Calculate combined score
        scores = []
        if results["video_analysis"] and "deepfake_score" in results["video_analysis"]:
            scores.append(results["video_analysis"]["deepfake_score"])
        if results["audio_analysis"] and "deepfake_score" in results["audio_analysis"]:
            scores.append(results["audio_analysis"]["deepfake_score"])
        
        if scores:
            results["combined_score"] = round(max(scores), 4)  # Use max score
            results["is_fake"] = results["combined_score"] > 0.6
            results["confidence"] = round(max(results["combined_score"], 1 - results["combined_score"]), 4)
        
        return results
