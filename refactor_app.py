import re

with open('codebase/frontend/src/App.jsx', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Import PdfPage
content = content.replace("import './App.css';", "import PdfPage from './PdfPage';\nimport './App.css';")

# 2. Add clearDrawingsTick
content = content.replace("const [isDrawing, setIsDrawing] = useState(false);", "const [clearDrawingsTick, setClearDrawingsTick] = useState(0);")

# 3. Remove refs and renderCurrentPage
# Remove from `const pdfCanvasRef` to `}, [renderCurrentPage]);`
content = re.sub(r"const pdfCanvasRef = useRef\(null\);.*?}, \[renderCurrentPage\]\);", "", content, flags=re.DOTALL)

# 4. Remove drawing handlers
# Remove from `// Drawing Handlers` to `clearDrawingCanvas`
content = re.sub(r"// Drawing Handlers.*?const clearDrawingCanvas = \(\) => \{.*?\};\n\n", "", content, flags=re.DOTALL)

# Add handleClearDrawings
content = content.replace("  // Navigation\n", "  const handleClearDrawings = () => setClearDrawingsTick(prev => prev + 1);\n\n  // Navigation\n")

# 5. Fix handlePrevPage / handleNextPage
# Just remove clearDrawingCanvas calls
content = content.replace("clearDrawingCanvas();\n", "")

# 6. Replace clearDrawingCanvas in JSX
content = content.replace("clearDrawingCanvas", "handleClearDrawings")

# 7. Replace the PDF viewport wrapper content
old_viewport = """              {pdfDoc ? (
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
              ) :"""

new_viewport = """              {pdfDoc ? (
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
              ) :"""

content = content.replace(old_viewport, new_viewport)

# 8. Remove pagination controls since it's scrollable now
old_pagination = """          {/* Navigation Controls */}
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
          </div>"""

new_pagination = """          {/* Total Pages */}
          <div className="pagination-controls">
            <span className="page-indicator">
              Tổng số {totalPages} trang (Cuộn để xem)
            </span>
          </div>"""

content = content.replace(old_pagination, new_pagination)

# 9. Update the slide_text context
old_chat = "slide_text: `[Đang xem Trang ${currentPage}/${totalPages}]\\n${currentPageText}\\n\\n[Toàn bộ bài giảng]:\\n${fullText}`,"
new_chat = "slide_text: `[Toàn bộ bài giảng]:\\n${fullText}`,"
content = content.replace(old_chat, new_chat)

with open('codebase/frontend/src/App.jsx', 'w', encoding='utf-8') as f:
    f.write(content)
print("Done")
