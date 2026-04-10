"""
Test Vision Pipeline - YOLOv8 Face Detection + Deepfake Analysis
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

import asyncio
import numpy as np
import cv2

# Test imports
print("="*60)
print("VISION PIPELINE TEST")
print("="*60)

print("\n1. Testing imports...")
try:
    from app.services.vision_service import VisionService
    from app.services.deepfake_service import DeepfakeService
    print("✅ Services imported successfully")
except Exception as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

print("\n2. Testing VisionService initialization...")
try:
    vision_service = VisionService()
    print(f"✅ VisionService initialized")
    print(f"   YOLO model: {vision_service.yolo_model is not None}")
    print(f"   Deepfake model: {vision_service.deepfake_model}")
except Exception as e:
    print(f"❌ VisionService init failed: {e}")

print("\n3. Testing DeepfakeService initialization...")
try:
    deepfake_service = DeepfakeService()
    print(f"✅ DeepfakeService initialized")
except Exception as e:
    print(f"❌ DeepfakeService init failed: {e}")

print("\n4. Creating test image with face...")
try:
    # Create test image
    img = np.random.randint(30, 200, (480, 640, 3), dtype=np.uint8)
    # Add face ellipse
    cv2.ellipse(img, (320, 240), (140, 180), 0, 0, 360, (210, 180, 160), -1)
    # Add eyes
    cv2.circle(img, (270, 210), 18, (255, 255, 255), -1)
    cv2.circle(img, (370, 210), 18, (255, 255, 255), -1)
    cv2.circle(img, (270, 210), 8, (40, 40, 60), -1)
    cv2.circle(img, (370, 210), 8, (40, 40, 60), -1)
    # Add blur for fake indicators
    img = cv2.GaussianBlur(img, (7, 7), 3)
    
    _, img_encoded = cv2.imencode('.jpg', img)
    img_bytes = img_encoded.tobytes()
    print(f"✅ Test image created: {len(img_bytes)} bytes")
except Exception as e:
    print(f"❌ Test image creation failed: {e}")
    sys.exit(1)

print("\n5. Testing deepfake analysis...")
async def test_analysis():
    try:
        result = await deepfake_service.analyze_image(img_bytes)
        print(f"✅ Analysis complete:")
        print(f"   Face detected: {result.get('face_detected')}")
        print(f"   Num faces: {result.get('num_faces')}")
        print(f"   Deepfake score: {result.get('deepfake_score', 0):.4f}")
        print(f"   Is fake: {result.get('is_fake')}")
        return result
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return None

result = asyncio.run(test_analysis())

print("\n" + "="*60)
if result:
    print("✅ VISION PIPELINE TEST PASSED")
else:
    print("⚠️  VISION PIPELINE TEST INCOMPLETE")
print("="*60)

print("\n🔧 PIPELINE COMPONENTS:")
print("   • YOLOv8 face detection")
print("   • Frame extraction from video")
print("   • Face cropping")
print("   • Deepfake detection (EfficientNet/Artifact analysis)")
print("   • JSON output with bounding boxes and scores")
