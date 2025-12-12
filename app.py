import os
import tempfile
from flask import Flask, render_template, request, jsonify
from source.main import RAGChatbot
from source.speech_engine import stt_engine # Import engine STT vừa tạo

app = Flask(__name__)

# Khởi tạo RAG bot (Load DB & LLM)
bot_engine = RAGChatbot()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_msg = data.get('msg')
    
    if not user_msg:
        return jsonify({'response': 'Vui lòng nhập câu hỏi.'})

    # Gọi hàm xử lý từ AI (Main.py)
    ai_response = bot_engine.get_answer(user_msg)
    
    return jsonify({'response': ai_response})

# --- API MỚI: SPEECH TO TEXT ---
@app.route('/stt', methods=['POST'])
def speech_to_text():
    if 'audio' not in request.files:
        return jsonify({'status': 'error', 'text': ''})
    
    file = request.files['audio']
    
    # Lưu file tạm để Zipformer đọc (Sherpa cần đọc từ file vật lý)
    with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
        file.save(temp_audio.name)
        temp_path = temp_audio.name
    
    try:
        # Gọi Speech Engine xử lý
        text_result = stt_engine.transcribe(temp_path)
        
        # Dọn dẹp file tạm sau khi xong
        os.remove(temp_path)
        
        if not text_result:
            return jsonify({'status': 'empty', 'text': 'Không nghe rõ, bạn nói lại nhé?'})
            
        return jsonify({'status': 'success', 'text': text_result})
        
    except Exception as e:
        # Dọn dẹp nếu lỗi
        if os.path.exists(temp_path): os.remove(temp_path)
        return jsonify({'status': 'error', 'text': str(e)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)