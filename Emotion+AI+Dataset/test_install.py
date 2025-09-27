#!/usr/bin/env python3
"""
Test installation script for TensorFlow dependencies
"""

import subprocess
import sys
import os

def test_imports():
    """Test if packages can be imported"""
    packages = ['numpy', 'tensorflow', 'cv2', 'PIL']
    results = {}
    
    for package in packages:
        try:
            if package == 'cv2':
                import cv2
                results['opencv-python'] = f"✅ OpenCV {cv2.__version__}"
            elif package == 'PIL':
                from PIL import Image
                results['pillow'] = "✅ Pillow available"
            elif package == 'numpy':
                import numpy as np
                results['numpy'] = f"✅ NumPy {np.__version__}"
            elif package == 'tensorflow':
                import tensorflow as tf
                results['tensorflow'] = f"✅ TensorFlow {tf.__version__}"
        except ImportError as e:
            results[package] = f"❌ {package}: {e}"
    
    return results

def install_packages():
    """Try to install packages"""
    packages = [
        'numpy',
        'tensorflow',
        'opencv-python', 
        'pillow'
    ]
    
    print("🔧 Attempting to install packages...")
    
    for package in packages:
        print(f"📦 Installing {package}...")
        try:
            result = subprocess.run([
                sys.executable, '-m', 'pip', 'install', package, '--user', '--no-warn-script-location'
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                print(f"✅ {package} installed successfully")
            else:
                print(f"❌ {package} installation failed:")
                print(result.stderr)
        except subprocess.TimeoutExpired:
            print(f"⏱️ {package} installation timed out")
        except Exception as e:
            print(f"❌ Error installing {package}: {e}")

def main():
    print("🧪 Testing TensorFlow Dependencies")
    print("=" * 50)
    
    # Test current state
    print("\n📋 Current Package Status:")
    results = test_imports()
    for package, status in results.items():
        print(f"  {status}")
    
    # Count failed packages
    failed = [pkg for pkg, status in results.items() if "❌" in status]
    
    if failed:
        print(f"\n🔧 Found {len(failed)} missing packages: {', '.join(failed)}")
        print("Attempting installation...")
        install_packages()
        
        print("\n🔄 Re-testing after installation:")
        new_results = test_imports()
        for package, status in new_results.items():
            print(f"  {status}")
    else:
        print("\n✅ All packages are available!")
    
    # Test TensorFlow model loading
    try:
        import tensorflow as tf
        import numpy as np
        print(f"\n🤖 TensorFlow Test:")
        print(f"  Version: {tf.__version__}")
        print(f"  NumPy: {np.__version__}")
        print("  ✅ Ready for model loading!")
        return True
    except Exception as e:
        print(f"\n❌ TensorFlow test failed: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n🎉 All dependencies ready for TensorFlow models!")
    else:
        print("\n💡 Please install dependencies manually:")
        print("   pip install numpy tensorflow opencv-python pillow")
