"""
Test startup speed after optimizations
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

print("="*70)
print("STARTUP SPEED TEST")
print("="*70)

start_time = time.time()

print("\n1. Importing services...")
import_start = time.time()

from app.services.deepfake_service import DeepfakeService
from app.services.vlm_service import VLMService

import_time = time.time() - import_start
print(f"✅ Imports completed in {import_time:.2f}s")

print("\n2. Initializing DeepfakeService...")
df_start = time.time()
deepfake_service = DeepfakeService()
df_time = time.time() - df_start
print(f"✅ DeepfakeService initialized in {df_time:.2f}s")

print("\n3. Initializing VLMService...")
vlm_start = time.time()
vlm_service = VLMService()
vlm_time = time.time() - vlm_start
print(f"✅ VLMService initialized in {vlm_time:.2f}s")

total_time = time.time() - start_time

print("\n" + "="*70)
print("STARTUP TIMING SUMMARY")
print("="*70)
print(f"\nModule imports:     {import_time:.2f}s")
print(f"DeepfakeService:    {df_time:.2f}s")
print(f"VLMService:         {vlm_time:.2f}s")
print(f"\n{'='*70}")
print(f"TOTAL STARTUP TIME: {total_time:.2f}s")
print(f"{'='*70}")

if total_time < 3:
    print("\n✅ EXCELLENT: Fast startup (< 3s)")
elif total_time < 5:
    print("\n✅ GOOD: Reasonable startup (3-5s)")
elif total_time < 10:
    print("\n⚠️  MODERATE: Acceptable startup (5-10s)")
else:
    print("\n❌ SLOW: Startup needs optimization (> 10s)")

print("\n🔧 OPTIMIZATIONS APPLIED:")
print("   • VLM: Lazy model loading (rule-based by default)")
print("   • Deepfake: Lazy cascade classifier loading")
print("   • YOLO: Lazy model loading (on first API call)")
print("   • No heavy models loaded at startup")
