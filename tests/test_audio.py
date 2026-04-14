import subprocess
import platform
from pathlib import Path

def smoke_test():
    test_path = Path("temp_attacks/smoke_test.wav")
    test_path.parent.mkdir(exist_ok=True)
    text = "Testing audio generation"
    system = platform.system().lower()

    print(f"--- Environment: {system.upper()} ---")
    
    try:
        if system == "darwin":
            print("Checking for 'ffmpeg'...")
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
            
            temp_aiff = test_path.with_suffix(".aiff")
            print(f"Step 1: Running 'say' to {temp_aiff}")
            subprocess.run(["say", "-o", str(temp_aiff.resolve()), text], check=True)
            
            print(f"Step 2: Converting to {test_path}")
            subprocess.run(["ffmpeg", "-y", "-i", str(temp_aiff.resolve()), str(test_path.resolve())], check=True)
            temp_aiff.unlink()
            
        elif system == "linux":
            print("Step 1: Running 'espeak'")
            subprocess.run(["espeak", "-w", str(test_path.resolve()), text], check=True)

        if test_path.exists():
            print(f"✅ SUCCESS! File created at: {test_path.resolve()}")
        else:
            print("❌ FAIL: File was not created.")
            
    except Exception as e:
        print(f"❌ ERROR: {e}")

if __name__ == "__main__":
    smoke_test()