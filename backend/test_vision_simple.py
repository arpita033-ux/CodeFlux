"""
Simple test script for vision service
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.vision_service import VisionService
import numpy as np

def test_vision_service():
    """Test the vision service with a dummy image"""
    print("Testing Vision Service...")
    
    # Initialize vision service
    vision = VisionService()
    
    # Get model info
    model_info = vision.get_model_info()
    print("Model Info:")
    for key, value in model_info.items():
        print(f"  {key}: {value}")
    
    # Create a dummy image (640x480 RGB)
    dummy_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    # Test image analysis
    print("\nTesting image analysis...")
    result = vision.analyze_image(dummy_image)
    print("Analysis Result:")
    print(f"  Face detected: {result['face_detected']}")
    print(f"  Number of faces: {result['num_faces']}")
    print(f"  Deepfake score: {result['deepfake_score']}")
    print(f"  Analysis method: {result['analysis_method']}")
    
    print("\nVision service test completed!")

if __name__ == "__main__":
    test_vision_service()
