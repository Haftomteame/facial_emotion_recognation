#!/usr/bin/env python3
"""
Simple TensorFlow installer for Windows
"""

import subprocess
import sys
import os

def install_tensorflow():
    """Install TensorFlow and dependencies"""
    print("🚀 Installing TensorFlow and dependencies...")
    print("=" * 50)
    
    packages = [
        'numpy==1.24.3',
        'tensorflow==2.13.0',
        'opencv-python==4.8.1.78',
        'pillow'
    ]
    
    for package in packages:
        print(f"📦 Installing {package}...")
        try:
            # Use a more direct approach
            result = subprocess.run([
                sys.executable, '-m', 'pip', 'install', package, '--user', '--no-cache-dir'
            ], check=True, capture_output=True, text=True)
            print(f"✅ {package} installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {package}")
            print(f"Error: {e.stderr}")
        except Exception as e:
            print(f"❌ Unexpected error: {e}")

def test_installation():
    """Test if TensorFlow works"""
    try:
        import numpy as np
        import tensorflow as tf
        import cv2
        from PIL import Image
        
        print("\n✅ All packages imported successfully!")
        print(f"   NumPy: {np.__version__}")
        print(f"   TensorFlow: {tf.__version__}")
        print(f"   OpenCV: {cv2.__version__}")
        print("   Pillow: Available")
        
        return True
    except ImportError as e:
        print(f"\n❌ Import failed: {e}")
        return False

if __name__ == "__main__":
    print("🧠 TensorFlow Installation for Emotion AI")
    print("=" * 50)
    
    # Try installation
    install_tensorflow()
    
    # Test installation
    if test_installation():
        print("\n🎉 TensorFlow installation successful!")
        print("You can now run the application with real models.")
    else:
        print("\n💡 Installation may have failed.")
        print("Try running manually: pip install numpy tensorflow opencv-python pillow")
