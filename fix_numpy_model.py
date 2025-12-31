#!/usr/bin/env python3
"""
Utility script to fix NumPy version mismatch in saved models
Re-saves models with current NumPy version for compatibility
"""

import pickle
import joblib
import sys
from pathlib import Path

def fix_model(input_path, output_path=None, use_joblib=True):
    """
    Fix NumPy version mismatch by re-saving model
    
    Args:
        input_path: Path to original model file
        output_path: Path to save fixed model (optional)
        use_joblib: If True, save as .joblib (better compatibility)
    """
    input_path = Path(input_path)
    
    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}")
        return False
    
    # Determine output path
    if output_path is None:
        if use_joblib:
            output_path = input_path.with_suffix('.joblib')
        else:
            output_path = input_path.with_stem(input_path.stem + '_fixed')
    else:
        output_path = Path(output_path)
    
    print(f"[INFO] Loading model from: {input_path}")
    print(f"[INFO] Will save to: {output_path}")
    
    try:
        # Try to load with various strategies
        model = None
        
        # Strategy 1: Standard pickle
        if input_path.suffix == '.pkl':
            import io
            model = None
            last_error = None
            
            # Read file once
            with open(input_path, 'rb') as f:
                data = f.read()
            
            # Try standard pickle
            try:
                f2 = io.BytesIO(data)
                model = pickle.load(f2)
                print("[OK] Loaded with standard pickle")
            except Exception as e:
                last_error = e
                print(f"[WARNING] Standard load failed: {e}")
                
                # Try with Unpickler and latin1 encoding
                try:
                    f2 = io.BytesIO(data)
                    unpickler = pickle.Unpickler(f2)
                    unpickler.encoding = 'latin1'
                    model = unpickler.load()
                    print("[OK] Loaded with Unpickler (latin1)")
                except Exception as e2:
                    print(f"[WARNING] Unpickler latin1 failed: {e2}")
                    
                    # Try with fix_imports
                    try:
                        f2 = io.BytesIO(data)
                        unpickler = pickle.Unpickler(f2)
                        unpickler.encoding = 'latin1'
                        unpickler.fix_imports = True
                        model = unpickler.load()
                        print("[OK] Loaded with fix_imports")
                    except Exception as e3:
                        print(f"[WARNING] fix_imports failed: {e3}")
                        
                        # Try cloudpickle
                        try:
                            import cloudpickle
                            f2 = io.BytesIO(data)
                            model = cloudpickle.load(f2)
                            print("[OK] Loaded with cloudpickle")
                        except ImportError:
                            print("[INFO] cloudpickle not available, trying joblib...")
                            # Try joblib as fallback
                            try:
                                model = joblib.load(input_path)
                                print("[OK] Loaded with joblib (file was pickle but joblib-compatible)")
                            except:
                                raise Exception(f"All loading methods failed. Last error: {e3}")
                        except Exception as e4:
                            # Last resort: joblib
                            try:
                                model = joblib.load(input_path)
                                print("[OK] Loaded with joblib (last resort)")
                            except:
                                raise Exception(f"All loading methods failed. Last error: {e4}")
            
            if model is None:
                raise Exception(f"Failed to load model. Last error: {last_error}")
        
        # Strategy 2: Joblib
        elif input_path.suffix == '.joblib':
            try:
                model = joblib.load(input_path)
                print("[OK] Loaded with joblib")
            except Exception as e:
                raise Exception(f"Joblib load failed: {e}")
        
        else:
            raise ValueError(f"Unsupported file format: {input_path.suffix}")
        
        # Validate model
        if not hasattr(model, 'predict'):
            raise ValueError("Model does not have predict() method")
        
        print("[OK] Model validated")
        
        # Save with current NumPy version
        if use_joblib:
            print(f"[INFO] Saving as .joblib (better compatibility)...")
            joblib.dump(model, output_path)
        else:
            print(f"[INFO] Saving as .pkl with current NumPy...")
            with open(output_path, 'wb') as f:
                pickle.dump(model, f, protocol=4)
        
        print(f"[SUCCESS] Model saved to: {output_path}")
        print(f"[INFO] File size: {output_path.stat().st_size / 1024:.1f} KB")
        print(f"\n[OK] You can now upload: {output_path.name}")
        
        return True
        
    except Exception as e:
        print(f"[ERROR] Failed to fix model: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python fix_numpy_model.py <model_file> [output_file]")
        print("\nExample:")
        print("  python fix_numpy_model.py my_model.pkl")
        print("  python fix_numpy_model.py my_model.pkl fixed_model.joblib")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    success = fix_model(input_file, output_file)
    sys.exit(0 if success else 1)

