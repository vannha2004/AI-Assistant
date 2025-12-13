const chatBox = document.getElementById('chat-box');
const userInput = document.getElementById('user-input');
const micBtn = document.getElementById('mic-btn');

let isRecording = false;  // Biến kiểm tra trạng thái ghi âm
let mediaRecorder = null; // Biến lưu đối tượng ghi âm
let audioChunks = [];     // Biến lưu dữ liệu âm thanh
let mode = 'chat';

async function recordAudio(apiEndpoint) {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);
        audioChunks = [];

        mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
        
        mediaRecorder.onstop = async () => {
            const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
            sendToAPI(audioBlob, apiEndpoint); // Gửi tới API tương ứng
            
            // Dọn dẹp stream
            stream.getTracks().forEach(track => track.stop());
        };

        mediaRecorder.start();
        userInput.placeholder = (mode === 'enroll') ? "Đang lấy mẫu giọng..." : "Đang nghe...";
        userInput.disabled = true;

    } catch (err) {
        console.error(err);
        alert("Lỗi Micro!");
    }
}

function stopAudio() {
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
    }
}

// --- GỬI DỮ LIỆU LÊN SERVER ---
async function sendToAPI(blob, endpoint) {
    const formData = new FormData();
    formData.append("audio", blob);

    try {
        const res = await fetch(endpoint, { method: "POST", body: formData });
        const data = await res.json();

        if (endpoint === '/enroll') {
            alert(data.text); // Thông báo kết quả đăng ký
        } else {
            // Logic cho STT
            if (data.status === 'success') {
                userInput.value = data.text;
                sendMessage(); 
            } else {
                alert(data.text); // Lỗi xác thực hoặc lỗi STT
            }
        }
    } catch (e) {
        console.error(e);
    } finally {
        userInput.disabled = false;
        userInput.placeholder = "Nhập câu hỏi...";
    }
}

// --- SỰ KIỆN NÚT BẤM ---

// 1. Nút Đăng ký
function startEnroll() {
    mode = 'enroll';
    document.getElementById('enroll-btn').classList.add('recording');
    recordAudio('/enroll');
}

function stopEnroll() {
    stopAudio();
    document.getElementById('enroll-btn').classList.remove('recording');
}

// 2. Nút Chat STT
function startRecording() {
    mode = 'chat';
    document.getElementById('mic-btn').classList.add('recording');
    recordAudio('/stt');
}

function stopRecording() {
    stopAudio();
    document.getElementById('mic-btn').classList.remove('recording');
}

function handleEnter(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
}

// --- LOGIC GHI ÂM ---
async function startRecording() {
    if (isRecording) return; // Tránh bấm nhiều lần
    
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        mediaRecorder = new MediaRecorder(stream);
        audioChunks = [];
        isRecording = true;

        // Đổi màu nút mic
        micBtn.classList.add('recording');

        mediaRecorder.ondataavailable = event => {
            audioChunks.push(event.data);
        };

        mediaRecorder.onstop = async () => {
            micBtn.classList.remove('recording');
            isRecording = false;
            
            // Tạo Blob audio và gửi đi
            const audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
            sendAudioToSTT(audioBlob);
        };

        mediaRecorder.start();
        userInput.placeholder = "Đang ghi âm... Thả nút để gửi.";

    } catch (err) {
        console.error("Lỗi Mic:", err);
        alert("Không thể truy cập Microphone. Vui lòng cấp quyền!");
        isRecording = false; // Reset trạng thái nếu lỗi
    }
}

function stopRecording() {
    // Kiểm tra mediaRecorder đã khởi tạo và đang ghi âm chưa
    if (mediaRecorder && isRecording && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
        // Dừng stream để tắt đèn đỏ trên tab browser
        if (mediaRecorder.stream) {
            mediaRecorder.stream.getTracks().forEach(track => track.stop());
        }
    }
}

async function sendAudioToSTT(audioBlob) {
    userInput.placeholder = "Đang chuyển giọng nói thành văn bản...";
    userInput.disabled = true;

    const formData = new FormData();
    formData.append("audio", audioBlob);

    try {
        const response = await fetch('/stt', {
            method: "POST",
            body: formData
        });
        const data = await response.json();

        if (data.status === 'success') {
            userInput.value = data.text; // Điền text vào ô
            sendMessage(); // Tự động gửi luôn
        } else {
            alert(data.text); // Thông báo lỗi hoặc không nghe rõ
        }
    } catch (e) {
        console.error(e);
        alert("Lỗi kết nối Speech-to-Text");
    } finally {
        userInput.disabled = false;
        userInput.placeholder = "Nhập câu hỏi...";
        userInput.focus();
    }
}

// --- HÀM XỬ LÝ GIAO DIỆN CHAT VỚI AVATAR ---
function addMessage(text, sender) {
    const msgDiv = document.createElement('div');
    msgDiv.classList.add('message', sender);
    
    // Tạo avatar
    const avatarDiv = document.createElement('div');
    avatarDiv.classList.add('avatar');
    
    const avatarInner = document.createElement('div');
    avatarInner.classList.add('avatar-inner');
    
    if (sender === 'bot') {
        avatarInner.classList.add('bot-avatar');
        avatarInner.innerHTML = '<i class="fas fa-robot"></i>';
    } else {
        avatarInner.classList.add('user-avatar');
        avatarInner.innerHTML = '<i class="fas fa-user"></i>';
    }
    
    avatarDiv.appendChild(avatarInner);
    msgDiv.appendChild(avatarDiv);
    
    // Tạo nội dung tin nhắn
    const contentDiv = document.createElement('div');
    contentDiv.classList.add('content');
    
    // Nếu là bot, dùng marked để render Markdown
    if (sender === 'bot') {
        contentDiv.innerHTML = marked.parse(text);
    } else {
        contentDiv.innerText = text;
    }
    
    msgDiv.appendChild(contentDiv);
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    // 1. Hiển thị tin nhắn user
    addMessage(text, 'user');
    userInput.value = '';
    
    // 2. Hiển thị trạng thái đang nhập
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message bot';
    loadingDiv.id = 'loading-msg';
    
    const avatarDiv = document.createElement('div');
    avatarDiv.classList.add('avatar');
    
    const avatarInner = document.createElement('div');
    avatarInner.classList.add('avatar-inner', 'bot-avatar');
    avatarInner.innerHTML = '<i class="fas fa-robot"></i>';
    
    avatarDiv.appendChild(avatarInner);
    loadingDiv.appendChild(avatarDiv);
    
    const contentDiv = document.createElement('div');
    contentDiv.classList.add('content');
    contentDiv.innerHTML = 'Đang suy nghĩ... 🤔';
    
    loadingDiv.appendChild(contentDiv);
    chatBox.appendChild(loadingDiv);
    chatBox.scrollTop = chatBox.scrollHeight;

    try {
        // 3. Gửi API
        const response = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ msg: text })
        });
        
        const data = await response.json();
        
        // 4. Xóa loading và hiện câu trả lời
        const loader = document.getElementById('loading-msg');
        if (loader) loader.remove();
        
        addMessage(data.response, 'bot');
        
    } catch (error) {
        const loader = document.getElementById('loading-msg');
        if (loader) loader.remove();
        addMessage("Lỗi kết nối server! Vui lòng thử lại.", 'bot');
    }
}

// Thêm hiệu ứng cho welcome message
document.addEventListener('DOMContentLoaded', function() {
    const welcomeMessage = document.querySelector('.welcome-message');
    if (welcomeMessage) {
        setTimeout(() => {
            welcomeMessage.style.opacity = '1';
            welcomeMessage.style.transform = 'translateY(0)';
        }, 300);
    }
});