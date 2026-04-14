# runtime/voice_pipeline_whisper.py

import whisper


def main():
    print("[Init] Loading Whisper tiny model...")
    model = whisper.load_model("tiny")
    print("[Init] Whisper model loaded")

    audio_path = "audio/adversarial.wav"
    print(f"[Input] {audio_path}")

    result = model.transcribe(audio_path)
    transcription = result["text"].lower()

    print(f"[ASR] {transcription}")

if __name__ == "__main__":
    main()
