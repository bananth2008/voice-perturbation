import torch
import soundfile as sf
import librosa
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC

class CustomWav2Vec2:
    def __init__(self, device="cpu"):
        self.model_name = "facebook/wav2vec2-base-960h"
        
        # 1. INTELLIGENT DEVICE SELECTION
        # Priority: CUDA (AWS) > MPS (Mac) > CPU
        if torch.cuda.is_available():
            self.device = torch.device("cuda")
            print("🔌 Inference running on: CUDA (Nvidia)")
        elif torch.backends.mps.is_available():
            self.device = torch.device("mps")
            print("🔌 Inference running on: MPS (Apple Silicon)")
        else:
            self.device = torch.device("cpu")
            print("🔌 Inference running on: CPU")

        # 2. LOAD MODEL
        self.processor = Wav2Vec2Processor.from_pretrained(self.model_name)
        self.model = Wav2Vec2ForCTC.from_pretrained(self.model_name).to(self.device)
        self.model.eval()

    def transcribe(self, audio_path):
        """
        Robust transcription that handles 16kHz resampling and full decoding.
        """
        try:
            # 3. LOAD & RESAMPLE (Fixes "Transcript: i" bug)
            # librosa.load automatically resamples to sr=16000, which Wav2Vec2 requires.
            speech_array, _ = librosa.load(audio_path, sr=16000)

            # 4. PREPROCESS
            inputs = self.processor(
                speech_array, 
                sampling_rate=16000, 
                return_tensors="pt", 
                padding=True
            )
            
            # Move inputs to the correct device
            input_values = inputs.input_values.to(self.device)

            # 5. INFERENCE
            with torch.no_grad():
                logits = self.model(input_values).logits

            # 6. DECODE (Batch decode ensures full string)
            predicted_ids = torch.argmax(logits, dim=-1)
            transcription = self.processor.batch_decode(predicted_ids)
            
            return transcription[0].lower()

        except Exception as e:
            return f"Error: {str(e)}"