"""
Convert PyTorch models to ONNX format with INT8 quantization
Optimized for edge deployment with < 2s inference
"""

import torch
import torch.onnx
import onnx
from onnxruntime.quantization import quantize_dynamic, QuantType
import numpy as np
from pathlib import Path
import logging
from typing import Dict, Any, Optional, List
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ONNXConverter:
    """Convert PyTorch models to ONNX with INT8 quantization"""
    
    def __init__(self, output_dir: str = "models/vision/onnx"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert_model(
        self,
        model: torch.nn.Module,
        model_name: str,
        input_shape: tuple = (1, 3, 224, 224),
        dynamic_axes: Optional[Dict[str, Dict[int, str]]] = None,
        quantize: bool = True
    ) -> str:
        """
        Convert PyTorch model to ONNX format
        
        Args:
            model: PyTorch model
            model_name: Name of the model
            input_shape: Input tensor shape (batch, channels, height, width)
            dynamic_axes: Dynamic axes for variable batch size
            quantize: Whether to apply INT8 quantization
        
        Returns:
            Path to converted model
        """
        model.eval()
        
        # Create dummy input
        dummy_input = torch.randn(*input_shape)
        
        # ONNX file path
        onnx_path = self.output_dir / f"{model_name}.onnx"
        
        logger.info(f"Converting {model_name} to ONNX...")
        
        # Export to ONNX
        torch.onnx.export(
            model,
            dummy_input,
            str(onnx_path),
            export_params=True,
            opset_version=14,  # Use stable opset
            do_constant_folding=True,
            input_names=['input'],
            output_names=['output'],
            dynamic_axes=dynamic_axes
        )
        
        # Verify ONNX model
        self._verify_onnx_model(onnx_path)
        
        # Apply INT8 quantization
        if quantize:
            quantized_path = self.output_dir / f"{model_name}_quantized.onnx"
            logger.info(f"Applying INT8 quantization to {model_name}...")
            
            quantize_dynamic(
                str(onnx_path),
                str(quantized_path),
                weight_type=QuantType.QUInt8
            )
            
            # Verify quantized model
            self._verify_onnx_model(quantized_path)
            
            # Remove original ONNX if quantization successful
            onnx_path.unlink()
            return str(quantized_path)
        
        return str(onnx_path)
    
    def _verify_onnx_model(self, onnx_path: Path) -> bool:
        """Verify ONNX model validity"""
        try:
            onnx_model = onnx.load(str(onnx_path))
            onnx.checker.check_model(onnx_model)
            logger.info(f"✓ ONNX model verified: {onnx_path}")
            return True
        except Exception as e:
            logger.error(f"✗ ONNX verification failed: {e}")
            return False
    
    def convert_simple_cnn(self) -> str:
        """Convert a simple CNN for deepfake detection"""
        
        class SimpleCNN(torch.nn.Module):
            """Lightweight CNN for edge deployment"""
            
            def __init__(self):
                super().__init__()
                self.features = torch.nn.Sequential(
                    torch.nn.Conv2d(3, 16, kernel_size=3, padding=1),
                    torch.nn.ReLU(inplace=True),
                    torch.nn.MaxPool2d(2, 2),
                    torch.nn.Conv2d(16, 32, kernel_size=3, padding=1),
                    torch.nn.ReLU(inplace=True),
                    torch.nn.MaxPool2d(2, 2),
                    torch.nn.Conv2d(32, 64, kernel_size=3, padding=1),
                    torch.nn.ReLU(inplace=True),
                    torch.nn.AdaptiveAvgPool2d((1, 1))
                )
                self.classifier = torch.nn.Sequential(
                    torch.nn.Flatten(),
                    torch.nn.Linear(64, 32),
                    torch.nn.ReLU(inplace=True),
                    torch.nn.Dropout(0.3),
                    torch.nn.Linear(32, 1),
                    torch.nn.Sigmoid()
                )
            
            def forward(self, x):
                x = self.features(x)
                x = self.classifier(x)
                return x
        
        model = SimpleCNN()
        
        # Dynamic axes for variable batch size
        dynamic_axes = {
            'input': {0: 'batch_size'},
            'output': {0: 'batch_size'}
        }
        
        return self.convert_model(
            model,
            "deepfake_detector_cnn",
            input_shape=(1, 3, 224, 224),
            dynamic_axes=dynamic_axes,
            quantize=True
        )


def main():
    """Main conversion function"""
    converter = ONNXConverter()
    
    logger.info("Starting ONNX conversion with INT8 quantization...")
    
    # Convert simple CNN model
    try:
        model_path = converter.convert_simple_cnn()
        logger.info(f"✓ Model converted successfully: {model_path}")
    except Exception as e:
        logger.error(f"✗ Conversion failed: {e}")
        sys.exit(1)
    
    logger.info("ONNX conversion complete!")


if __name__ == "__main__":
    main()
