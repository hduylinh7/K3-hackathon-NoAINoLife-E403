import React, { useRef, useState, useCallback, useEffect } from 'react';

const PdfPage = ({ pdfDoc, pageNumber, zoomScale, activeTool, onHighlight, clearDrawingsTick }) => {
  const pdfCanvasRef = useRef(null);
  const textLayerRef = useRef(null);
  const drawingCanvasRef = useRef(null);
  const [isDrawing, setIsDrawing] = useState(false);

  const renderPage = useCallback(async () => {
    if (!pdfDoc) return;
    try {
      const page = await pdfDoc.getPage(pageNumber);
      const viewport = page.getViewport({ scale: zoomScale });

      const canvas = pdfCanvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        canvas.width = viewport.width;
        canvas.height = viewport.height;
        await page.render({ canvasContext: ctx, viewport }).promise;
      }

      const drawingCanvas = drawingCanvasRef.current;
      if (drawingCanvas) {
        drawingCanvas.width = viewport.width;
        drawingCanvas.height = viewport.height;
      }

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
      console.error(`Lỗi hiển thị trang ${pageNumber}:`, err);
    }
  }, [pdfDoc, pageNumber, zoomScale]);

  useEffect(() => {
    renderPage();
  }, [renderPage]);

  useEffect(() => {
    if (clearDrawingsTick > 0) {
      const canvas = drawingCanvasRef.current;
      if (canvas) {
        const ctx = canvas.getContext('2d');
        ctx.clearRect(0, 0, canvas.width, canvas.height);
      }
    }
  }, [clearDrawingsTick]);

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

  const stopDrawing = () => setIsDrawing(false);
  
  const handleMouseUp = () => {
    onHighlight();
    stopDrawing();
  };

  return (
    <div className="pdf-page-wrapper" style={{ position: 'relative', marginBottom: '20px', display: 'flex', justifyContent: 'center' }}>
      <div className="pdf-page-container" onMouseUp={handleMouseUp} onMouseLeave={stopDrawing}>
        <canvas ref={pdfCanvasRef} className="pdf-render-canvas" style={{ display: 'block' }} />
        <div ref={textLayerRef} className={`pdf-text-layer ${activeTool === 'highlight' ? 'highlight-active' : ''}`} />
        <canvas
          ref={drawingCanvasRef}
          className={`drawing-canvas ${activeTool === 'pen' ? 'pen-active' : ''}`}
          onMouseDown={startDrawing}
          onMouseMove={draw}
        />
      </div>
    </div>
  );
};

export default PdfPage;
