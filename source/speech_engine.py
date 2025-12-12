import os
import json
import sherpa_onnx
import librosa  # <--- THAY THẾ soundfile BẰNG librosa
import numpy as np

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
# Lưu ý: Thư mục bạn dùng là 'zipformers' (có s)
MODEL_DIR = f"{CURRENT_DIR}/models/zipformers" 

class ZipformerASR:
    def __init__(self):
        print("🎙️ Initializing Zipformer STT Engine...")
        
        # Định nghĩa các file model
        self.encoder_path = f"{MODEL_DIR}/encoder-epoch-20-avg-10.int8.onnx"
        self.decoder_path = f"{MODEL_DIR}/decoder-epoch-20-avg-10.int8.onnx"
        self.joiner_path  = f"{MODEL_DIR}/joiner-epoch-20-avg-10.int8.onnx"
        self.config_path  = f"{MODEL_DIR}/config.json"
        
        # Kiểm tra file
        if not os.path.exists(self.encoder_path):
             raise FileNotFoundError(f"❌ Không tìm thấy model tại: {self.encoder_path}")
        if not os.path.exists(self.config_path):
             raise FileNotFoundError(f"❌ Không tìm thấy config tại: {self.config_path}")

        # Xử lý tokens
        self.final_tokens_path = self._prepare_tokens_file()

        # --- KHỞI TẠO RECOGNIZER ---
        try:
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
            
        except Exception as e:
            print(f"❌ Lỗi khởi tạo Sherpa-Onnx: {e}")
            raise e

    def _prepare_tokens_file(self):
        """Hàm xử lý thông minh để lấy đường dẫn tokens"""
        tokens_txt_path = f"{MODEL_DIR}/tokens.txt"

        if os.path.exists(tokens_txt_path):
            return tokens_txt_path

        print(f"⚠️ Đang kiểm tra định dạng file: {self.config_path}...")
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
            if not content: raise ValueError("File config.json bị rỗng!")

            try:
                data = json.loads(content)
                print("ℹ️ Phát hiện định dạng JSON, đang chuyển đổi sang tokens.txt...")
                with open(tokens_txt_path, 'w', encoding='utf-8') as f_out:
                    for token, id_val in data.items():
                        f_out.write(f"{token} {id_val}\n")
                return tokens_txt_path
            except json.JSONDecodeError:
                print("ℹ️ Phát hiện định dạng Text/Symbol Table. Sử dụng trực tiếp config.json.")
                return self.config_path
        except Exception as e:
            print(f"❌ Lỗi nghiêm trọng khi đọc file token: {e}")
            raise e

    def transcribe(self, audio_path):
        """Chuyển đổi file âm thanh (wav/webm) sang văn bản"""
        if not os.path.exists(audio_path):
            return ""
        
        try:
            s = self.recognizer.create_stream()
            
            # --- SỬA LỖI: DÙNG LIBROSA ĐỂ ĐỌC MỌI ĐỊNH DẠNG ---
            # 1. sr=16000: Tự động ép về tần số 16k (Zipformer yêu cầu)
            # 2. mono=True: Tự động trộn về 1 kênh
            # Lưu ý: Cần cài đặt FFmpeg trên máy để đọc được file WebM từ browser
            samples, sample_rate = librosa.load(audio_path, sr=16000, mono=True)
            
            # Đẩy dữ liệu sóng vào stream
            s.accept_waveform(sample_rate, samples)
            # --------------------------------------------------

            self.recognizer.decode_stream(s)
            
            text = s.result.text.strip()
            if text:
                text = text.capitalize()
            return text
        except Exception as e:
            print(f"Lỗi STT: {e}")
            # Gợi ý lỗi FFmpeg nếu librosa thất bại
            if "No backend" in str(e) or "Format not recognised" in str(e):
                print("💡 GỢI Ý: Hãy chắc chắn bạn đã cài đặt FFmpeg và thêm vào PATH.")
            return ""

# Khởi tạo singleton
stt_engine = ZipformerASR()