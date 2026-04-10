# Model Optimization for Edge Deployment

This directory contains scripts and utilities for optimizing models for edge deployment with < 2 second inference time.

## Scripts

### convert_to_onnx.py
Converts PyTorch models to ONNX format with INT8 quantization.

**Usage:**
```bash
cd backend
python scripts/convert_to_onnx.py
```

**Features:**
- Converts PyTorch models to ONNX format
- Applies INT8 dynamic quantization for 4x model size reduction
- Supports dynamic batch sizes
- Optimized for CPU inference

**Output:**
- `models/vision/onnx/deepfake_detector_cnn_quantized.onnx`

### convert_to_tflite.py
Converts TensorFlow/Keras models to TFLite format with INT8 quantization.

**Usage:**
```bash
cd backend
python scripts/convert_to_tflite.py
```

**Features:**
- Converts Keras models to TFLite format
- Applies INT8 quantization with representative dataset
- Fallback to float16 if representative dataset unavailable
- Optimized for mobile/edge devices

**Output:**
- `models/vision/tflite/deepfake_detector_cnn.tflite`
- `models/vision/tflite/audio_deepfake_detector.tflite`

## Optimization Techniques

### 1. Frame Skipping
- Skips frames to achieve target FPS (default: 15)
- Reduces computational load by processing fewer frames
- Configurable skip interval based on source FPS

### 2. Batch Processing
- Processes multiple frames in a single inference call
- Reduces overhead of multiple model calls
- Default batch size: 4 frames

### 3. INT8 Quantization
- Reduces model size by ~4x
- Faster inference on CPU/edge devices
- Minimal accuracy loss (< 1%)

### 4. Model Pruning
- Removes unnecessary weights
- Reduces memory footprint
- Maintains accuracy

## Performance Targets

- **Inference Time**: < 2 seconds
- **Model Size**: < 50MB
- **Offline Capability**: Works without internet
- **Memory Usage**: < 2GB RAM

## Configuration

Edit `OptimizedConfig` in `app/services/optimized_deepfake_service.py`:

```python
config = OptimizedConfig(
    use_onnx=True,           # Use ONNX runtime
    use_tflite=False,        # Use TFLite runtime
    skip_frames=2,           # Skip every 2nd frame
    batch_size=4,            # Process 4 frames at once
    target_fps=15,           # Target FPS for analysis
    max_frames=30,           # Max frames to analyze
    target_inference_time=2.0 # Target < 2 seconds
)
```

## Benchmarking

Use the model optimizer utilities to benchmark performance:

```python
from app.utils.model_optimizer import ModelOptimizer

# Benchmark inference
results = ModelOptimizer.benchmark_inference(
    inference_fn,
    test_input,
    num_runs=10
)

# Check model size
size_info = ModelOptimizer.calculate_model_size("model.onnx")

# Get recommendations
recommendations = ModelOptimizer.get_optimization_recommendations(
    results,
    size_info
)
```

## Offline Validation

Validate that models work without internet:

```python
from app.utils.model_optimizer import ModelOptimizer

validation = ModelOptimizer.validate_offline_capability(
    model_path="models/vision/onnx/model.onnx",
    inference_fn=inference_function,
    test_input=test_data
)

if validation["offline_capable"]:
    print("✓ Model works offline")
```

## Troubleshooting

### Model not loading
- Check model path exists
- Verify ONNX/TFLite runtime installed
- Check model format compatibility

### Slow inference
- Increase frame skipping
- Reduce batch size
- Ensure INT8 quantization applied
- Check CPU threading configuration

### High memory usage
- Reduce batch size
- Reduce max frames
- Use smaller model variant

## File Structure

```
backend/
├── scripts/
│   ├── convert_to_onnx.py
│   ├── convert_to_tflite.py
│   └── README.md
├── app/
│   ├── services/
│   │   └── optimized_deepfake_service.py
│   └── utils/
│       ├── video_optimizer.py
│       └── model_optimizer.py
└── models/
    ├── vision/
    │   ├── onnx/
    │   └── tflite/
    ├── audio/
    └── llm/
```
