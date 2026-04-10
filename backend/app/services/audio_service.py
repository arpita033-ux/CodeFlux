"""
Audio Deepfake Detection Service
Extracts audio from video, analyzes using MFCC features and Wav2Vec2 (or fallback)
"""

import numpy as np
import librosa
import cv2
from typing import Dict, Any, Optional, Tuple, List
import logging
from pathlib import Path
import tempfile
import os
from datetime import datetime

logger = logging.getLogger(__name__)


class AudioFeatureExtractor:
    """Extract audio features for deepfake detection"""
    
    def __init__(self, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.n_mfcc = 13
        self.n_fft = 2048
        self.hop_length = 512
    
    def extract_mfcc(self, audio: np.ndarray) -> np.ndarray:
        """Extract MFCC features"""
        try:
            mfccs = librosa.feature.mfcc(
                y=audio,
                sr=self.sample_rate,
                n_mfcc=self.n_mfcc,
                n_fft=self.n_fft,
                hop_length=self.hop_length
            )
            return mfccs
        except Exception as e:
            logger.error(f"MFCC extraction failed: {e}")
            return np.zeros((self.n_mfcc, 100))
    
    def extract_spectrogram(self, audio: np.ndarray) -> np.ndarray:
        """Extract mel spectrogram"""
        try:
            spectrogram = librosa.feature.melspectrogram(
                y=audio,
                sr=self.sample_rate,
                n_fft=self.n_fft,
                hop_length=self.hop_length
            )
            # Convert to log scale (dB)
            log_spec = librosa.power_to_db(spectrogram, ref=np.max)
            return log_spec
        except Exception as e:
            logger.error(f"Spectrogram extraction failed: {e}")
            return np.zeros((128, 100))
    
    def extract_zero_crossing_rate(self, audio: np.ndarray) -> float:
        """Extract zero crossing rate"""
        try:
            zcr = librosa.feature.zero_crossing_rate(audio)[0]
            return float(np.mean(zcr))
        except:
            return 0.0
    
    def extract_spectral_features(self, audio: np.ndarray) -> Dict[str, float]:
        """Extract spectral features"""
        try:
            # Spectral centroid
            centroid = librosa.feature.spectral_centroid(y=audio, sr=self.sample_rate)[0]
            # Spectral rolloff
            rolloff = librosa.feature.spectral_rolloff(y=audio, sr=self.sample_rate)[0]
            # Spectral bandwidth
            bandwidth = librosa.feature.spectral_bandwidth(y=audio, sr=self.sample_rate)[0]
            
            return {
                "spectral_centroid_mean": float(np.mean(centroid)),
                "spectral_centroid_std": float(np.std(centroid)),
                "spectral_rolloff_mean": float(np.mean(rolloff)),
                "spectral_rolloff_std": float(np.std(rolloff)),
                "spectral_bandwidth_mean": float(np.mean(bandwidth)),
                "spectral_bandwidth_std": float(np.std(bandwidth))
            }
        except Exception as e:
            logger.error(f"Spectral feature extraction failed: {e}")
            return {
                "spectral_centroid_mean": 0.0,
                "spectral_centroid_std": 0.0,
                "spectral_rolloff_mean": 0.0,
                "spectral_rolloff_std": 0.0,
                "spectral_bandwidth_mean": 0.0,
                "spectral_bandwidth_std": 0.0
            }


class AudioDeepfakeModel:
    """Audio deepfake detection model (Wav2Vec2 or fallback)"""
    
    def __init__(self, models_dir: str = "models/audio"):
        self.models_dir = Path(models_dir)
        self.model = None
        self.processor = None
        self.model_type = "fallback"
        self._load_model()
    
    def _load_model(self):
        """Try to load Wav2Vec2 model, fallback to rule-based"""
        try:
            # Try loading Wav2Vec2 for audio deepfake detection
            from transformers import Wav2Vec2ForSequenceClassification, Wav2Vec2FeatureExtractor
            
            model_path = self.models_dir / "wav2vec2-deepfake"
            
            if model_path.exists():
                logger.info(f"Loading Wav2Vec2 model from {model_path}")
                self.model = Wav2Vec2ForSequenceClassification.from_pretrained(str(model_path))
                self.processor = Wav2Vec2FeatureExtractor.from_pretrained(str(model_path))
                self.model.eval()
                self.model_type = "wav2vec2"
                logger.info("✅ Wav2Vec2 model loaded")
            else:
                logger.info("Wav2Vec2 model not found, using fallback")
                self.model_type = "fallback"
        except ImportError:
            logger.info("transformers not installed, using fallback detection")
            self.model_type = "fallback"
        except Exception as e:
            logger.warning(f"Failed to load Wav2Vec2: {e}")
            self.model_type = "fallback"
    
    def predict(self, audio: np.ndarray, features: Dict) -> Tuple[float, bool]:
        """Predict deepfake probability"""
        if self.model_type == "wav2vec2" and self.model is not None:
            return self._predict_wav2vec2(audio)
        else:
            return self._predict_fallback(features)
    
    def _predict_wav2vec2(self, audio: np.ndarray) -> Tuple[float, bool]:
        """Predict using Wav2Vec2"""
        try:
            import torch
            
            # Process audio
            inputs = self.processor(audio, sampling_rate=16000, return_tensors="pt", padding=True)
            
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits
                probabilities = torch.softmax(logits, dim=-1)
                fake_prob = probabilities[0][1].item()  # Class 1 = fake
            
            return fake_prob, fake_prob > 0.5
        except Exception as e:
            logger.error(f"Wav2Vec2 prediction failed: {e}")
            return 0.5, False
    
    def _predict_fallback(self, features: Dict) -> Tuple[float, bool]:
        """Fallback prediction using feature analysis"""
        # Analyze MFCC and spectral features for anomalies
        scores = []
        
        # Check spectral centroid consistency
        centroid_std = features.get("spectral_centroid_std", 0)
        if centroid_std < 100:  # Too consistent = suspicious
            scores.append(0.7)
        elif centroid_std > 1000:  # Too variable = suspicious
            scores.append(0.6)
        else:
            scores.append(0.3)
        
        # Check spectral rolloff
        rolloff_mean = features.get("spectral_rolloff_mean", 0)
        if rolloff_mean < 2000:  # Low high-frequency content = suspicious
            scores.append(0.6)
        else:
            scores.append(0.3)
        
        # Average score
        avg_score = sum(scores) / len(scores) if scores else 0.5
        
        return avg_score, avg_score > 0.6


class AudioService:
    """Main service for audio deepfake detection"""
    
    def __init__(self):
        self.feature_extractor = AudioFeatureExtractor()
        self.model = AudioDeepfakeModel()
        logger.info(f"Audio service initialized (model: {self.model.model_type})")
    
    def extract_audio_from_video(self, video_path: str) -> Tuple[np.ndarray, int]:
        """Extract audio from video file using OpenCV"""
        try:
            # Open video
            cap = cv2.VideoCapture(video_path)
            
            if not cap.isOpened():
                return np.array([]), 0
            
            # Get audio properties (OpenCV doesn't directly support audio extraction)
            # We'll need to use a different approach or return empty
            cap.release()
            
            # For now, return placeholder - in production use ffmpeg-python
            logger.warning("Audio extraction from video requires ffmpeg. Using placeholder.")
            return np.array([]), 0
            
        except Exception as e:
            logger.error(f"Audio extraction failed: {e}")
            return np.array([]), 0
    
    def load_audio_file(self, audio_path: str) -> Tuple[np.ndarray, int]:
        """Load audio file using librosa"""
        try:
            audio, sr = librosa.load(audio_path, sr=self.feature_extractor.sample_rate)
            return audio, sr
        except Exception as e:
            logger.error(f"Audio loading failed: {e}")
            return np.array([]), 0
    
    async def analyze_audio(self, audio_path: str) -> Dict[str, Any]:
        """
        Analyze audio for deepfake detection
        
        Args:
            audio_path: Path to audio file (wav, mp3, etc.)
            
        Returns:
            Dictionary with detection results
        """
        try:
            # Load audio
            audio, sr = self.load_audio_file(audio_path)
            
            if len(audio) == 0:
                return {
                    "audio_fake_score": 0.0,
                    "is_fake": False,
                    "error": "Could not load audio",
                    "model_used": "none"
                }
            
            # Extract features
            mfcc = self.feature_extractor.extract_mfcc(audio)
            spectrogram = self.feature_extractor.extract_spectrogram(audio)
            spectral_features = self.feature_extractor.extract_spectral_features(audio)
            zcr = self.feature_extractor.extract_zero_crossing_rate(audio)
            
            # Create feature summary
            features = {
                "mfcc_mean": float(np.mean(mfcc)),
                "mfcc_std": float(np.std(mfcc)),
                "spectrogram_mean": float(np.mean(spectrogram)),
                "spectrogram_std": float(np.std(spectrogram)),
                "zero_crossing_rate": zcr,
                **spectral_features
            }
            
            # Run prediction
            fake_score, is_fake = self.model.predict(audio, features)
            
            return {
                "audio_fake_score": round(fake_score, 4),
                "is_fake": bool(is_fake),
                "model_used": self.model.model_type,
                "features": features,
                "audio_duration": round(len(audio) / sr, 2) if sr > 0 else 0,
                "sample_rate": sr,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Audio analysis failed: {e}")
            import traceback
            traceback.print_exc()
            return {
                "audio_fake_score": 0.0,
                "is_fake": False,
                "error": str(e),
                "model_used": "error"
            }
    
    async def analyze_audio_from_bytes(self, audio_bytes: bytes, ext: str = ".wav") -> Dict[str, Any]:
        """Analyze audio from bytes"""
        # Save to temp file
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
            f.write(audio_bytes)
            temp_path = f.name
        
        try:
            result = await self.analyze_audio(temp_path)
            return result
        finally:
            try:
                os.unlink(temp_path)
            except:
                pass
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            "model_type": self.model.model_type,
            "model_loaded": self.model.model is not None,
            "sample_rate": self.feature_extractor.sample_rate,
            "n_mfcc": self.feature_extractor.n_mfcc,
            "capabilities": [
                "mfcc_extraction",
                "spectrogram_analysis",
                "spectral_features",
                "deepfake_detection"
            ]
        }
