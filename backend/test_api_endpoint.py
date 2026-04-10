"""
Quick test for API endpoint serialization
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

import asyncio
import tempfile
import numpy as np
import cv2
from fastapi.encoders import jsonable_encoder

from app.services.deepfake_service import DeepfakeService

def create_test_image():
    """Create a simple test image"""
    img = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    # Add a face-like ellipse
    center = (320, 240)
    axes = (150, 200)
    cv2.ellipse(img, center, axes, 0, 0, 360, (200, 180, 160), -1)
    # Add eyes
    cv2.circle(img, (270, 200), 20, (255, 255, 255), -1)
    cv2.circle(img, (370, 200), 20, (255, 255, 255), -1)
    cv2.circle(img, (270, 200), 10, (50, 50, 50), -1)
    cv2.circle(img, (370, 200), 10, (50, 50, 50), -1)
    return img

async def test_serialization():
    """Test that API responses can be serialized"""
    print("="*70)
    print("TESTING API SERIALIZATION")
    print("="*70)
    
    service = DeepfakeService()
    
    # Test image analysis
    print("\n1. Testing image analysis...")
    img = create_test_image()
    _, img_encoded = cv2.imencode('.jpg', img)
    img_bytes = img_encoded.tobytes()
    
    result = await service.analyze_image(img_bytes)
    
    print(f"   Result keys: {list(result.keys())}")
    print(f"   is_fake type: {type(result.get('is_fake'))}")
    print(f"   deepfake_score type: {type(result.get('deepfake_score'))}")
    
    # Try to serialize with FastAPI's encoder
    print("\n2. Testing JSON serialization...")
    try:
        encoded = jsonable_encoder(result)
        print("✅ Serialization successful!")
        print(f"   is_fake in encoded: {encoded.get('is_fake')} (type: {type(encoded.get('is_fake'))})")
    except Exception as e:
        print(f"❌ Serialization failed: {e}")
        return False
    
    # Test video analysis
    print("\n3. Testing video analysis...")
    with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as f:
        temp_video = f.name
    
    try:
        # Create simple video
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_video, fourcc, 5, (640, 480))
        for _ in range(5):
            frame = create_test_image()
            out.write(frame)
        out.release()
        
        result = await service.analyze_video(temp_video)
        
        print(f"   Result keys: {list(result.keys())}")
        print(f"   is_fake type: {type(result.get('is_fake'))}")
        
        # Serialize
        try:
            encoded = jsonable_encoder(result)
            print("✅ Video serialization successful!")
        except Exception as e:
            print(f"❌ Video serialization failed: {e}")
            return False
            
    finally:
        try:
            os.unlink(temp_video)
        except:
            pass
    
    print("\n" + "="*70)
    print("✅ ALL SERIALIZATION TESTS PASSED")
    print("="*70)
    return True

if __name__ == "__main__":
    import os
    success = asyncio.run(test_serialization())
    sys.exit(0 if success else 1)
