import os
import shutil
import sys
import torchaudio
import tempfile 
from flask import Flask, render_template, request, jsonify
from source.speech_engine import stt_engine 
def force_copy(src, dst, *args, **kwargs):
    try:
        if os.path.exists(dst):
            os.remove(dst)
        shutil.copy2(src, dst)
    except Exception as e:
        pass

if os.name == 'nt': 
    print("⚠️ Windows Mode: Đang tắt Symlink để tránh lỗi Admin...")
    os.symlink = force_copy

if not hasattr(torchaudio, 'list_audio_backends'):
    torchaudio.list_audio_backends = lambda: ['soundfile']
    if not hasattr(torchaudio, 'get_audio_backend'):
         torchaudio.get_audio_backend = lambda: 'soundfile'

from source.speaker_verification import SpeakerAuth

try:
    from source.main import RAGChatbot # Hoặc from source.rag_engine import RAGChatbot tùy tên file bạn đặt
except ImportError:
    print("⚠️ Không tìm thấy module RAGChatbot, chức năng chat sẽ trả lời mẫu.")
    RAGChatbot = None

app = Flask(__name__)
print("🔄 Đang khởi tạo hệ thống...")

# 1. Speaker Verification
# spk_auth = None
spk_auth = SpeakerAuth()
print("✅ Speaker Verification Ready!")

# 2. RAG Chatbot
bot_engine = None
if RAGChatbot:
    try:
        bot_engine = RAGChatbot() # Load DB & LLM
        print("✅ RAG Chatbot Ready!")
    except Exception as e:
        print(f"❌ Lỗi load RAG Chatbot: {e}")

def save_temp_audio(file_storage):
    fd, path = tempfile.mkstemp(suffix='.wav')
    try:
        os.close(fd) 
        file_storage.save(path) 
        return path
    except Exception:
        if os.path.exists(path): os.remove(path)
        raise

# ROUTES
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_msg = data.get('msg')
    
    if not user_msg:
        return jsonify({'response': 'Vui lòng nhập câu hỏi.'})

    # Gọi xử lý từ AI
    if bot_engine:
        ai_response = bot_engine.get_answer(user_msg)
    else:
        ai_response = "Bot đang bảo trì hoặc chưa load được module Chat."
    
    return jsonify({'response': ai_response})

@app.route('/enroll', methods=['POST'])
def enroll_voice():
    if not spk_auth: 
        return jsonify({'status': 'error', 'text': 'Hệ thống chưa sẵn sàng'})
    if 'audio' not in request.files:
        return jsonify({'status': 'error', 'text': 'Thiếu file audio'})
    
    temp_path = None
    try:
        temp_path = save_temp_audio(request.files['audio'])
        spk_auth.enroll(temp_path)
        return jsonify({'status': 'success', 'text': 'Đăng ký giọng mẫu thành công!'})
    except Exception as e:
        # In lỗi ra console để dễ debug
        print(f"ERROR ENROLL: {e}")
        return jsonify({'status': 'error', 'text': 'Lỗi xử lý âm thanh (Thiếu FFmpeg?)'})
    finally:
        if temp_path and os.path.exists(temp_path):
            try: os.remove(temp_path)
            except: pass

@app.route('/stt', methods=['POST'])
def speech_to_text():
    if not spk_auth: return jsonify({'status': 'error', 'text': 'Lỗi hệ thống xác thực'})
    if 'audio' not in request.files:
        return jsonify({'status': 'error', 'text': ''})
    
    temp_path = None
    try:
        temp_path = save_temp_audio(request.files['audio'])
        
        # BƯỚC 1: XÁC MINH
        is_verified, score = spk_auth.verify(temp_path)
        
        if not is_verified:
            msg = f"Từ chối truy cập (Độ khớp: {score:.2f})" if isinstance(score, float) else score
            return jsonify({'status': 'error', 'text': msg})

        # BƯỚC 2: STT
        text = stt_engine.transcribe(temp_path) # Uncomment khi có module STT thật
        # text = "Xác thực thành công. (Demo STT result)"
        return jsonify({'status': 'success', 'text': text})
        
    except Exception as e:
        print(f"ERROR STT: {e}")
        return jsonify({'status': 'error', 'text': 'Lỗi xử lý âm thanh'})
    finally:
        if temp_path and os.path.exists(temp_path):
            try: os.remove(temp_path)
            except: pass

if __name__ == '__main__':
    app.run(debug=True, port=5000)