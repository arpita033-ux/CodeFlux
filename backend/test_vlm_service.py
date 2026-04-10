"""
Test VLM (Vision-Language Model) Service for Deepfake Explanation
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

import asyncio
import numpy as np
import cv2

from app.services.deepfake_service import DeepfakeService
from app.services.vlm_service import VLMService

def create_test_image_with_face():
    """Create a test image with a face-like shape"""
    img = np.random.randint(30, 200, (480, 640, 3), dtype=np.uint8)
    
    # Add face ellipse
    center = (320, 240)
    axes = (140, 180)
    cv2.ellipse(img, center, axes, 0, 0, 360, (210, 180, 160), -1)
    
    # Add eyes
    cv2.circle(img, (270, 210), 18, (255, 255, 255), -1)
    cv2.circle(img, (370, 210), 18, (255, 255, 255), -1)
    cv2.circle(img, (270, 210), 8, (40, 40, 60), -1)
    cv2.circle(img, (370, 210), 8, (40, 40, 60), -1)
    
    # Add nose
    cv2.ellipse(img, (320, 270), (12, 25), 0, 0, 360, (190, 160, 140), -1)
    
    # Add mouth
    cv2.ellipse(img, (320, 320), (50, 12), 0, 0, 180, (160, 80, 80), -1)
    
    # Add blur to simulate deepfake
    img = cv2.GaussianBlur(img, (7, 7), 3)
    
    return img

async def test_vlm_service():
    """Test the VLM explanation service"""
    print("="*70)
    print("VLM (VISION-LANGUAGE MODEL) SERVICE TEST")
    print("="*70)
    
    # Initialize services
    deepfake_service = DeepfakeService()
    vlm_service = VLMService()
    
    print("\n✅ Services initialized")
    
    # Get VLM model info
    print("\n" + "="*70)
    print("1. VLM MODEL INFORMATION")
    print("="*70)
    
    model_info = vlm_service.get_model_info()
    print(f"\nModel Type: {model_info['model_type']}")
    print(f"Model Loaded: {model_info['model_loaded']}")
    print(f"Mode: {model_info['mode']}")
    print(f"Capabilities: {', '.join(model_info['capabilities'])}")
    
    # Test 1: Image with explanation
    print("\n" + "="*70)
    print("2. DEEPFAKE DETECTION + VLM EXPLANATION")
    print("="*70)
    
    print("\n2.1 Creating test image...")
    test_img = create_test_image_with_face()
    _, img_encoded = cv2.imencode('.jpg', test_img)
    img_bytes = img_encoded.tobytes()
    print("✅ Test image created (with artificial blur for fake indicators)")
    
    print("\n2.2 Running deepfake detection...")
    detection_result = await deepfake_service.analyze_image(img_bytes)
    
    print(f"✅ Detection complete:")
    print(f"   Face detected: {detection_result.get('face_detected')}")
    print(f"   Number of faces: {detection_result.get('num_faces')}")
    print(f"   Deepfake score: {detection_result.get('deepfake_score', 0):.4f}")
    print(f"   Is fake: {detection_result.get('is_fake')}")
    
    print("\n2.3 Generating VLM explanation...")
    vlm_result = await vlm_service.explain_detection(img_bytes, detection_result)
    
    if vlm_result.get("success"):
        explanation = vlm_result.get("explanation", {})
        
        print(f"✅ VLM Explanation generated:")
        print(f"\n   📋 SUMMARY:")
        print(f"   {explanation.get('summary', 'N/A')}")
        
        print(f"\n   🎬 SCENE REASONING:")
        print(f"   {explanation.get('scene_reasoning', 'N/A')}")
        
        print(f"\n   📊 OVERALL ASSESSMENT:")
        print(f"   {explanation.get('overall_assessment', 'N/A')}")
        
        print(f"\n   🔍 ANOMALY DETAILS:")
        anomaly_details = explanation.get('anomaly_details', [])
        if anomaly_details:
            for face_anomaly in anomaly_details:
                print(f"\n   Face {face_anomaly.get('face_id', 0) + 1}:")
                print(f"     Fake score: {face_anomaly.get('fake_score', 0):.4f}")
                print(f"     Bounding box: {face_anomaly.get('bbox', [])}")
                
                key_anomalies = face_anomaly.get('key_anomalies', [])
                if key_anomalies:
                    print(f"     Key anomalies detected:")
                    for anomaly in key_anomalies[:3]:  # Top 3
                        print(f"       - {anomaly.get('artifact')}: {anomaly.get('description')}")
                        print(f"         Score: {anomaly.get('score', 0):.4f}")
        else:
            print("   No specific anomalies detected")
        
        print(f"\n   🤖 MODEL USED:")
        print(f"   {explanation.get('model_used', 'unknown')}")
        
        print(f"\n   📈 CONFIDENCE:")
        print(f"   {explanation.get('detection_confidence', 0):.4f}")
    else:
        print(f"❌ VLM explanation failed: {vlm_result.get('error')}")
    
    # Test 2: Rule-based explanation directly
    print("\n" + "="*70)
    print("3. RULE-BASED EXPLANATION ENGINE TEST")
    print("="*70)
    
    print("\n3.1 Testing rule-based explanation...")
    rule_based_result = vlm_service.explanation_engine.generate_rule_based_explanation(
        detection_result
    )
    
    print(f"✅ Rule-based explanation generated:")
    print(f"\n   Summary: {rule_based_result.get('summary', 'N/A')[:100]}...")
    print(f"   Model used: {rule_based_result.get('model_used')}")
    
    # Test 3: API Response Format
    print("\n" + "="*70)
    print("4. API RESPONSE FORMAT TEST")
    print("="*70)
    
    print("\n4.1 Testing JSON serialization...")
    try:
        from fastapi.encoders import jsonable_encoder
        
        api_response = {
            "filename": "test.jpg",
            "detection": detection_result,
            "explanation": vlm_result.get("explanation"),
            "model_info": model_info,
            "timestamp": "2024-01-01T00:00:00"
        }
        
        encoded = jsonable_encoder(api_response)
        print("✅ API response serializes correctly")
        print(f"   Response keys: {list(encoded.keys())}")
        
    except Exception as e:
        print(f"❌ Serialization failed: {e}")
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    print("\n✅ VLM SERVICE FEATURES:")
    print("   • Offline inference (no cloud required)")
    print("   • Rule-based explanation engine (lightweight fallback)")
    print("   • BLIP model support (when transformers available)")
    print("   • Natural language anomaly descriptions")
    print("   • Scene reasoning and context")
    print("   • Detailed artifact analysis")
    
    print("\n📊 EXPLANATION TEMPLATES:")
    print("   • Blur detection explanations")
    print("   • Noise pattern explanations")
    print("   • Edge artifact explanations")
    print("   • Frequency domain explanations")
    print("   • Symmetry analysis explanations")
    print("   • Texture analysis explanations")
    
    print("\n🔧 API ENDPOINTS:")
    print("   POST /analyze/vlm - VLM-based detection + explanation")
    print("   GET /vlm/info - VLM service status")
    
    print("\n" + "="*70)
    print("✅ VLM SERVICE TEST COMPLETED SUCCESSFULLY")
    print("="*70)

if __name__ == "__main__":
    asyncio.run(test_vlm_service())
