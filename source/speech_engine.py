import os
import json
import sherpa_onnx
import librosa  
import numpy as np

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = f"{CURRENT_DIR}/models/zipformers" 

class ZipformerASR:
    def __init__(self):
        print("🎙️ Initializing Zipformer STT Engine...")
        
        # Định nghĩa các file model
        self.encoder_path = f"{MODEL_DIR}/encoder-epoch-20-avg-10.int8.onnx"
        self.decoder_path = f"{MODEL_DIR}/decoder-epoch-20-avg-10.int8.onnx"
        self.joiner_path  = f"{MODEL_DIR}/joiner-epoch-20-avg-10.int8.onnx"
        self.config_path  = f"{MODEL_DIR}/config.json"

        self.final_tokens_path = self._prepare_tokens_file()

        self.recognizer = sherpa_onnx.OfflineRecognizer.from_transducer(
            tokens=self.final_tokens_path,
            encoder=self.encoder_path,
            decoder=self.decoder_path,
            joiner=self.joiner_path,
            num_threads=1,
            sample_rate=16000,
            feature_dim=80,
            decoding_method="greedy_search",
            debug=False
        )
        print("✅ Zipformer STT Engine Ready!")
            

    def _prepare_tokens_file(self):
        print("Used config.json.")
        return self.config_path

    def transcribe(self, audio_path):
        if not os.path.exists(audio_path):
            return ""
        
        s = self.recognizer.create_stream()
        samples, sample_rate = librosa.load(audio_path, sr=16000, mono=True)
        
        s.accept_waveform(sample_rate, samples)
        self.recognizer.decode_stream(s)
        text = s.result.text.strip()
        if text:
            text = text.capitalize()
        return text

stt_engine = ZipformerASR()