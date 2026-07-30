import React, { useState, useRef, useEffect } from 'react';
import './App.css';

// Component rendering a single PDF page inside continuous scroll view
function PdfPageItem({
  pageNum,
  pdfDoc,
  zoomScale,
  activeTool,
  onMouseUpSelection,
  isDrawing,
  setIsDrawing,
}) {
  const canvasRef = useRef(null);
  const textLayerRef = useRef(null);
  const drawingCanvasRef = useRef(null);

  useEffect(() => {
    let isCancelled = false;

    async function renderPage() {
      if (!pdfDoc) return;
      try {
        const page = await pdfDoc.getPage(pageNum);
        const viewport = page.getViewport({ scale: zoomScale });

        // 1. Render Visual PDF Page on Canvas
        const canvas = canvasRef.current;
        if (canvas) {
          const ctx = canvas.getContext('2d');
          canvas.width = viewport.width;
          canvas.height = viewport.height;
          await page.render({ canvasContext: ctx, viewport }).promise;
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
          if (isCancelled) return;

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
        console.error(`Lỗi hiển thị trang ${pageNum}:`, err);
      }
    }

    renderPage();
    return () => {
      isCancelled = true;
    };
  }, [pdfDoc, pageNum, zoomScale]);

  // Drawing Handlers
  const startDrawing = (e) => {
    if (activeTool !== 'pen') return;
    const canvas = drawingCanvasRef.current;
    if (!canvas) return;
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
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    const rect = canvas.getBoundingClientRect();
    ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
    ctx.stroke();
  };

  const stopDrawing = () => {
    setIsDrawing(false);
  };

  return (
    <div
      id={`pdf-page-${pageNum}`}
      className="pdf-page-container"
      onMouseUp={onMouseUpSelection}
    >
      <div className="page-number-badge">Trang {pageNum}</div>
      <canvas ref={canvasRef} className="pdf-render-canvas" />
      <div
        ref={textLayerRef}
        className={`pdf-text-layer ${activeTool === 'highlight' ? 'highlight-active' : ''}`}
      />
      <canvas
        ref={drawingCanvasRef}
        className={`drawing-canvas ${activeTool === 'pen' ? 'pen-active' : ''}`}
        onMouseDown={startDrawing}
        onMouseMove={draw}
        onMouseUp={stopDrawing}
        onMouseLeave={stopDrawing}
      />
    </div>
  );
}

function App() {
  // Active PDF & Document State
  const [currentFileId, setCurrentFileId] = useState(null);
  const [pdfDoc, setPdfDoc] = useState(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(0);
  const [zoomScale, setZoomScale] = useState(1.0);
  const [isUploading, setIsUploading] = useState(false);

  // Internal Text Storage for AI
  const [extractedPagesText, setExtractedPagesText] = useState([]);
  const [fullText, setFullText] = useState('');

  // Highlight & Chat States
  const [highlightedText, setHighlightedText] = useState('');
  const [question, setQuestion] = useState('');
  const [activeTool, setActiveTool] = useState('read'); // 'read', 'pen', 'highlight'
  const [files, setFiles] = useState([]);
  const [chatHistory, setChatHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(false);

  // Quiz State
  const [showQuizModal, setShowQuizModal] = useState(false);
  const [isGeneratingQuiz, setIsGeneratingQuiz] = useState(false);
  const [quizQuestions, setQuizQuestions] = useState([]);
  const [userAnswers, setUserAnswers] = useState({});

  // API Key Settings State
  const [openrouterKey] = useState(() => localStorage.getItem('vlearn_openrouter_key') || '');
  const [openrouterModel] = useState(() => localStorage.getItem('vlearn_openrouter_model') || 'google/gemini-2.0-flash-001');

  // Refs
  const viewportRef = useRef(null);
  const fileInputRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);

  // Handle PDF Upload
  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    setIsUploading(true);

    if (file.name.toLowerCase().endsWith('.pdf')) {
      try {
        if (window.pdfjsLib) {
          window.pdfjsLib.GlobalWorkerOptions.workerSrc =
            'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
        } else {
          throw new Error('Thư viện PDF.js chưa tải xong.');
        }

        const arrayBuffer = await file.arrayBuffer();
        const pdf = await window.pdfjsLib.getDocument({ data: arrayBuffer }).promise;

        const extractedTexts = [];
        let combinedText = '';

        for (let i = 1; i <= pdf.numPages; i++) {
          const page = await pdf.getPage(i);
          const textContent = await page.getTextContent();
          const pageText = textContent.items.map((item) => item.str).join(' ');
          extractedTexts.push(pageText);
          combinedText += `--- [Trang ${i}/${pdf.numPages}] ---\n${pageText}\n\n`;
        }

        const newFileId = Date.now().toString() + Math.random().toString(36).substring(2, 5);
        const newFileItem = {
          id: newFileId,
          name: file.name,
          pdfDoc: pdf,
          totalPages: pdf.numPages,
          extractedPagesText: extractedTexts,
          fullText: combinedText.trim(),
        };

        setFiles((prev) => [newFileItem, ...prev]);
        setCurrentFileId(newFileId);
        setPdfDoc(pdf);
        setTotalPages(pdf.numPages);
        setCurrentPage(1);
        setExtractedPagesText(extractedTexts);
        setFullText(combinedText.trim());
        setHighlightedText('');
      } catch (err) {
        alert('Lỗi đọc file PDF: ' + err.message);
      } finally {
        setIsUploading(false);
      }
    } else {
      // Text file fallback
      const reader = new FileReader();
      reader.onload = (event) => {
        const text = event.target.result;
        const newFileId = Date.now().toString() + Math.random().toString(36).substring(2, 5);
        const newFileItem = {
          id: newFileId,
          name: file.name,
          pdfDoc: null,
          totalPages: 1,
          extractedPagesText: [text],
          fullText: text,
        };

        setFiles((prev) => [newFileItem, ...prev]);
        setCurrentFileId(newFileId);
        setFullText(text);
        setExtractedPagesText([text]);
        setPdfDoc(null);
        setTotalPages(1);
        setCurrentPage(1);
        setHighlightedText('');
        setIsUploading(false);
      };
      reader.readAsText(file);
    }
  };

  // Switch between uploaded files in left sidebar
  const handleSelectFile = (fileId) => {
    const targetFile = files.find((f) => f.id === fileId);
    if (!targetFile) return;

    setCurrentFileId(fileId);
    setPdfDoc(targetFile.pdfDoc);
    setTotalPages(targetFile.totalPages);
    setExtractedPagesText(targetFile.extractedPagesText);
    setFullText(targetFile.fullText);
    setCurrentPage(1);
    setHighlightedText('');

    if (viewportRef.current) {
      viewportRef.current.scrollTop = 0;
    }
  };

  // Smooth scroll to target page
  const scrollToPage = (pageNum) => {
    if (pageNum < 1 || pageNum > totalPages) return;
    setCurrentPage(pageNum);
    const pageEl = document.getElementById(`pdf-page-${pageNum}`);
    if (pageEl) {
      pageEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const handlePrevPage = () => scrollToPage(currentPage - 1);
  const handleNextPage = () => scrollToPage(currentPage + 1);

  // Zooming
  const handleZoomIn = () => setZoomScale((prev) => Math.min(prev + 0.2, 2.5));
  const handleZoomOut = () => setZoomScale((prev) => Math.max(prev - 0.2, 0.5));
  const handleZoomReset = () => setZoomScale(1.0);

  // Auto-update currentPage badge based on scrolling position inside viewport
  const handleViewportScroll = () => {
    if (!viewportRef.current || totalPages <= 1) return;

    const viewportTop = viewportRef.current.scrollTop;
    const viewportHeight = viewportRef.current.clientHeight;
    const viewportMiddle = viewportTop + viewportHeight / 3;

    for (let i = 1; i <= totalPages; i++) {
      const pageEl = document.getElementById(`pdf-page-${i}`);
      if (pageEl) {
        const pageTop = pageEl.offsetTop - viewportRef.current.offsetTop;
        const pageBottom = pageTop + pageEl.offsetHeight;

        if (pageTop <= viewportMiddle && pageBottom >= viewportMiddle) {
          setCurrentPage(i);
          break;
        }
      }
    }
  };

  // Capture selection from TextLayer, ignore selections from UI panels
  const handleMouseUpSelection = () => {
    const selection = window.getSelection();
    if (!selection) return;

    const text = selection.toString().trim();
    if (text.length > 0) {
      const node = selection.anchorNode;
      if (node) {
        const parent = node.parentElement;
        if (
          parent &&
          (parent.closest('.highlight-status-bar') ||
            parent.closest('.tutor-panel') ||
            parent.closest('.sidebar') ||
            parent.closest('.quiz-modal-overlay'))
        ) {
          return;
        }
      }
      setHighlightedText(text);
    }
  };

  // Chat Submission
  const handleSend = async (e) => {
    e.preventDefault();
    if (!question.trim()) return;

    const currentPageText = extractedPagesText[currentPage - 1] || fullText || '';
    const selectedText = highlightedText;

    const userMsg = question;
    setChatHistory((prev) => [
      ...prev,
      {
        role: 'user',
        content: userMsg,
        context: selectedText ? `Bôi đen: "${selectedText}"` : `Slide Trang ${currentPage}`,
      },
    ]);

    setQuestion('');
    setHighlightedText('');
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slide_text: `[Đang xem Trang ${currentPage}/${totalPages}]\n${currentPageText}\n\n[Toàn bộ bài giảng]:\n${fullText}`,
          highlighted_text: selectedText || 'Không có đoạn bôi đen',
          question: userMsg,
          openrouter_key: openrouterKey.trim() || undefined,
          openrouter_model: openrouterModel.trim() || undefined,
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

  // Quiz Generation Handler
  const handleGenerateQuiz = async (numQ = 3) => {
    if (!extractedPagesText.length && !fullText) {
      alert('Vui lòng upload slide PDF trước khi tạo Quiz.');
      return;
    }

    const slideContent = extractedPagesText[currentPage - 1] || fullText;
    setIsGeneratingQuiz(true);
    setShowQuizModal(true);
    setUserAnswers({});
    setQuizQuestions([]);

    try {
      const response = await fetch('http://localhost:8000/api/quiz', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slide_text: `[Nội dung slide Trang ${currentPage}/${totalPages}]:\n${slideContent}\n\n[Tài liệu bài giảng tổng quan]:\n${fullText}`,
          num_questions: numQ,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || 'Lỗi tạo Quiz');
      }
      setQuizQuestions(data.questions || []);
    } catch (err) {
      alert('Lỗi tạo Quiz: ' + err.message);
    } finally {
      setIsGeneratingQuiz(false);
    }
  };

  const handleSelectAnswer = (qIdx, optIdx) => {
    setUserAnswers((prev) => ({
      ...prev,
      [qIdx]: optIdx,
    }));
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
            <div className="module-title">▼ Slide đã tải lên ({files.length})</div>
            <div className="file-list">
              {files.length === 0 ? (
                <div className="empty-files">Chưa có tài liệu nào. Bấm nút Upload ở trên.</div>
              ) : (
                files.map((file) => (
                  <div
                    key={file.id}
                    className={`file-item ${file.id === currentFileId ? 'active-file' : ''}`}
                    onClick={() => handleSelectFile(file.id)}
                    title={file.name}
                  >
                    <span className="icon">📄</span> {file.name}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 2. Giữa - Genuine Continuous PDF Viewer */}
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
            <button
              className="tool-btn quiz-btn"
              onClick={() => handleGenerateQuiz(3)}
              disabled={isUploading || isGeneratingQuiz}
              title="Tự động tạo bộ câu hỏi trắc nghiệm từ slide"
            >
              🎯 Tạo Quiz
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
        </div>

        <div className="slide-container">
          {isUploading ? (
            <div className="loading-overlay">
              <div className="spinner"></div>
              <p>⏳ Đang tải và khởi tạo slide PDF gốc, vui lòng chờ...</p>
            </div>
          ) : (
            <div
              ref={viewportRef}
              className="pdf-viewport-wrapper"
              onScroll={handleViewportScroll}
            >
              {pdfDoc ? (
                Array.from({ length: totalPages }, (_, i) => i + 1).map((pageNum) => (
                  <PdfPageItem
                    key={`${currentFileId}-page-${pageNum}`}
                    pageNum={pageNum}
                    pdfDoc={pdfDoc}
                    zoomScale={zoomScale}
                    activeTool={activeTool}
                    onMouseUpSelection={handleMouseUpSelection}
                    isDrawing={isDrawing}
                    setIsDrawing={setIsDrawing}
                  />
                ))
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

          {highlightedText && (
            <div className="highlight-status-bar">
              <div className="highlight-text-content">
                <strong>Đang chọn ngữ cảnh (Bôi đen):</strong> "{highlightedText}"
              </div>
              <button
                className="clear-highlight-btn"
                onClick={() => setHighlightedText('')}
                title="Xóa bôi đen"
              >
                ✕ Xóa bôi đen
              </button>
            </div>
          )}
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
                <div className="msg-content">{msg.content}</div>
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

      {/* 4. Quiz Modal */}
      {showQuizModal && (
        <div className="quiz-modal-overlay" onClick={() => setShowQuizModal(false)}>
          <div className="quiz-modal-container" onClick={(e) => e.stopPropagation()}>
            <div className="quiz-modal-header">
              <div className="quiz-title">
                <span className="icon">🎯</span>
                <div>
                  <strong>Quiz Trắc Nghiệm Bài Học</strong>
                  <div className="quiz-subtext">Sinh tự động bởi AI dựa trên kiến thức Slide Trang {currentPage}</div>
                </div>
              </div>
              <button className="close-modal-btn" onClick={() => setShowQuizModal(false)}>✕</button>
            </div>

            <div className="quiz-modal-body">
              {isGeneratingQuiz ? (
                <div className="quiz-loading">
                  <div className="spinner"></div>
                  <p>🤖 AI đang phân tích slide bài giảng và thiết kế bộ câu hỏi trắc nghiệm...</p>
                </div>
              ) : quizQuestions.length === 0 ? (
                <div className="empty-quiz">Chưa sinh được câu hỏi. Vui lòng bấm "Tạo bộ Quiz khác" để thử lại.</div>
              ) : (
                <div className="quiz-questions-list">
                  {quizQuestions.map((q, qIdx) => {
                    const selectedOpt = userAnswers[qIdx];
                    const isAnswered = selectedOpt !== undefined;
                    const isCorrect = isAnswered && selectedOpt === q.correct_index;

                    return (
                      <div key={qIdx} className="quiz-card">
                        <div className="quiz-question-text">
                          <span className="q-number">Câu {qIdx + 1}:</span> {q.question}
                        </div>

                        <div className="quiz-options-grid">
                          {q.options.map((opt, optIdx) => {
                            let optClass = 'quiz-option';
                            if (isAnswered) {
                              if (optIdx === q.correct_index) {
                                optClass += ' correct';
                              } else if (optIdx === selectedOpt) {
                                optClass += ' wrong';
                              }
                            }

                            return (
                              <button
                                key={optIdx}
                                className={optClass}
                                onClick={() => handleSelectAnswer(qIdx, optIdx)}
                              >
                                <span className="opt-prefix">{String.fromCharCode(65 + optIdx)}.</span> {opt}
                              </button>
                            );
                          })}
                        </div>

                        {isAnswered && (
                          <div className={`quiz-explanation ${isCorrect ? 'exp-correct' : 'exp-wrong'}`}>
                            <strong>{isCorrect ? '✅ Chính xác!' : '❌ Chưa chính xác.'}</strong> {q.explanation}
                          </div>
                        )}
                      </div>
                    );
                  })}

                  {/* Score summary banner when all answered */}
                  {Object.keys(userAnswers).length === quizQuestions.length && quizQuestions.length > 0 && (
                    <div className="quiz-score-banner">
                      🏆 Bạn đã hoàn thành Quiz! Kết quả: {' '}
                      <strong>
                        {quizQuestions.filter((q, idx) => userAnswers[idx] === q.correct_index).length} / {quizQuestions.length}
                      </strong> câu đúng.
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="quiz-modal-footer">
              <button className="btn-secondary" onClick={() => handleGenerateQuiz(3)} disabled={isGeneratingQuiz}>
                🔄 Tạo bộ Quiz mới
              </button>
              <button className="btn-primary" onClick={() => setShowQuizModal(false)}>
                Đóng
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
