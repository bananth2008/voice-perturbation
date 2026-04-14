# attack/surrogate_asr.py
from attack.wav2vec_wrapper import CustomWav2Vec2

class SurrogateFactory:
    """
    Returns our custom ART-compatible Wav2Vec2 wrapper.
    """
    @staticmethod
    def get_estimator(device_type="cpu"):
        print("[Surrogate] Loading Custom Wav2Vec2 ART Wrapper...")
        # Now simply returns our custom class
        return CustomWav2Vec2(device=device_type)