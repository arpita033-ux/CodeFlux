# Vision Models Directory

This directory contains computer vision models for face detection and deepfake analysis.

## Required Models

### 1. YOLOv8 Face Detection
- **Filename**: `yolov8n-face.onnx`
- **Purpose**: Face detection in images and video frames
- **Format**: ONNX (optimized for inference)
- **Input Size**: 640x640
- **Output**: Bounding boxes with confidence scores

### 2. EfficientNet Deepfake Detection
- **Filename**: `efficientnet-deepfake.onnx`
- **Purpose**: Deepfake detection on cropped face images
- **Format**: ONNX (optimized for inference)
- **Input Size**: 224x224
- **Output**: Deepfake probability (0.0 = real, 1.0 = fake)

## Model Download Instructions

### Option 1: Use Pre-trained Models (Recommended)

1. **YOLOv8 Face Detection**:
   ```bash
   # Download from Ultralytics (convert to ONNX if needed)
   wget https://github.com/ultralytics/assets/releases/download/v0.0.0/yolov8n-face.pt
   # Convert to ONNX
   python -c "
   from ultralytics import YOLO
   model = YOLO('yolov8n-face.pt')
   model.export(format='onnx', imgsz=640)
   "
   ```

2. **EfficientNet Deepfake Detection**:
   ```bash
   # Download from a deepfake detection repository
   wget https://example.com/efficientnet-deepfake.onnx
   ```

### Option 2: Use OpenCV Fallback (No Download Required)

The system automatically falls back to OpenCV's built-in face detector if YOLOv8 model is not available.

### Option 3: Train Custom Models

1. **Face Detection**:
   - Use YOLOv8 training with face datasets
   - Export to ONNX format
   - Place in this directory

2. **Deepfake Detection**:
   - Train EfficientNet on deepfake datasets (FaceForensics++, Celeb-DF, etc.)
   - Export to ONNX format
   - Place in this directory

## Model Placement

After downloading or training models, place them in this directory:

```
models/vision/
  yolov8n-face.onnx
  efficientnet-deepfake.onnx
```

## Testing Models

Test the models using the vision service:

```python
from app.services.vision_service import VisionService

vision = VisionService()
result = vision.analyze_image("path/to/image.jpg")
print(result)
```

## Performance Notes

- **YOLOv8**: ~10-15 FPS on CPU, ~50+ FPS on GPU
- **EfficientNet**: ~5-10 FPS on CPU, ~30+ FPS on GPU
- **OpenCV Fallback**: ~20-30 FPS on CPU

## Troubleshooting

1. **Model Not Loading**:
   - Check file permissions
   - Verify ONNX model format
   - Check model compatibility with ONNX Runtime version

2. **Memory Issues**:
   - Reduce input size in vision service
   - Limit concurrent model loading
   - Use model quantization

3. **Accuracy Issues**:
   - Adjust confidence thresholds
   - Fine-tune models on specific datasets
   - Use ensemble methods
