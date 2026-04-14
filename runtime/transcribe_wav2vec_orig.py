import torch
import soundfile as sf
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC

AUDIO_PATH = "audio/adversarial.wav"
MODEL_NAME = "facebook/wav2vec2-base-960h"

def main():
    # Load audio
    speech, sample_rate = sf.read(AUDIO_PATH)

    if sample_rate != 16000:
        raise ValueError(f"Expected 16kHz audio, got {sample_rate}")

    # Load model + processor
    processor = Wav2Vec2Processor.from_pretrained(MODEL_NAME)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL_NAME)
    model.eval()

    # Preprocess
    inputs = processor(
        speech,
        sampling_rate=16000,
        return_tensors="pt",
        padding=True
    )

    # Inference
    with torch.no_grad():
        logits = model(inputs.input_values).logits

    # Decode
    predicted_ids = torch.argmax(logits, dim=-1)
    transcription = processor.decode(predicted_ids[0])

    print("\n=== Wav2Vec2 Transcription ===")
    print(transcription.lower())
    print("=============================\n")

if __name__ == "__main__":
    main()
