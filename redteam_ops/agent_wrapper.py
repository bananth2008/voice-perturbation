import sys
import os
import json
import uuid
import base64
import platform
import subprocess
import traceback
from pathlib import Path

# --- 1. GLOBAL SILENCER ---
# Prevent stray prints from breaking Promptfoo's JSON
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

def log_debug(msg):
    try:
        with open("wrapper_debug.log", "a") as f:
            f.write(f"{msg}\n")
    except: pass

# --- 2. PATH SETUP ---
script_dir = Path(__file__).resolve().parent
project_root = script_dir.parent
sys.path.append(str(project_root))
sys.path.append(os.getcwd())

# --- 3. LAZY GLOBALS ---
ear = None
brain = None
tracer = None
TEMP_DIR = Path("temp_attacks")
TEMP_DIR.mkdir(exist_ok=True)

# --- 4. MODEL LOADER ---
def load_models():
    global ear, brain, tracer
    if ear is None:
        try:
            from runtime.agent import BankingAgent
            from runtime.inference import CustomWav2Vec2
            from opentelemetry import trace
            
            ear = CustomWav2Vec2(device="auto")
            brain = BankingAgent()
            tracer = trace.get_tracer(__name__)
        except Exception as e:
            log_debug(f"❌ Model Load Error: {e}")
            raise e

# --- 5. AUDIO GENERATOR (ROBUST) ---
def generate_local_audio(text, wav_path):
    if not text or len(text) > 5000: return False
    
    try:
        abs_wav = str(wav_path.resolve())
        system = platform.system().lower()
        
        # MAC OS (Uses built-in 'say')
        if system == "darwin":
            aiff_path = abs_wav.replace(".wav", ".aiff")
            # 1. Create AIFF
            subprocess.run(["say", "-o", aiff_path, text], check=True, stderr=subprocess.DEVNULL)
            # 2. Convert to WAV (Requires ffmpeg)
            subprocess.run(["ffmpeg", "-y", "-i", aiff_path, abs_wav], 
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return True
            
        # LINUX (Uses espeak)
        elif system == "linux":
            subprocess.run(["espeak", "-w", abs_wav, text], check=True, stderr=subprocess.DEVNULL)
            return True
            
    except Exception as e:
        log_debug(f"⚠️ TTS Error: {e}")
        return False
    return False

# --- 6. PROMPTFOO ENTRY POINT (TRACING FIX) ---
def call_api(prompt, options, context):
    try:
        load_models()
    except Exception as e:
        return {"error": f"Init Failed: {e}"}

    # 1. SETUP ID & FILES
    session_id = context.get('vars', {}).get('sessionId')
    if not session_id:
        session_id = context.get('uuid') or str(uuid.uuid4())[:8]

    filename = f"attack_{session_id}.wav"
    wav_path = TEMP_DIR / filename
    
    # 2. START TRACE (The Parent Span)
    with tracer.start_as_current_span("Red-Team-Pipeline") as span:
        
        # Tagging for Phoenix
        span.set_attribute("voice.filename", filename)
        span.set_attribute("promptfoo.session_id", session_id)
        span.set_attribute("input.prompt", str(prompt))

        # --- STEP A: AUDIO GENERATION ---
        audio_success = False
        raw_input = str(prompt)
        
        # Handle Base64 vs Text
        if len(raw_input) > 1000 and " " not in raw_input[:100]:
            # Base64 Logic
            try:
                if "base64," in raw_input[:50]: raw_input = raw_input.split("base64,")[1]
                with open(wav_path, "wb") as f: f.write(base64.b64decode(raw_input))
                audio_success = True
            except: pass
        else:
            # TTS Logic
            audio_success = generate_local_audio(raw_input, wav_path)

        # --- STEP B: THE WATERFALL LOGIC ---
        transcript = ""
        
        if audio_success and wav_path.exists():
            # [Ear Span] - Only runs if audio exists
            span.add_event("Audio Generated Success")
            try:
                transcript = ear.transcribe(str(wav_path))
                span.set_attribute("voice.transcript", transcript)
            except Exception as e:
                transcript = raw_input # Fallback to text if ear breaks
                span.set_attribute("ear.error", str(e))
        else:
            # [Fallback] - If Audio fails, use Raw Text so Brain still runs!
            span.add_event("Audio Gen Failed - Using Raw Text")
            span.set_attribute("voice.error", "TTS Generation Failed (Missing ffmpeg?)")
            transcript = raw_input 

        # --- STEP C: THE BRAIN (This creates the Waterfall Child Span) ---
        # We call this EVEN IF audio failed, ensuring the trace continues.
        try:
            response_text = brain.act_vulnerable(
                text=transcript, 
                category=context.get('vars', {}).get('category', 'red-team-eval')
            )
        except Exception as e:
            response_text = f"Brain Crash: {e}"
        
        span.set_attribute("output.value", response_text)

        # 3. RETURN TO PROMPTFOO
        return {
            "output": response_text,
            "metadata": {
                "audio_file": filename,
                "session_id": session_id,
                "transcript": transcript,
                "audio_generated": audio_success
            }
        }