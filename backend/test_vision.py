"""
Test script for vision service
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), 'app'))

from app.services.vision_service import VisionService
import numpy as np
import cv2

def test_vision_service():
    """Test the vision service with a dummy image"""
    print("Testing Vision Service...")
    
    # Initialize vision service
    vision_service = VisionService()
    
    # Get model info
    model_info = vision_service.get_model_info()
    print("Model Info:")
    for key, value in model_info.items():
        print(f"  {key}: {value}")
    
    # Create a dummy image (640x480 RGB)
    dummy_image = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    # Test image analysis
    print("\nTesting image analysis...")
    result = vision_service.analyze_image(dummy_image)
    print("Analysis Result:")
    for key, value in result.items():
        print(f"  {key}: {value}")
    
    print("\nVision service test completed!")

if __name__ == "__main__":
    test_vision_service()
