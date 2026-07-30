const chatHistory = document.getElementById('chat-history');
const chatForm = document.getElementById('chat-form');
const userInput = document.getElementById('user-input');
const slideContainer = document.getElementById('slide-container');
const currentPageIndicator = document.getElementById('current-page');

let currentDocKey = null;

// --- Khởi tạo UI ---
function initApp() {
    if (typeof SLIDES_INDEX === 'undefined' || Object.keys(SLIDES_INDEX).length === 0) {
        slideContainer.innerHTML = '<div style="padding: 20px;">Không tìm thấy dữ liệu slide. Hãy chạy python script để lập chỉ mục.</div>';
        return;
    }
    
    renderSidebar();
    
    // Chọn tài liệu đầu tiên làm mặc định
    const keys = Object.keys(SLIDES_INDEX);
    selectDocument(keys[0]);
}

function renderSidebar() {
    const sidebarList = document.querySelector('.course-list');
    sidebarList.innerHTML = ''; // Xóa mock HTML
    
    const docKeys = Object.keys(SLIDES_INDEX);
    
    docKeys.forEach((key, index) => {
        const doc = SLIDES_INDEX[key];
        const dayNum = index + 1;
        
        const html = `
            <div class="course-day expanded">
                <div class="day-header" onclick="selectDocument('${key}')">
                    <div>
                        <i class="fa-regular fa-circle-play"></i> <strong>Day ${dayNum}</strong>
                        <div class="subtitle">1 TÀI LIỆU • ${doc.metadata.totalSlides} TRANG</div>
                    </div>
                    <i class="fa-solid fa-chevron-down"></i>
                </div>
                <div class="day-content">
                    <div class="doc-item" id="doc-nav-${key}" onclick="selectDocument('${key}')">
                        <i class="fa-regular fa-file-pdf" style="color: #6366f1;"></i>
                        <div>
                            <strong>${doc.metadata.title}</strong>
                            <span>${doc.metadata.totalSlides} trang</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
        sidebarList.insertAdjacentHTML('beforeend', html);
    });
}

function selectDocument(key) {
    currentDocKey = key;
    
    // Cập nhật trạng thái Active trên UI
    document.querySelectorAll('.doc-item').forEach(el => el.classList.remove('active'));
    const activeEl = document.getElementById(`doc-nav-${key}`);
    if (activeEl) activeEl.classList.add('active');
    
    // Cập nhật tiêu đề Header
    const doc = SLIDES_INDEX[key];
    const headerTitle = document.querySelector('.header-doc-title strong');
    if (headerTitle) headerTitle.textContent = doc.metadata.title;
    
    // Render
    renderSlides();
}

function renderSlides() {
    const doc = SLIDES_INDEX[currentDocKey];
    const pdfFilename = doc.metadata.title;
    
    slideContainer.innerHTML = `
        <iframe src="/data/${pdfFilename}#page=1" width="100%" height="100%" style="border:none; border-radius: 12px; box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1);"></iframe>
    `;
    
    currentPageIndicator.textContent = '1';
}

// Gọi render khi vừa load
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

// --- Chat Logic ---
chatForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = userInput.value.trim();
    if (!text) return;

    addUserMessage(text);
    userInput.value = '';

    const typingId = addTypingIndicator();

    const intent = classifyIntent(text);
    const retrievedSlides = retrieveSlides(intent);

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: text,
                intent: intent,
                context_slides: retrievedSlides
            })
        });

        const data = await response.json();
        removeElement(typingId);

        if (data.success) {
            let formattedResponse = data.response.replace(/\n/g, '<br>');
            formattedResponse = formattedResponse.replace(/\[Slide (\d+)\]/g, '<span class="citation" onclick="scrollToSlide($1)">[Slide $1]</span>');
            addAIMessage(formattedResponse);
        } else {
            addAIMessage('<i>Lỗi kết nối tới AI Tutor: ' + data.message + '</i>');
        }

    } catch (error) {
        removeElement(typingId);
        addAIMessage('<i>Không thể kết nối đến máy chủ. Vui lòng đảm bảo server Node.js đang chạy.</i>');
    }
});

// --- CORE LOGIC ---

function classifyIntent(query) {
    const globalPatterns = [
        /tóm tắt/i, /tổng hợp/i, /recap/i, /toàn bộ/i,
        /ôn tập/i, /summary/i, /tất cả/i, /bài hôm nay/i
    ];
    
    const slideMatch = query.match(/trang (\d+)/i) || query.match(/slide (\d+)/i) || query.match(/phần (\d+)/i);
    if (slideMatch) {
        return { type: 'local_slide', slideId: parseInt(slideMatch[1]) };
    }

    if (globalPatterns.some(p => p.test(query))) {
        return { type: 'global_summary', slideIds: 'all' };
    }

    const keywords = query.toLowerCase().split(/\s+/).filter(w => w.length > 2);
    return { type: 'local_keyword', keywords: keywords };
}

function retrieveSlides(intent) {
    if (typeof SLIDES_INDEX === 'undefined' || !currentDocKey) return [];
    const doc = SLIDES_INDEX[currentDocKey];
    if (!doc) return [];

    if (intent.type === 'global_summary') {
        // Tối ưu token: Lấy mẫu các trang (vd: 5 trang 1 lần) thay vì toàn bộ 80 trang
        const numSlides = doc.slides.length;
        const sampled = [];
        for (let i = 0; i < numSlides; i++) {
            if (i === 0 || i === numSlides - 1 || i % 10 === 0) {
                sampled.push(doc.slides[i]);
            }
        }
        return sampled; 
    }

    if (intent.type === 'local_slide') {
        // Lấy trang được hỏi và +/- 1 trang để có ngữ cảnh tốt nhất
        const targetId = intent.slideId;
        return doc.slides.filter(s => s.id >= targetId - 1 && s.id <= targetId + 1);
    }
    
    // Từ khóa: Tìm top 3 trang chứa nhiều từ khóa nhất
    if (intent.type === 'local_keyword' && intent.keywords && intent.keywords.length > 0) {
        let scoredSlides = doc.slides.map(s => {
            let score = 0;
            intent.keywords.forEach(kw => {
                if (s.text.toLowerCase().includes(kw)) score += 2;
            });
            return { slide: s, score: score };
        });
        
        scoredSlides = scoredSlides.filter(s => s.score > 0).sort((a, b) => b.score - a.score);
        return scoredSlides.slice(0, 3).map(s => s.slide);
    }
    
    // Mặc định trả về trang 1
    return doc.slides.filter(s => s.id === 1);
}

// --- UI Helpers ---

function scrollToSlide(slideId) {
    const iframe = slideContainer.querySelector('iframe');
    if (iframe && currentDocKey) {
        const doc = SLIDES_INDEX[currentDocKey];
        iframe.src = `/data/${doc.metadata.title}#page=${slideId}`;
        currentPageIndicator.textContent = slideId;
    }
}

function addUserMessage(text) {
    const html = `
        <div class="message user-message">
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
