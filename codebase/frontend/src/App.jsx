import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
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

  // Refs
  const pdfCanvasRef = useRef(null);
  const textLayerRef = useRef(null);
  const drawingCanvasRef = useRef(null);
  const fileInputRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);

  // Render Visual PDF Page on Canvas & Transparent Text Layer
  const renderCurrentPage = useCallback(async () => {
    if (!pdfDoc || currentPage < 1 || currentPage > totalPages) return;

    try {
      const page = await pdfDoc.getPage(currentPage);
      const viewport = page.getViewport({ scale: zoomScale });

      // 1. Render Visual PDF Page on Canvas
      const canvas = pdfCanvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        canvas.width = viewport.width;
        canvas.height = viewport.height;

        const renderContext = {
          canvasContext: ctx,
          viewport: viewport,
        };
        await page.render(renderContext).promise;
      }

      // 2. Sync Drawing Canvas Size
      const drawingCanvas = drawingCanvasRef.current;
      if (drawingCanvas) {
        drawingCanvas.width = viewport.width;
        drawingCanvas.height = viewport.height;
      }

      // 3. Render Transparent Text Layer over Canvas for Selection
      const textLayerDiv = textLayerRef.current;
      if (textLayerDiv) {
        textLayerDiv.innerHTML = '';
        textLayerDiv.style.width = `${viewport.width}px`;
        textLayerDiv.style.height = `${viewport.height}px`;

        const textContent = await page.getTextContent();

        textContent.items.forEach((item) => {
          if (!item.str.trim()) return;
          const tx = window.pdfjsLib.Util.transform(viewport.transform, item.transform);
          const fontSize = Math.sqrt(tx[0] * tx[0] + tx[1] * tx[1]);

          const span = document.createElement('span');
          span.textContent = item.str + ' ';
          span.style.position = 'absolute';
          span.style.left = `${tx[4]}px`;
          span.style.top = `${tx[5] - fontSize}px`;
          span.style.fontSize = `${fontSize}px`;
          span.style.fontFamily = 'sans-serif';
          span.style.color = 'transparent';
          span.style.lineHeight = '1';
          span.style.whiteSpace = 'pre';
          span.style.transformOrigin = '0 0';
          textLayerDiv.appendChild(span);
        });
      }
    } catch (err) {
      console.error('Lỗi hiển thị trang PDF:', err);
    }
  }, [pdfDoc, currentPage, totalPages, zoomScale]);

  // Re-render whenever page or zoom changes
  useEffect(() => {
    renderCurrentPage();
  }, [renderCurrentPage]);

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
      clearDrawingCanvas();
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
        clearDrawingCanvas();
        setIsUploading(false);
      };
      reader.readAsText(file);
    }
  };

  // Drawing Handlers
  const startDrawing = (e) => {
    if (activeTool !== 'pen') return;
    const canvas = drawingCanvasRef.current;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    ctx.beginPath();
    ctx.moveTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.strokeStyle = '#ef4444';
    ctx.lineWidth = 3;
    ctx.lineCap = 'round';
    setIsDrawing(true);
  };

  const draw = (e) => {
    if (!isDrawing || activeTool !== 'pen') return;
    const canvas = drawingCanvasRef.current;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  const clearDrawingCanvas = () => {
    const canvas = drawingCanvasRef.current;
    if (canvas) {
      const ctx = canvas.getContext('2d');
      ctx.clearRect(0, 0, canvas.width, canvas.height);
    }
  };

  // Navigation
  const handlePrevPage = () => {
    if (currentPage > 1) {
      setCurrentPage((prev) => prev - 1);
      clearDrawingCanvas();
    }
  };

  const handleNextPage = () => {
    if (currentPage < totalPages) {
      setCurrentPage((prev) => prev + 1);
      clearDrawingCanvas();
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

    try {
      const response = await fetch('http://localhost:8001/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slide_text: `[Đang xem Trang ${currentPage}/${totalPages}]\n${currentPageText}\n\n[Toàn bộ bài giảng]:\n${fullText}`,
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

          {/* Navigation Controls */}
          <div className="pagination-controls">
            <button className="page-nav-btn" onClick={handlePrevPage} disabled={currentPage <= 1}>
              ◄
            </button>
            <span className="page-indicator">
              Trang {totalPages > 0 ? currentPage : 0} / {totalPages}
            </span>
            <button className="page-nav-btn" onClick={handleNextPage} disabled={currentPage >= totalPages || totalPages === 0}>
              ►
            </button>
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
              <button className="clear-btn" onClick={clearDrawingCanvas}>🗑️ Xóa nét vẽ</button>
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
                <div
                  className="pdf-page-container"
                  onMouseUp={handleMouseUpSelection}
                >
                  {/* Visual PDF Page Canvas */}
                  <canvas ref={pdfCanvasRef} className="pdf-render-canvas" />

                  {/* Transparent Text Layer over Canvas for Selection */}
                  <div
                    ref={textLayerRef}
                    className={`pdf-text-layer ${activeTool === 'highlight' ? 'highlight-active' : ''}`}
                  />

                  {/* Drawing Pen Canvas */}
                  <canvas
                    ref={drawingCanvasRef}
                    className={`drawing-canvas ${activeTool === 'pen' ? 'pen-active' : ''}`}
                    onMouseDown={startDrawing}
                    onMouseMove={draw}
                    onMouseUp={stopDrawing}
                    onMouseLeave={stopDrawing}
                  />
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
