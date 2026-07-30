require('dotenv').config();
const express = require('express');
const cors = require('cors');
const { Groq } = require('groq-sdk');
const path = require('path');

const app = express();
app.use(cors());
app.use(express.json());

// Phục vụ các file tĩnh trong thư mục codebase
app.use(express.static(path.join(__dirname, 'codebase')));
app.use('/data', express.static(path.join(__dirname, 'data')));

// Khởi tạo SDK Groq
const groq = new Groq({ apiKey: process.env.api_key_groq });
const model = process.env.model || 'llama3-8b-8192';

// Endpoint xử lý chat API
app.post('/api/chat', async (req, res) => {
    try {
        const { query, intent, context_slides } = req.body;
        
        // Tạo context string từ slides
        let contextText = '';
        if (context_slides && context_slides.length > 0) {
            contextText = context_slides.map(s => 
                `[Slide ${s.id} - ${s.title}]\nNội dung: ${s.text}\nHình ảnh minh họa: ${s.imageDescription}`
            ).join('\n\n');
        }

        const systemPrompt = `Bạn là VLearn AI Tutor, một trợ lý học tập thông minh. 
        Dưới đây là nội dung tài liệu người dùng đang xem:
        ---
        ${contextText}
        ---
        Hãy trả lời câu hỏi của người dùng một cách chính xác dựa trên tài liệu trên. 
        Nếu câu hỏi là tóm tắt hoặc tổng hợp, hãy tóm tắt các ý chính.
        Luôn trích dẫn nguồn bằng cách thêm [Slide X] vào cuối mỗi ý.
        Nếu câu hỏi ngoài lề, hãy nhắc khéo léo học viên tập trung vào bài học.`;

        const chatCompletion = await groq.chat.completions.create({
            messages: [
                { role: "system", content: systemPrompt },
                { role: "user", content: query }
            ],
            model: model,
            temperature: 0.2,
            max_tokens: 1024,
        });

        res.json({
            success: true,
            response: chatCompletion.choices[0].message.content
        });

    } catch (error) {
        console.error('Error in /api/chat:', error);
        res.status(500).json({ success: false, message: "Lỗi kết nối tới AI Tutor." });
    }
});

const PORT = process.env.PORT || 8000;
app.listen(PORT, () => {
    console.log(`🚀 VLearn AI Tutor server running at http://localhost:${PORT}`);
});
