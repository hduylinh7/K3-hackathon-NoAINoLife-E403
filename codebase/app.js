const chatHistory = document.getElementById('chat-history');
const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');

function setInput(text) {
    userInput.value = text;
    userInput.focus();
}

chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const text = userInput.value.trim();
    if (!text) return;

    // 1. Thêm tin nhắn của user
    addUserMessage(text);
    userInput.value = '';

    // 2. Hiển thị trạng thái AI đang phân tích
    const typingId = addTypingIndicator();

    // 3. Giả lập delay suy nghĩ và Routing
    setTimeout(() => {
        removeElement(typingId);
        
        const isGlobal = text.toLowerCase().includes('tóm tắt') || text.toLowerCase().includes('tổng hợp');
        
        if (isGlobal) {
            addAIMessage(`
                <div class="routing-badge badge-global">
                    <i class="fa-solid fa-microchip"></i> Intent: Global Query → Reading Full Document Context
                </div>
                <br>
                Đây là tóm tắt nội dung quan trọng nhất của Day 04:
                <br><br>
                • <strong>Kỹ thuật Prompt:</strong> Cần bao gồm Ngữ cảnh, Hướng dẫn, Đầu vào và Đầu ra rõ ràng để đạt kết quả tốt nhất <span class="citation">[Trang 2]</span>.
                <br>
                • <strong>Function Calling:</strong> Giúp LLM giao tiếp với API bên ngoài bằng cách trả về JSON đúng định dạng <span class="citation">[Trang 5]</span>.
                <br>
                • <strong>Tham số Temperature:</strong> Dùng để tinh chỉnh độ ngẫu nhiên/sáng tạo của mô hình (từ 0.0 đến 1.0) <span class="citation">[Trang 8]</span>.
            `);
        } else {
            addAIMessage(`
                <div class="routing-badge badge-local">
                    <i class="fa-solid fa-search"></i> Intent: Local Query → Querying Vector Database
                </div>
                <br>
                Function calling (hay tool calling) là khả năng của LLM sinh ra cấu trúc JSON khớp với một hàm có sẵn, cho phép ứng dụng gọi API bên ngoài thay vì để AI tự đoán câu trả lời.
            `);
        }
    }, 1500);
});

function addUserMessage(text) {
    const html = `
        <div class="message user-message">
            <div class="avatar"><i class="fa-solid fa-user"></i></div>
            <div class="message-content">${text}</div>
        </div>
    `;
    chatHistory.insertAdjacentHTML('beforeend', html);
    scrollToBottom();
}

function addAIMessage(htmlContent) {
    const html = `
        <div class="message ai-message">
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-content">${htmlContent}</div>
        </div>
    `;
    chatHistory.insertAdjacentHTML('beforeend', html);
    scrollToBottom();
}

function addTypingIndicator() {
    const id = 'typing-' + Date.now();
    const html = `
        <div class="message ai-message" id="${id}">
            <div class="avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-content">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        </div>
    `;
    chatHistory.insertAdjacentHTML('beforeend', html);
    scrollToBottom();
    return id;
}

function removeElement(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function scrollToBottom() {
    chatHistory.scrollTop = chatHistory.scrollHeight;
}
