"""
Playwright utilities module - completely isolated from main app
This module handles all Playwright functionality separately to prevent import errors
"""

def get_playwright_sync():
    """Get sync_playwright with proper error handling"""
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError as e:
        print(f"Playwright not available: {e}")
        return None

def is_playwright_available():
    """Check if Playwright is available"""
    try:
        from playwright.sync_api import sync_playwright
        return True
    except ImportError:
        return False

def generate_pdf_with_playwright(url, cover_html, print_css, session_cookie=None):
    """Generate PDF using Playwright - completely isolated function"""
    try:
        from playwright.sync_api import sync_playwright
        
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context()
            page = context.new_page()
            
            if session_cookie:
                context.add_cookies([{
                    'name': 'session',
                    'value': session_cookie,
                    'domain': '127.0.0.1',
                    'path': '/',
                    'httpOnly': True,
                    'secure': False
                }])
            
            # Set a large viewport to simulate a wide screen and avoid content cutoff
            page.set_viewport_size({"width": 1800, "height": 1400})
            page.goto(url)
            
            try:
                page.wait_for_selector('.results-container', timeout=20000)
            except Exception as e:
                page.screenshot(path='playwright_debug_failed_results.png')
                browser.close()
                raise Exception(f"Results page did not load. Screenshot saved as playwright_debug_failed_results.png. {str(e)}")
            
            # Inject print-specific CSS to remove overlays, fades, and ensure all data is visible
            page.add_style_tag(content="""
@media print {
  .fade, .modal-backdrop, .overlay, .faded, .dim, .blur, .background-fade, .backdrop, .modal, .modal-open, .modal-bg, .modal-overlay, .shadow, .veil, .disabled, .inactive, .loading, .spinner, .skeleton, .ghost, .ant-fade, .ant-modal-mask, .ant-modal-wrap, .ant-modal, .ant-modal-content, .ant-modal-root, .ant-modal-open, .ant-modal-body, .ant-modal-footer, .ant-modal-header, .ant-modal-title, .ant-modal-close, .ant-modal-confirm, .ant-modal-confirm-body, .ant-modal-confirm-btns, .ant-modal-confirm-content, .ant-modal-confirm-title, .ant-modal-confirm-icon, .ant-modal-confirm-btns, .ant-modal-confirm-btns .ant-btn, .ant-modal-confirm-btns .ant-btn-primary, .ant-modal-confirm-btns .ant-btn-dangerous, .ant-modal-confirm-btns .ant-btn-link, .ant-modal-confirm-btns .ant-btn-text, .ant-modal-confirm-btns .ant-btn-ghost, .ant-modal-confirm-btns .ant-btn-dashed, .ant-modal-confirm-btns .ant-btn-round, .ant-modal-confirm-btns .ant-btn-circle, .ant-modal-confirm-btns .ant-btn-circle-outline, .ant-modal-confirm-btns .ant-btn-loading, .ant-modal-confirm-btns .ant-btn-two-chinese-chars, .ant-modal-confirm-btns .ant-btn-block, .ant-modal-confirm-btns .ant-btn-danger, .ant-modal-confirm-btns .ant-btn-lg, .ant-modal-confirm-btns .ant-btn-sm, .ant-modal-confirm-btns .ant-btn-group, .ant-modal-confirm-btns .ant-btn-icon-only, .ant-modal-confirm-btns .ant-btn-background-ghost, .ant-modal-confirm-btns .ant-btn-primary, .ant-modal-confirm-btns .ant-btn-dangerous, .ant-modal-confirm-btns .ant-btn-link, .ant-modal-confirm-btns .ant-btn-text, .ant-modal-confirm-btns .ant-btn-ghost, .ant-modal-confirm-btns .ant-btn-dashed, .ant-modal-confirm-btns .ant-btn-round, .ant-modal-confirm-btns .ant-btn-circle, .ant-modal-confirm-btns .ant-btn-circle-outline, .ant-modal-confirm-btns .ant-btn-loading, .ant-modal-confirm-btns .ant-btn-two-chinese-chars, .ant-modal-confirm-btns .ant-btn-block, .ant-modal-confirm-btns .ant-btn-danger, .ant-modal-confirm-btns .ant-btn-lg, .ant-modal-confirm-btns .ant-btn-sm, .ant-modal-confirm-btns .ant-btn-group, .ant-modal-confirm-btns .ant-btn-icon-only, .ant-modal-confirm-btns .ant-btn-background-ghost {
    display: none !important;
    opacity: 0 !important;
    filter: none !important;
  }
  .results-container, .main-content, .property-images, .metrics, .charts, .property-metrics, .property-details, .property-summary, .property-info, .property-analytics, .property-photos, .property-gallery, .property-header, .property-main, .property-section, .property-content, .property-body, .property-panel, .property-card, .property-stats, .property-value, .property-rent, .property-caprate, .property-dscr, .property-id, .property-address, .property-title, .property-meta, .property-hero, .property-cover, .property-report, .property-report-cover, .property-report-header, .property-report-footer, .property-report-body, .property-report-content, .property-report-panel, .property-report-card, .property-report-stats, .property-report-value, .property-report-rent, .property-report-caprate, .property-report-dscr, .property-report-id, .property-report-address, .property-report-title, .property-report-meta, .property-report-hero, .property-report-cover {
    opacity: 1 !important;
    filter: none !important;
    background: none !important;
    box-shadow: none !important;
    margin-top: 0 !important;
    margin-bottom: 0 !important;
    padding-top: 0 !important;
    padding-bottom: 0 !important;
    page-break-before: avoid !important;
    page-break-after: avoid !important;
  }
  body, html {
    background: #fff !important;
    color: #222 !important;
  }
}
""")
            
            # Inject the cover page and print CSS using arguments to avoid curly brace issues
            page.evaluate("""
                ([coverHtml, printCss]) => {
                    if (!document.getElementById('hmh-cover')) {
                        var hmhCoverDiv = document.createElement('div');
                        hmhCoverDiv.innerHTML = coverHtml;
                        document.body.prepend(hmhCoverDiv);
                    }
                    if (!document.getElementById('hmh-print-css')) {
                        var hmhPrintStyle = document.createElement('style');
                        hmhPrintStyle.id = 'hmh-print-css';
                        hmhPrintStyle.innerHTML = printCss;
                        document.head.appendChild(hmhPrintStyle);
                    }
                }
            """, [cover_html, print_css])
            
            page.emulate_media(media="print")
            
            # Use Playwright's scale parameter as a final fallback
            pdf_bytes = page.pdf(format="A4", print_background=True, margin={"top": "0.5in", "bottom": "0.5in", "left": "0.5in", "right": "0.5in"}, scale=1)
            browser.close()
            
            return pdf_bytes
            
    except ImportError:
        raise Exception("Playwright not available - PDF export requires Playwright installation")
    except Exception as e:
        raise Exception(f"PDF generation failed: {str(e)}") 