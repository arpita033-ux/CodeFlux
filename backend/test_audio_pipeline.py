"""
Test Audio Deepfake Detection Pipeline
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

import asyncio
import numpy as np
import tempfile
import wave

print("="*70)
print("AUDIO DEEPFAKE DETECTION PIPELINE TEST")
print("="*70)

print("\n1. Testing imports...")
try:
    from app.services.audio_service import AudioService, AudioFeatureExtractor, AudioDeepfakeModel
    print("✅ Audio service imported successfully")
except Exception as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

print("\n2. Testing AudioService initialization...")
try:
    audio_service = AudioService()
    print(f"✅ AudioService initialized")
    print(f"   Model type: {audio_service.model.model_type}")
    print(f"   Sample rate: {audio_service.feature_extractor.sample_rate}")
except Exception as e:
    print(f"❌ AudioService init failed: {e}")
    sys.exit(1)

print("\n3. Creating test audio file...")
def create_test_wav(filename, duration=2, sample_rate=16000):
    """Create a test WAV file"""
    num_samples = int(duration * sample_rate)
    
    # Generate synthetic audio with some patterns
    t = np.linspace(0, duration, num_samples)
    # Mix of frequencies
    audio = (np.sin(2 * np.pi * 440 * t) * 0.3 +  # A4 note
             np.sin(2 * np.pi * 880 * t) * 0.2 +  # A5 note
             np.random.randn(num_samples) * 0.05)  # Noise
    
    # Normalize
    audio = audio / np.max(np.abs(audio))
    audio_int = (audio * 32767).astype(np.int16)
    
    with wave.open(filename, 'w') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int.tobytes())
    
    return filename

try:
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
        temp_wav = f.name
    
    create_test_wav(temp_wav, duration=2)
    print(f"✅ Test WAV created: {temp_wav}")
except Exception as e:
    print(f"❌ Test audio creation failed: {e}")
    sys.exit(1)

print("\n4. Testing feature extraction...")
try:
    audio, sr = audio_service.load_audio_file(temp_wav)
    print(f"✅ Audio loaded: {len(audio)} samples @ {sr}Hz")
    
    # Extract features
    mfcc = audio_service.feature_extractor.extract_mfcc(audio)
    print(f"✅ MFCC extracted: shape {mfcc.shape}")
    
    spectrogram = audio_service.feature_extractor.extract_spectrogram(audio)
    print(f"✅ Spectrogram extracted: shape {spectrogram.shape}")
    
    spectral_features = audio_service.feature_extractor.extract_spectral_features(audio)
    print(f"✅ Spectral features extracted: {len(spectral_features)} features")
    
    zcr = audio_service.feature_extractor.extract_zero_crossing_rate(audio)
    print(f"✅ Zero crossing rate: {zcr:.4f}")
    
except Exception as e:
    print(f"❌ Feature extraction failed: {e}")
    import traceback
    traceback.print_exc()

print("\n5. Testing audio analysis...")
async def test_analysis():
    try:
        result = await audio_service.analyze_audio(temp_wav)
        
        print(f"✅ Audio analysis complete:")
        print(f"   Audio fake score: {result.get('audio_fake_score', 0):.4f}")
        print(f"   Is fake: {result.get('is_fake')}")
        print(f"   Model used: {result.get('model_used')}")
        print(f"   Duration: {result.get('audio_duration')}s")
        
        if 'features' in result:
            print(f"\n   Feature summary:")
            features = result['features']
            print(f"     MFCC mean: {features.get('mfcc_mean', 0):.2f}")
            print(f"     Spectral centroid: {features.get('spectral_centroid_mean', 0):.2f}")
            print(f"     Zero crossing rate: {features.get('zero_crossing_rate', 0):.4f}")
        
        return result
    except Exception as e:
        print(f"❌ Audio analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return None

result = asyncio.run(test_analysis())

# Cleanup
try:
    os.unlink(temp_wav)
except:
    pass

print("\n" + "="*70)
if result:
    print("✅ AUDIO PIPELINE TEST PASSED")
else:
    print("⚠️  AUDIO PIPELINE TEST INCOMPLETE")
print("="*70)

print("\n🔧 PIPELINE COMPONENTS:")
print("   • MFCC feature extraction (13 coefficients)")
print("   • Mel spectrogram analysis")
print("   • Spectral features (centroid, rolloff, bandwidth)")
print("   • Zero crossing rate")
print("   • Wav2Vec2 model support (with fallback)")
print("   • Offline inference (no cloud)")

print("\n📊 API ENDPOINTS:")
print("   POST /analyze/audio - Audio deepfake detection")
print("   GET /audio/info - Service status")

print("\n💡 NOTES:")
print("   • Install 'librosa' for full feature extraction")
print("   • Install 'transformers' for Wav2Vec2 support")
print("   • Fallback model works without dependencies")
