import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './App.css';

const DEFAULT_PANEL_WIDTHS = { left: 260, right: 340 };
const MIN_PANEL_WIDTHS = { left: 180, center: 360, right: 260 };
const RESIZE_HANDLE_WIDTH = 10;
const KEYBOARD_RESIZE_STEP = 16;

const clamp = (value, min, max) => Math.min(Math.max(value, min), max);

const getAvailablePanelWidth = (container) => {
  if (!container) return 0;

  const styles = window.getComputedStyle(container);
  const horizontalPadding =
    Number.parseFloat(styles.paddingLeft) + Number.parseFloat(styles.paddingRight);

  return container.clientWidth - horizontalPadding - RESIZE_HANDLE_WIDTH * 2;
};

const fitPanelWidths = (widths, container) => {
  const availableWidth = getAvailablePanelWidth(container);
  const maxSidePanelsWidth = availableWidth - MIN_PANEL_WIDTHS.center;

  if (
    availableWidth <= 0 ||
    maxSidePanelsWidth < MIN_PANEL_WIDTHS.left + MIN_PANEL_WIDTHS.right
  ) {
    return widths;
  }

  let left = Math.max(widths.left, MIN_PANEL_WIDTHS.left);
  let right = Math.max(widths.right, MIN_PANEL_WIDTHS.right);
  const overflow = left + right - maxSidePanelsWidth;

  if (overflow <= 0) return { left, right };

  const leftCapacity = left - MIN_PANEL_WIDTHS.left;
  const rightCapacity = right - MIN_PANEL_WIDTHS.right;
  const totalCapacity = leftCapacity + rightCapacity;

  if (totalCapacity <= 0) return { left, right };

  const leftReduction = Math.min(
    leftCapacity,
    overflow * (leftCapacity / totalCapacity),
  );
  left -= leftReduction;
  right -= Math.min(rightCapacity, overflow - leftReduction);

  return { left, right };
};

const getSavedPanelWidth = (key, fallback) => {
  const savedWidth = Number.parseFloat(localStorage.getItem(key));
  return Number.isFinite(savedWidth) && savedWidth > 0 ? savedWidth : fallback;
};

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
  const [quizStep, setQuizStep] = useState('config'); // 'config', 'loading', 'questions'
  const [numQuestions, setNumQuestions] = useState(5);
  const [difficulty, setDifficulty] = useState('Trung bình');
  const [quizQuestions, setQuizQuestions] = useState([]);
  const [userAnswers, setUserAnswers] = useState({});

  // API Key Settings State
  const [openrouterKey] = useState(() => localStorage.getItem('vlearn_openrouter_key') || '');
  const [openrouterModel] = useState(() => localStorage.getItem('vlearn_openrouter_model') || 'google/gemini-2.0-flash-001');

  // Refs
  const containerRef = useRef(null);
  const viewportRef = useRef(null);
  const fileInputRef = useRef(null);
  const resizeStateRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);
  const [panelWidths, setPanelWidths] = useState(() => ({
    left: getSavedPanelWidth('vlearn_left_panel_width', DEFAULT_PANEL_WIDTHS.left),
    right: getSavedPanelWidth('vlearn_right_panel_width', DEFAULT_PANEL_WIDTHS.right),
  }));

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return undefined;

    const keepPanelsInViewport = () => {
      setPanelWidths((currentWidths) => fitPanelWidths(currentWidths, container));
    };

    keepPanelsInViewport();
    const resizeObserver = new ResizeObserver(keepPanelsInViewport);
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
      document.body.classList.remove('is-resizing-panels');
    };
  }, []);

  useEffect(() => {
    localStorage.setItem('vlearn_left_panel_width', String(Math.round(panelWidths.left)));
    localStorage.setItem('vlearn_right_panel_width', String(Math.round(panelWidths.right)));
  }, [panelWidths]);

  const resizePanel = (side, boundaryDelta, startingWidths) => {
    const availableWidth = getAvailablePanelWidth(containerRef.current);
    if (availableWidth <= 0) return;

    setPanelWidths(() => {
      if (side === 'left') {
        const maxLeftWidth = Math.max(
          MIN_PANEL_WIDTHS.left,
          availableWidth - startingWidths.right - MIN_PANEL_WIDTHS.center,
        );

        return {
          ...startingWidths,
          left: clamp(
            startingWidths.left + boundaryDelta,
            MIN_PANEL_WIDTHS.left,
            maxLeftWidth,
          ),
        };
      }

      const maxRightWidth = Math.max(
        MIN_PANEL_WIDTHS.right,
        availableWidth - startingWidths.left - MIN_PANEL_WIDTHS.center,
      );

      return {
        ...startingWidths,
        right: clamp(
          startingWidths.right - boundaryDelta,
          MIN_PANEL_WIDTHS.right,
          maxRightWidth,
        ),
      };
    });
  };

  const handleResizeStart = (event, side) => {
    if (event.button !== 0) return;

    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    resizeStateRef.current = {
      side,
      pointerId: event.pointerId,
      startX: event.clientX,
      startingWidths: panelWidths,
    };
    document.body.classList.add('is-resizing-panels');
  };

  const handleResizeMove = (event) => {
    const resizeState = resizeStateRef.current;
    if (!resizeState || resizeState.pointerId !== event.pointerId) return;

    resizePanel(
      resizeState.side,
      event.clientX - resizeState.startX,
      resizeState.startingWidths,
    );
  };

  const handleResizeEnd = (event) => {
    const resizeState = resizeStateRef.current;
    if (!resizeState || resizeState.pointerId !== event.pointerId) return;

    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }

    resizeStateRef.current = null;
    document.body.classList.remove('is-resizing-panels');
  };

  const handleResizeKeyDown = (event, side) => {
    if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;

    event.preventDefault();
    const boundaryDelta =
      event.key === 'ArrowRight' ? KEYBOARD_RESIZE_STEP : -KEYBOARD_RESIZE_STEP;
    resizePanel(side, boundaryDelta, panelWidths);
  };

  const resetPanelWidth = (side) => {
    const resetWidths = {
      ...panelWidths,
      [side]: DEFAULT_PANEL_WIDTHS[side],
    };
    setPanelWidths(fitPanelWidths(resetWidths, containerRef.current));
  };

  const getPanelMaxWidth = (side) => {
    const availableWidth = getAvailablePanelWidth(containerRef.current);
    const otherPanelWidth = side === 'left' ? panelWidths.right : panelWidths.left;
    if (availableWidth <= 0) {
      return Math.max(MIN_PANEL_WIDTHS[side], Math.round(panelWidths[side]));
    }

    return Math.round(
      Math.max(
        MIN_PANEL_WIDTHS[side],
        availableWidth - otherPanelWidth - MIN_PANEL_WIDTHS.center,
      ),
    );
  };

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

  // Open Quiz Modal Configuration
  const handleOpenQuizConfig = () => {
    if (!extractedPagesText.length && !fullText) {
      alert('Vui lòng upload slide PDF trước khi tạo Quiz.');
      return;
    }
    setQuizStep('config');
    setShowQuizModal(true);
    setUserAnswers({});
    setQuizQuestions([]);
  };

  // Quiz Generation Handler
  const handleGenerateQuiz = async () => {
    const slideContent = extractedPagesText[currentPage - 1] || fullText;
    setQuizStep('loading');
    setUserAnswers({});
    setQuizQuestions([]);

    try {
      const response = await fetch('http://localhost:8000/api/quiz', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          slide_text: `[Nội dung slide Trang ${currentPage}/${totalPages}]:\n${slideContent}\n\n[Tài liệu bài giảng tổng quan]:\n${fullText}`,
          num_questions: numQuestions,
          difficulty: difficulty,
        }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || 'Lỗi tạo Quiz');
      }
      setQuizQuestions(data.questions || []);
      setQuizStep('questions');
    } catch (err) {
      alert('Lỗi tạo Quiz: ' + err.message);
      setQuizStep('config');
    }
  };

  const handleSelectAnswer = (qIdx, optIdx) => {
    setUserAnswers((prev) => ({
      ...prev,
      [qIdx]: optIdx,
    }));
  };

  // Calculate score rating
  const getScoreRating = (correctCount, totalCount) => {
    if (totalCount === 0) return { percent: 0, text: '' };
    const pct = Math.round((correctCount / totalCount) * 100);
    let ratingText = '';
    if (pct === 100) ratingText = 'Xuất sắc! Bạn đã nắm vững 100% nội dung bài học.';
    else if (pct >= 80) ratingText = 'Giỏi! Bạn hiểu rất tốt nội dung bài giảng.';
    else if (pct >= 50) ratingText = 'Đạt! Bạn cần đọc lại thêm một số đoạn kiến thức.';
    else ratingText = 'Cần cố gắng! Hãy xem lại tài liệu slide bài giảng.';

    return { percent: pct, text: ratingText };
  };

  return (
    <div className="vlearn-container" ref={containerRef}>
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileUpload}
        accept=".pdf,.txt,.md,.json"
        style={{ display: 'none' }}
      />

      {/* 1. Sidebar Trái */}
      <div className="sidebar" style={{ width: `${panelWidths.left}px` }}>
        <div className="sidebar-header">
          Học liệu môn học
          <div className="sub-text">Chương, slide và tài liệu đã upload</div>
        </div>

        <div className="upload-section">
          <button className="upload-btn" onClick={() => fileInputRef.current.click()} disabled={isUploading}>
            {isUploading ? 'Đang tải PDF...' : 'Upload Slide PDF (.pdf)'}
          </button>
        </div>

        <div className="module-list">
          <div className="module-item active-module">
            <div className="module-title">Slide đã tải lên ({files.length})</div>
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
                    {file.name}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 2. Giữa - Genuine Continuous PDF Viewer */}
      <div
        className="resize-handle"
        role="separator"
        aria-label="Thay đổi kích thước khu vực học liệu"
        aria-orientation="vertical"
        aria-valuemin={MIN_PANEL_WIDTHS.left}
        aria-valuemax={getPanelMaxWidth('left')}
        aria-valuenow={Math.round(panelWidths.left)}
        tabIndex={0}
        title="Kéo để đổi kích thước · Nhấp đúp để đặt lại"
        onPointerDown={(event) => handleResizeStart(event, 'left')}
        onPointerMove={handleResizeMove}
        onPointerUp={handleResizeEnd}
        onPointerCancel={handleResizeEnd}
        onLostPointerCapture={handleResizeEnd}
        onKeyDown={(event) => handleResizeKeyDown(event, 'left')}
        onDoubleClick={() => resetPanelWidth('left')}
      />

      <div className="document-viewer">
        <div className="toolbar">
          <div className="tool-group">
            <button
              className={`tool-btn ${activeTool === 'read' ? 'active' : ''}`}
              onClick={() => setActiveTool('read')}
            >
              Đọc
            </button>
            <button
              className={`tool-btn ${activeTool === 'pen' ? 'active' : ''}`}
              onClick={() => setActiveTool('pen')}
            >
              Bút vẽ
            </button>
            <button
              className={`tool-btn ${activeTool === 'highlight' ? 'active' : ''}`}
              onClick={() => setActiveTool('highlight')}
            >
              Highlight
            </button>
            <button
              className="tool-btn quiz-btn"
              onClick={handleOpenQuizConfig}
              disabled={isUploading}
              title="Tự động tạo bộ câu hỏi trắc nghiệm từ slide"
            >
              Tạo Quiz
            </button>
          </div>

          {/* Navigation Controls */}
          <div className="pagination-controls">
            <button className="page-nav-btn" onClick={handlePrevPage} disabled={currentPage <= 1}>
              Trước
            </button>
            <span className="page-indicator">
              Trang {totalPages > 0 ? currentPage : 0} / {totalPages}
            </span>
            <button className="page-nav-btn" onClick={handleNextPage} disabled={currentPage >= totalPages || totalPages === 0}>
              Sau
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
              <p>Đang tải và khởi tạo slide PDF gốc, vui lòng chờ...</p>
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
                  Bấm nút <strong>"Upload Slide PDF"</strong> ở thanh bên trái để xem slide gốc.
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
                Xóa bôi đen
              </button>
            </div>
          )}
        </div>
      </div>

      {/* 3. Phải - AI Tutor Chat */}
      <div
        className="resize-handle"
        role="separator"
        aria-label="Thay đổi kích thước khu vực trợ lý AI"
        aria-orientation="vertical"
        aria-valuemin={MIN_PANEL_WIDTHS.right}
        aria-valuemax={getPanelMaxWidth('right')}
        aria-valuenow={Math.round(panelWidths.right)}
        tabIndex={0}
        title="Kéo để đổi kích thước · Nhấp đúp để đặt lại"
        onPointerDown={(event) => handleResizeStart(event, 'right')}
        onPointerMove={handleResizeMove}
        onPointerUp={handleResizeEnd}
        onPointerCancel={handleResizeEnd}
        onLostPointerCapture={handleResizeEnd}
        onKeyDown={(event) => handleResizeKeyDown(event, 'right')}
        onDoubleClick={() => resetPanelWidth('right')}
      />

      <div className="tutor-panel" style={{ width: `${panelWidths.right}px` }}>
        <div className="tutor-header">
          <div className="tutor-title">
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
                  {msg.role === 'ai' ? (
                    <ReactMarkdown
                      remarkPlugins={[remarkGfm]}
                      components={{
                        a: ({ children, ...props }) => (
                          <a {...props} target="_blank" rel="noreferrer">
                            {children}
                          </a>
                        ),
                      }}
                    >
                      {msg.content}
                    </ReactMarkdown>
                  ) : (
                    msg.content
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
            Gửi
          </button>
        </form>
      </div>

      {/* 4. Quiz Modal */}
      {showQuizModal && (
        <div className="quiz-modal-overlay" onClick={() => setShowQuizModal(false)}>
          <div className="quiz-modal-container" onClick={(e) => e.stopPropagation()}>
            <div className="quiz-modal-header">
              <div className="quiz-title">
                <div>
                  <strong>Quiz Trắc Nghiệm Bài Học</strong>
                  <div className="quiz-subtext">Sinh tự động bởi AI từ Trang {currentPage}</div>
                </div>
              </div>
              <button className="close-modal-btn" onClick={() => setShowQuizModal(false)}>Đóng</button>
            </div>

            <div className="quiz-modal-body">
              {quizStep === 'config' && (
                <div className="quiz-config-panel">
                  <h3>Tùy chọn cấu hình bài Quiz</h3>
                  <p className="config-desc">Chọn mức độ khó và số lượng câu hỏi bạn muốn AI tự động tạo từ slide bài giảng:</p>

                  <div className="config-group">
                    <label className="config-label">Mức độ khó:</label>
                    <div className="option-button-group">
                      {['Dễ', 'Trung bình', 'Khó', 'Rất khó'].map((d) => (
                        <button
                          key={d}
                          className={`config-btn ${difficulty === d ? 'active' : ''}`}
                          onClick={() => setDifficulty(d)}
                        >
                          {d}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="config-group">
                    <label className="config-label">Số lượng câu hỏi:</label>
                    <div className="option-button-group">
                      {[3, 5, 10].map((n) => (
                        <button
                          key={n}
                          className={`config-btn ${numQuestions === n ? 'active' : ''}`}
                          onClick={() => setNumQuestions(n)}
                        >
                          {n} câu
                        </button>
                      ))}
                    </div>
                  </div>

                  <button className="btn-start-quiz" onClick={handleGenerateQuiz}>
                    Bắt đầu tạo và làm Quiz
                  </button>
                </div>
              )}

              {quizStep === 'loading' && (
                <div className="quiz-loading">
                  <div className="spinner"></div>
                  <p>AI đang phân tích slide bài giảng và thiết kế {numQuestions} câu hỏi mức độ "{difficulty}"...</p>
                </div>
              )}

              {quizStep === 'questions' && (
                <div className="quiz-questions-list">
                  {quizQuestions.length === 0 ? (
                    <div className="empty-quiz">Chưa sinh được câu hỏi. Vui lòng bấm thử lại.</div>
                  ) : (
                    quizQuestions.map((q, qIdx) => {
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
                              <strong>{isCorrect ? 'Chính xác!' : 'Chưa chính xác.'}</strong> {q.explanation}
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}

                  {/* Score breakdown & rating banner */}
                  {Object.keys(userAnswers).length === quizQuestions.length && quizQuestions.length > 0 && (
                    <div className="quiz-score-card">
                      <div className="score-title">BẢNG KẾT QUẢ VÀ CHẤM ĐIỂM</div>
                      {(() => {
                        const correctCount = quizQuestions.filter((q, idx) => userAnswers[idx] === q.correct_index).length;
                        const rating = getScoreRating(correctCount, quizQuestions.length);
                        return (
                          <div className="score-details">
                            <div className="score-big">{rating.percent}%</div>
                            <div className="score-count">Số câu đúng: {correctCount} / {quizQuestions.length} câu</div>
                            <div className="score-rating-text">{rating.text}</div>
                          </div>
                        );
                      })()}
                    </div>
                  )}
                </div>
              )}
            </div>

            <div className="quiz-modal-footer">
              {quizStep === 'questions' ? (
                <>
                  <button className="btn-secondary" onClick={() => setQuizStep('config')}>
                    Đổi cấu hình Quiz
                  </button>
                  <button className="btn-primary" onClick={handleGenerateQuiz}>
                    Tạo lại bộ Quiz mới
                  </button>
                </>
              ) : (
                <button className="btn-secondary" onClick={() => setShowQuizModal(false)}>
                  Hủy
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
