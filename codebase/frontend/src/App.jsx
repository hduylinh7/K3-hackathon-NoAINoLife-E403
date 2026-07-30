import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import PdfPage from './PdfPage';
import './App.css';

function App() {
  // PDF & Page States
  const [pdfDoc, setPdfDoc] = useState(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [zoomScale, setZoomScale] = useState(1.0);
  const [isUploading, setIsUploading] = useState(false);

  // Internal Text Storage for AI (Not displayed on UI directly)
  const [extractedPagesText, setExtractedPagesText] = useState([]);
  const [fullText, setFullText] = useState('');

  // Highlight & Chat States
  const [highlightedText, setHighlightedText] = useState('');
  const [question, setQuestion] = useState('');
  const [activeTool, setActiveTool] = useState('read'); // 'read', 'pen', 'highlight'
  const [files, setFiles] = useState([]);
  const [serverDocuments, setServerDocuments] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [clearDrawingsTick, setClearDrawingsTick] = useState(0);

  // Fetch Server Documents
  useEffect(() => {
    fetch('http://localhost:8001/api/documents')
      .then(res => res.json())
      .then(data => {
        if (data.documents) {
          setServerDocuments(data.documents);
        }
      })
      .catch(err => console.error("Error fetching documents:", err));
  }, []);

  const fileInputRef = useRef(null);

  // Refs


  const loadPdfFromArrayBuffer = async (arrayBuffer, filename) => {
    try {
      if (window.pdfjsLib) {
        window.pdfjsLib.GlobalWorkerOptions.workerSrc =
          'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
      } else {
        throw new Error('Thư viện PDF.js chưa tải xong.');
      }

      const pdf = await window.pdfjsLib.getDocument({ data: arrayBuffer }).promise;

      setPdfDoc(pdf);
      setTotalPages(pdf.numPages);
      // Skip the first blank page by starting at page 2 if there are multiple pages
      setCurrentPage(pdf.numPages > 1 ? 2 : 1);

      // Extract Text internally for RAG / AI (Not displayed on UI)
      const extractedTexts = [];
      let combinedText = '';

      for (let i = 1; i <= pdf.numPages; i++) {
        const page = await pdf.getPage(i);
        const textContent = await page.getTextContent();
        const pageText = textContent.items.map((item) => item.str).join(' ');
        extractedTexts.push(pageText);
        combinedText += `--- [Trang ${i}/${pdf.numPages}] ---\n${pageText}\n\n`;
      }

      setExtractedPagesText(extractedTexts);
      setFullText(combinedText.trim());

      setFiles((prev) => {
        // If file already exists in list, just make it active
        const exists = prev.find(f => f.name === filename);
        if (exists) {
          return prev.map(f => ({ ...f, active: f.name === filename }));
        }
        return [
          { name: filename, active: true },
          ...prev.map((f) => ({ ...f, active: false })),
        ];
      });
      setHighlightedText('');
    } catch (err) {
      alert('Lỗi đọc file PDF: ' + err.message);
    } finally {
      setIsUploading(false);
    }
  };

  const loadDocumentFromUrl = async (filename) => {
    setIsUploading(true);
    try {
      const response = await fetch(`http://localhost:8001/api/data/${filename}`);
      if (!response.ok) throw new Error('Không thể tải tài liệu');
      const arrayBuffer = await response.arrayBuffer();
      await loadPdfFromArrayBuffer(arrayBuffer, filename);
    } catch (error) {
      alert(error.message);
      setIsUploading(false);
    }
  };

  // Handle PDF Upload
  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsUploading(true);

    if (file.name.toLowerCase().endsWith('.pdf')) {
      const arrayBuffer = await file.arrayBuffer();
      await loadPdfFromArrayBuffer(arrayBuffer, file.name);
    } else {
      // Text file fallback
      const reader = new FileReader();
      reader.onload = (event) => {
        const text = event.target.result;
        setFullText(text);
        setExtractedPagesText([text]);
        setPdfDoc(null);
        setTotalPages(1);
        setCurrentPage(1);
        setFiles((prev) => [
          { name: file.name, active: true },
          ...prev.map((f) => ({ ...f, active: false })),
        ]);
        setHighlightedText('');
        setIsUploading(false);
      };
      reader.readAsText(file);
    }
  };

  const handleClearDrawings = () => setClearDrawingsTick(prev => prev + 1);

  // Navigation
  const handlePrevPage = () => {
    if (currentPage > 1) {
      setCurrentPage((prev) => prev - 1);
    }
  };

  const handleNextPage = () => {
    if (currentPage < totalPages) {
      setCurrentPage((prev) => prev + 1);
    }
  };

  // Zooming
  const handleZoomIn = () => setZoomScale((prev) => Math.min(prev + 0.2, 2.5));
  const handleZoomOut = () => setZoomScale((prev) => Math.max(prev - 0.2, 0.5));
  const handleZoomReset = () => setZoomScale(1.0);

  // Capture selection from TextLayer
  const handleMouseUpSelection = () => {
    const selection = window.getSelection();
    if (selection && selection.toString().trim().length > 0) {
      setHighlightedText(selection.toString().trim());
    }
  };

  // Chat Submission
  const handleSend = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;

    const currentPageText = extractedPagesText[currentPage - 1] || fullText || '';

    const userMsg = question;
    setChatHistory((prev) => [
      ...prev,
      {
        role: 'user',
        content: userMsg,
        context: highlightedText ? `Bôi đen: "${highlightedText}"` : `Slide Trang ${currentPage}`,
      },
    ]);
    setQuestion('');
    setIsLoading(true);

    // Xóa bôi đen và nét vẽ sau khi gửi
    setHighlightedText('');
    if (window.getSelection) {
      window.getSelection().removeAllRanges();
    }
    handleClearDrawings();

    try {
      const response = await fetch('http://localhost:8001/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slide_text: `[Toàn bộ bài giảng]:\n${fullText}`,
          highlighted_text: highlightedText || 'Không có đoạn bôi đen',
          question: userMsg,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || 'Lỗi server');
      }
      setChatHistory((prev) => [...prev, { role: 'ai', content: data.answer }]);
    } catch (error) {
      setChatHistory((prev) => [...prev, { role: 'ai', content: 'Lỗi: ' + error.message }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="vlearn-container">
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileUpload}
        accept=".pdf,.txt,.md,.json"
        style={{ display: 'none' }}
      />

      {/* 1. Sidebar Trái */}
      <div className="sidebar">
        <div className="sidebar-header">
          <span className="icon">📚</span> Học liệu môn học
          <div className="sub-text">Chương, slide và tài liệu đã upload</div>
        </div>

        <div className="upload-section">
          <button className="upload-btn" onClick={() => fileInputRef.current.click()} disabled={isUploading}>
            {isUploading ? '⏳ Đang tải PDF...' : '➕ Upload Slide PDF (.pdf)'}
          </button>
        </div>

        <div className="module-list">
          <div className="module-item active-module">
            <div className="module-title">▼ Tài liệu môn học ({serverDocuments.length})</div>
            <div className="file-list">
              {serverDocuments.length === 0 ? (
                <div className="empty-files">Đang tải tài liệu...</div>
              ) : (
                serverDocuments.map((doc, idx) => (
                  <div key={`server-${idx}`}
                    className={`file-item ${files.find(f => f.name === doc && f.active) ? 'active-file' : ''}`}
                    onClick={() => loadDocumentFromUrl(doc)}
                    style={{ cursor: 'pointer' }}>
                    <span className="icon">📚</span> {doc}
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="module-item active-module">
            <div className="module-title">▼ Slide tải lên ({files.filter(f => !serverDocuments.includes(f.name)).length})</div>
            <div className="file-list">
              {files.filter(f => !serverDocuments.includes(f.name)).length === 0 ? (
                <div className="empty-files">Chưa có tài liệu nào. Bấm nút Upload ở trên.</div>
              ) : (
                files.filter(f => !serverDocuments.includes(f.name)).map((file, idx) => (
                  <div key={`local-${idx}`} className={`file-item ${file.active ? 'active-file' : ''}`}>
                    <span className="icon">📄</span> {file.name}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 2. Giữa - Genuine PDF Viewer (Canvas + TextLayer) */}
      <div className="document-viewer">
        <div className="toolbar">
          <div className="tool-group">
            <button
              className={`tool-btn ${activeTool === 'read' ? 'active' : ''}`}
              onClick={() => setActiveTool('read')}
            >
              📖 Đọc
            </button>
            <button
              className={`tool-btn ${activeTool === 'pen' ? 'active' : ''}`}
              onClick={() => setActiveTool('pen')}
            >
              ✏️ Bút vẽ
            </button>
            <button
              className={`tool-btn ${activeTool === 'highlight' ? 'active' : ''}`}
              onClick={() => setActiveTool('highlight')}
            >
              🖍️ Highlight
            </button>
          </div>

          {/* Total Pages */}
          <div className="pagination-controls">
            <span className="page-indicator">
              Tổng số {totalPages} trang (Cuộn để xem)
            </span>
          </div>

          {/* Zoom Controls */}
          <div className="zoom-controls-bar">
            <button className="zoom-btn" onClick={handleZoomOut} title="Thu nhỏ">-</button>
            <span className="zoom-level">{Math.round(zoomScale * 100)}%</span>
            <button className="zoom-btn" onClick={handleZoomIn} title="Phóng to">+</button>
            <button className="zoom-btn reset" onClick={handleZoomReset} title="Về 100%">100%</button>
          </div>

          <div className="action-buttons-group">
            {activeTool === 'pen' && (
              <button className="clear-btn" onClick={handleClearDrawings}>🗑️ Xóa nét vẽ</button>
            )}

            {highlightedText && (
              <button className="clear-btn" onClick={() => {
                setHighlightedText('');
                if (window.getSelection) {
                  window.getSelection().removeAllRanges();
                }
              }}>✖ Hủy bôi đen</button>
            )}
          </div>
        </div>

        <div className="slide-container">
          {isUploading ? (
            <div className="loading-overlay">
              <div className="spinner"></div>
              <p>⏳ Đang tải và khởi tạo slide PDF gốc, vui lòng chờ...</p>
            </div>
          ) : (
            <div className="pdf-viewport-wrapper">
              {pdfDoc ? (
                <div className="pdf-scroll-container" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100%', overflowY: 'auto' }}>
                  {Array.from({ length: totalPages }, (_, i) => (
                    <PdfPage
                      key={i + 1}
                      pageNumber={i + 1}
                      pdfDoc={pdfDoc}
                      zoomScale={zoomScale}
                      activeTool={activeTool}
                      onHighlight={handleMouseUpSelection}
                      clearDrawingsTick={clearDrawingsTick}
                    />
                  ))}
                </div>
              ) : fullText ? (
                <div className="text-file-fallback" onMouseUp={handleMouseUpSelection}>
                  <pre>{fullText}</pre>
                </div>
              ) : (
                <div className="placeholder-card">
                  📄 Bấm nút <strong>"Upload Slide PDF"</strong> ở thanh bên trái để xem slide gốc.
                </div>
              )}
            </div>
          )}

          <div className="highlight-status-bar">
            {highlightedText ? (
              <span><strong>Đang chọn ngữ cảnh (Bôi đen):</strong> "{highlightedText}"</span>
            ) : (
              <span>(Dùng chuột bôi đen trực tiếp trên slide PDF để chọn ngữ cảnh cho AI)</span>
            )}
          </div>
        </div>
      </div>

      {/* 3. Phải - AI Tutor Chat */}
      <div className="tutor-panel">
        <div className="tutor-header">
          <div className="tutor-title">
            <span className="icon">🤖</span>
            <div>
              <strong>VLearn Tutor</strong>
              <div className="tutor-subtitle">Trợ lý học theo ngữ cảnh</div>
            </div>
          </div>
        </div>

        <div className="chat-history">
          {chatHistory.length === 0 ? (
            <div className="empty-chat">Hãy tải slide, bôi đen tài liệu và đặt câu hỏi cho AI.</div>
          ) : (
            chatHistory.map((msg, idx) => (
              <div key={idx} className={`message ${msg.role}`}>
                {msg.role === 'user' && msg.context && (
                  <div className="msg-context">Ngữ cảnh: {msg.context}</div>
                )}
                <div className="msg-content">
                  {msg.role === 'user' ? (
                    msg.content
                  ) : (
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  )}
                </div>
              </div>
            ))
          )}
          {isLoading && (
            <div className="message ai">
              <div className="msg-content typing">AI đang suy nghĩ...</div>
            </div>
          )}
        </div>

        <form className="chat-input-wrapper" onSubmit={handleSend}>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Nhập câu hỏi hoặc bôi đen tài liệu..."
          />
          <button type="submit" disabled={isLoading || isUploading}>
            ➤
          </button>
        </form>
      </div>
    </div>
  );
}

export default App;
