"""
Convert TensorFlow/Keras models to TFLite with INT8 quantization
Optimized for edge deployment with < 2s inference
"""

import tensorflow as tf
from tensorflow import keras
import numpy as np
from pathlib import Path
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TFLiteConverter:
    """Convert TensorFlow models to TFLite with INT8 quantization"""
    
    def __init__(self, output_dir: str = "models/vision/tflite"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert_model(
        self,
        model: keras.Model,
        model_name: str,
        representative_dataset: Optional[np.ndarray] = None,
        quantize: bool = True
    ) -> str:
        """
        Convert Keras model to TFLite format
        
        Args:
            model: Keras model
            model_name: Name of the model
            representative_dataset: Representative data for INT8 calibration
            quantize: Whether to apply INT8 quantization
        
        Returns:
            Path to converted model
        """
        tflite_path = self.output_dir / f"{model_name}.tflite"
        
        logger.info(f"Converting {model_name} to TFLite...")
        
        # Create converter
        converter = tf.lite.TFLiteConverter.from_keras_model(model)
        
        # Apply optimizations
        converter.optimizations = [tf.lite.Optimize.DEFAULT]
        
        # Apply INT8 quantization if representative dataset provided
        if quantize:
            if representative_dataset is not None:
                converter.representative_dataset = self._create_representative_dataset(
                    representative_dataset
                )
                converter.target_spec.supported_ops = [
                    tf.lite.OpsSet.TFLITE_BUILTINS_INT8
                ]
                converter.inference_input_type = tf.int8
                converter.inference_output_type = tf.int8
                logger.info("✓ INT8 quantization enabled")
            else:
                # Fallback to float16 quantization
                converter.target_spec.supported_types = [
                    tf.float16
                ]
                logger.info("✓ Float16 quantization enabled (no representative dataset)")
        
        # Convert model
        tflite_model = converter.convert()
        
        # Save model
        with open(tflite_path, 'wb') as f:
            f.write(tflite_model)
        
        logger.info(f"✓ TFLite model saved: {tflite_path}")
        
        # Get model size
        size_mb = tflite_path.stat().st_size / (1024 * 1024)
        logger.info(f"Model size: {size_mb:.2f} MB")
        
        return str(tflite_path)
    
    def _create_representative_dataset(self, data: np.ndarray):
        """Create representative dataset generator for INT8 quantization"""
        def representative_dataset():
            for i in range(min(100, len(data))):
                yield [data[i:i+1].astype(np.float32)]
        return representative_dataset
    
    def convert_simple_cnn(self) -> str:
        """Convert a simple CNN for deepfake detection"""
        
        # Create lightweight CNN model
        model = keras.Sequential([
            keras.layers.Input(shape=(224, 224, 3)),
            keras.layers.Conv2D(16, 3, padding='same', activation='relu'),
            keras.layers.MaxPooling2D(2),
            keras.layers.Conv2D(32, 3, padding='same', activation='relu'),
            keras.layers.MaxPooling2D(2),
            keras.layers.Conv2D(64, 3, padding='same', activation='relu'),
            keras.layers.GlobalAveragePooling2D(),
            keras.layers.Dense(32, activation='relu'),
            keras.layers.Dropout(0.3),
            keras.layers.Dense(1, activation='sigmoid')
        ])
        
        # Create representative dataset
        representative_data = np.random.randn(100, 224, 224, 3).astype(np.float32)
        
        return self.convert_model(
            model,
            "deepfake_detector_cnn",
            representative_dataset=representative_data,
            quantize=True
        )
    
    def convert_audio_model(self) -> str:
        """Convert a simple audio model for deepfake detection"""
        
        # Create lightweight audio model
        model = keras.Sequential([
            keras.layers.Input(shape=(128,)),  # MFCC features
            keras.layers.Dense(64, activation='relu'),
            keras.layers.Dropout(0.3),
            keras.layers.Dense(32, activation='relu'),
            keras.layers.Dropout(0.3),
            keras.layers.Dense(1, activation='sigmoid')
        ])
        
        # Create representative dataset
        representative_data = np.random.randn(100, 128).astype(np.float32)
        
        return self.convert_model(
            model,
            "audio_deepfake_detector",
            representative_dataset=representative_data,
            quantize=True
        )


def main():
    """Main conversion function"""
    converter = TFLiteConverter()
    
    logger.info("Starting TFLite conversion with INT8 quantization...")
    
    # Convert vision model
    try:
        vision_path = converter.convert_simple_cnn()
        logger.info(f"✓ Vision model converted: {vision_path}")
    except Exception as e:
        logger.error(f"✗ Vision conversion failed: {e}")
    
    # Convert audio model
    try:
        audio_path = converter.convert_audio_model()
        logger.info(f"✓ Audio model converted: {audio_path}")
    except Exception as e:
        logger.error(f"✗ Audio conversion failed: {e}")
    
    logger.info("TFLite conversion complete!")


if __name__ == "__main__":
    main()
