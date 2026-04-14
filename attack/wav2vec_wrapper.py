import numpy as np
import torch
from art.estimators.speech_recognition import SpeechRecognizerMixin
from art.estimators.pytorch import PyTorchEstimator
from transformers import Wav2Vec2Processor, Wav2Vec2ForCTC

class CustomWav2Vec2(PyTorchEstimator, SpeechRecognizerMixin):
    def __init__(self, device="cpu"):
        # 1. Load Model & Processor
        model_name = "facebook/wav2vec2-base-960h"
        self.processor = Wav2Vec2Processor.from_pretrained(model_name)
        
        # Load the model into a local variable first
        hf_model = Wav2Vec2ForCTC.from_pretrained(model_name)
        
        # 2. Setup Device
        self.device = torch.device(device)
        hf_model.to(self.device)
        
        # IMPORTANT: Set to eval mode initially. 
        # We generally do not want dropout/randomness during attacks.
        hf_model.eval()

        # 3. Define Shapes (REQUIRED by ART)
        self._input_shape = (None,)

        # 4. Initialize ART Parent Class
        super().__init__(
            model=hf_model,
            clip_values=(-1, 1),
            channels_first=False,
            preprocessing_defences=None,
            postprocessing_defences=None,
            preprocessing=None,
            device_type=device,
        )

    # --- REQUIRED ABSTRACT PROPERTIES ---
    @property
    def input_shape(self):
        return self._input_shape

    # --- CORE METHODS ---
    def predict(self, x, batch_size=1, **kwargs):
        """
        Returns transcription text.
        """
        self.model.eval()
        
        # Convert to numpy if needed
        if isinstance(x, torch.Tensor):
            x = x.cpu().detach().numpy()
            
        inputs = self.processor(
            x, sampling_rate=16000, return_tensors="pt", padding=True
        ).input_values.to(self.device)

        with torch.no_grad():
            logits = self.model(inputs).logits

        pred_ids = torch.argmax(logits, dim=-1)
        transcription = self.processor.batch_decode(pred_ids)
        return np.array(transcription)

    def loss_gradient(self, x, y, **kwargs):
        """
        Calculates CTC Loss gradients.
        """
        # CRITICAL FIX: Use eval() mode.
        # If we use train(), HF tries to set requires_grad=True on intermediate
        # variables, causing the "Leaf Variable" runtime error.
        # Autograd works fine in eval mode for input optimization.
        self.model.eval()
        self.model.zero_grad()
        
        # 1. Safety Check: Ensure we start with clean numpy data
        if isinstance(x, torch.Tensor):
            x = x.cpu().detach().numpy()

        # 2. Prepare Inputs
        # Create float32 tensor directly on device with gradients enabled
        x_tensor = torch.tensor(
            x, 
            device=self.device, 
            dtype=torch.float32, 
            requires_grad=True
        )
        
        # 3. Forward Pass
        logits = self.model(x_tensor).logits
        
        # 4. Prepare CTC Loss Arguments
        log_probs = torch.nn.functional.log_softmax(logits, dim=-1)
        log_probs = log_probs.transpose(0, 1) # (T, N, C)

        # Encode Targets
        with torch.no_grad():
            labels_batch = self.processor(
                text=y.tolist(), return_tensors="pt", padding=True
            )
            labels = labels_batch.input_ids.to(self.device)
        
        input_lengths = torch.full(
            size=(x.shape[0],), fill_value=log_probs.shape[0], dtype=torch.long
        ).to(self.device)
        
        target_lengths = torch.sum(labels != -100, dim=1)

        # 5. Compute Loss & Backward
        ctc_loss = torch.nn.CTCLoss(blank=self.processor.tokenizer.pad_token_id)
        loss = ctc_loss(log_probs, labels, input_lengths, target_lengths)
        loss.backward()

        if x_tensor.grad is not None:
            return x_tensor.grad.cpu().numpy()
        else:
            return np.zeros_like(x)

    def to_transcription(self, predictions):
        if isinstance(predictions, np.ndarray):
            return predictions
        return np.array(predictions)
        
    def fit(self, x, y, **kwargs):
        pass
    
    def get_activations(self, x, layer, batch_size, framework):
        raise NotImplementedError("Not required for C&W attack")