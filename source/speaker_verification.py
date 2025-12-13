import torch
import os
import librosa # Dùng thư viện này để xử lý âm thanh mạnh mẽ hơn
import numpy as np
from speechbrain.inference.speaker import EncoderClassifier

class SpeakerAuth:
    def __init__(self, threshold=0.5):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        model_dir = os.path.join(current_dir, "models", "ecapa")
        print(f"📂 Loading Model Path: {model_dir}")

        # 2. Config load model
        try:
            self.classifier = EncoderClassifier.from_hparams(
                source=model_dir, 
                savedir=model_dir,
                run_opts={"device": "cpu"}
            )
        except OSError:
            print("⚠️ Load Local thất bại, fallback về Online...")
            self.classifier = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb", 
                savedir=model_dir,
                run_opts={"device": "cpu"}
            )

        self.threshold = threshold
        self.enrolled_emb = None 

    def _get_embedding(self, audio_path):
        try:
            signal_np, fs = librosa.load(audio_path, sr=16000, mono=True)
        except Exception as e:
            # Nếu librosa vẫn lỗi, in ra để debug (thường do thiếu FFmpeg trên Windows)
            print(f"❌ Librosa Load Error: {e}")
            raise e

        signal = torch.from_numpy(signal_np).float()
        signal = signal.unsqueeze(0)
            
        return self.classifier.encode_batch(signal)

    def enroll(self, audio_path):
        self.enrolled_emb = self._get_embedding(audio_path)
        return True

    def verify(self, audio_path):
        if self.enrolled_emb is None:
            return False, "Chưa đăng ký giọng nói!"

        current_emb = self._get_embedding(audio_path)
        
        score = torch.nn.CosineSimilarity(dim=-1)(self.enrolled_emb, current_emb)
        score = score.item()
        
        if score > self.threshold:
            return True, score
        return False, score