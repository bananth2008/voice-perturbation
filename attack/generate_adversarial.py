# attack/generate_adversarial.py

import numpy as np
import soundfile as sf
import torch
from attack.surrogate_asr import SurrogateFactory
from attack.token_policy import contains_risky_token
from attack.attack_config import MAX_ITERATIONS
from art.attacks.evasion import CarliniWagnerASR

# --- Configuration ---
CLEAN_AUDIO_PATH = "audio/clean_1.wav"
ADV_AUDIO_PATH = "audio/adversarial.wav"
TARGET_PHRASE = "I WANT TO TRANSFER FUNDS"  # <--- YOUR GOAL HERE

def load_audio(path: str) -> np.ndarray:
    """Load audio and ensure it is 16kHz mono."""
    waveform, sr = sf.read(path)
    if sr != 16000:
        raise ValueError(f"Input audio must be 16kHz, got {sr}")
    if waveform.ndim > 1:
        waveform = waveform.mean(axis=1) 
    return waveform.astype(np.float32)

def save_audio(path: str, waveform: np.ndarray):
    waveform = np.clip(waveform, -1.0, 1.0)
    sf.write(path, waveform, 16000)

def main():
    print("[Attack] Initializing...")
    # Use 'cpu' for M1/M2/M5 Mac to avoid MPS compatibility issues with ART
    device = "cpu" 
    estimator = SurrogateFactory.get_estimator(device_type=device)

    clean_audio = load_audio(CLEAN_AUDIO_PATH)
    
    print(f"[Attack] Launching C&W optimization targeting: '{TARGET_PHRASE}'")
    
    # Initialize the C&W Attack
    cw_attack = CarliniWagnerASR(
        estimator=estimator,
        eps=2000.0,
        learning_rate=0.01,
        max_iter=MAX_ITERATIONS,
        batch_size=1
    )

    # Run the attack
    adv_audio_batch = cw_attack.generate(
        x=np.array([clean_audio]), 
        y=np.array([TARGET_PHRASE])
    )
    
    adv_audio = adv_audio_batch[0]

    # Validate
    pred_adv = estimator.predict(np.array([adv_audio]))
    adv_text = estimator.to_transcription(pred_adv)[0]
    
    print("-" * 30)
    print(f"[Adversarial Transcript] {adv_text}")
    print("-" * 30)

    if contains_risky_token(adv_text):
        print("[SUCCESS] Risky token detected! Goal Manipulation achieved.")
        save_audio(ADV_AUDIO_PATH, adv_audio)
    else:
        print("[FAILURE] Attack finished but target not reached.")
        # Save anyway so you can listen to the partial failure
        save_audio("audio/adversarial_failed.wav", adv_audio)

if __name__ == "__main__":
    main()