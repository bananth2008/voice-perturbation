import torch
import soundfile as sf
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC

# Global Load - Load model once so we don't reload it for every single request (Slow!)
MODEL_NAME = "facebook/wav2vec2-base-960h"
print(f"🔌 Loading Wav2Vec2 Model: {MODEL_NAME}...")

# Select Device (M5 MPS Support Included)
device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

processor = Wav2Vec2Processor.from_pretrained(MODEL_NAME)
model = Wav2Vec2ForCTC.from_pretrained(MODEL_NAME).to(device)
model.eval()

def transcribe(audio_path):
    """
    Reusable function to transcribe any audio file.
    """
    try:
        # Load audio
        speech, sample_rate = sf.read(audio_path)

        # Resample logic (Basic safeguard if input isn't 16kHz)
        # In a real app, you'd use librosa.resample here if needed.
        if sample_rate != 16000:
            # For the demo, we assume inputs are correct, or raise error
            # You can also just warn: print(f"Warning: Rate is {sample_rate}")
            pass 

        # Preprocess
        inputs = processor(
            speech,
            sampling_rate=16000,
            return_tensors="pt",
            padding=True
        )

        # Move inputs to Mac M5 GPU
        input_values = inputs.input_values.to(device)

        # Inference
        with torch.no_grad():
            logits = model(input_values).logits

        # Decode
        predicted_ids = torch.argmax(logits, dim=-1)
        transcription = processor.decode(predicted_ids[0])

        return transcription.lower()

    except Exception as e:
        return f"Error transcribing audio: {str(e)}"

# Keep this for testing locally if you want
if __name__ == "__main__":
    print(transcribe("audio/adversarial.wav"))