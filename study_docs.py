from __future__ import annotations

import base64
import html
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STUDY_DOCS_DIR = BASE_DIR / "data" / "study_docs"
ASSETS_DIR = STUDY_DOCS_DIR / "assets"
IMAGES_DIR = BASE_DIR / "data" / "images"

STUDY_DOCS: list[dict[str, str]] = [
    {
        "id": "chuong_1",
        "short_label": "Chương 1",
        "title": "Chương 1: Tổng quan Hệ Cơ Sở Dữ Liệu (Database Systems Overview)",
        "filename": "chuong_1.html",
        "weight": "5 / 50 câu (1.0 điểm)",
    },
    {
        "id": "chuong_2",
        "short_label": "Chương 2",
        "title": "Chương 2: Mô hình Thực thể – Mối kết hợp (ER) & Mở rộng (EER)",
        "filename": "chuong_2.html",
        "weight": "10 / 50 câu (2.0 điểm)",
    },
    {
        "id": "chuong_3",
        "short_label": "Chương 3",
        "title": "Chương 3: Mô hình Quan hệ, Ánh xạ ER/EER & Đại số Quan hệ",
        "filename": "chuong_3.html",
        "weight": "8 / 50 câu (1.6 điểm)",
    },
    {
        "id": "chuong_4",
        "short_label": "Chương 4",
        "title": "Chương 4: Structured Query Language (SQL) & Advanced SQL (T-SQL / MSSQL)",
        "filename": "chuong_4.html",
        "weight": "15 / 50 câu (3.0 điểm)",
    },
    {
        "id": "chuong_5",
        "short_label": "Chương 5",
        "title": "Chương 5: Phụ thuộc hàm & Chuẩn hóa Cơ sở dữ liệu (Normalization)",
        "filename": "chuong_5.html",
        "weight": "6 / 50 câu (1.2 điểm)",
    },
    {
        "id": "chuong_6",
        "short_label": "Chương 6",
        "title": "Chương 6: Lưu trữ dữ liệu & Cấu trúc chỉ mục (Data Storage & Indexing)",
        "filename": "chuong_6.html",
        "weight": "2 / 50 câu (0.4 điểm)",
    },
    {
        "id": "chuong_7",
        "short_label": "Chương 7",
        "title": "Chương 7: Bảo mật Cơ sở dữ liệu (Database Security)",
        "filename": "chuong_7.html",
        "weight": "4 / 50 câu (0.8 điểm)",
    },
    {
        "id": "tong_hop_cheat_sheet",
        "short_label": "Tổng hợp",
        "title": "Cheat Sheet toàn khóa & Tra cứu nhanh SQL (T-SQL)",
        "filename": "tong_hop_cheat_sheet.html",
        "weight": "Tóm tắt toàn bộ HK261",
    },
]

STUDY_DOC_BY_ID: dict[str, dict[str, str]] = {doc["id"]: doc for doc in STUDY_DOCS}

_CSS_LINK_RE = re.compile(r'<link\s+[^>]*href="assets/style\.css"[^>]*>', re.IGNORECASE)
_JS_SCRIPT_RE = re.compile(
    r'<script\s+[^>]*src="assets/app\.js"[^>]*></script>',
    re.IGNORECASE,
)
_NAV_RE = re.compile(r'<nav\s+class="doc-nav"[^>]*>.*?</nav>', re.IGNORECASE | re.DOTALL)
_PAGER_RE = re.compile(r'<div\s+class="doc-pager"[^>]*>.*?</div>', re.IGNORECASE | re.DOTALL)
_STYLE_BLOCK_RE = re.compile(r"<style[^>]*>.*?</style>", re.IGNORECASE | re.DOTALL)
_SCRIPT_BLOCK_RE = re.compile(r"<script[^>]*>.*?</script>", re.IGNORECASE | re.DOTALL)
_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

_EMBEDDED_MOBILE_CSS = """
/* Embedded & iPhone 15 Safari Overrides (Pure Monochrome Dark Mode) */
html, body {
  max-width: 100%;
  overflow-x: hidden;
  background: #111111;
  color: #EDEDED;
  -webkit-text-size-adjust: 100%;
}

.table-wrap,
pre,
.ascii-diagram,
.katex-display {
  max-width: 100%;
  overflow-x: auto;
  overflow-y: hidden;
  -webkit-overflow-scrolling: touch;
}

.katex-display {
  padding: 6px 2px;
}

@media (max-width: 639px) {
  body {
    padding: 4px 0 24px 0;
  }

  .doc-sheet {
    max-width: 100%;
    border-left: none;
    border-right: none;
    padding: 18px 14px 28px;
  }

  .doc-footer {
    padding: 0 14px;
  }
}
""".strip()

_KATEX_LOAD_FALLBACK_JS = """
(function () {
  function runKatex() {
    if (typeof window.renderMathInElement === 'function') {
      window.renderMathInElement(document.body, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '$', right: '$', display: false },
          { left: '\\\\[', right: '\\\\]', display: true },
          { left: '\\\\(', right: '\\\\)', display: false }
        ],
        throwOnError: false
      });
    }
  }
  window.addEventListener('load', runKatex);
})();
""".strip()


def get_doc_meta(doc_id: str) -> dict[str, str]:
    if doc_id not in STUDY_DOC_BY_ID:
        raise ValueError(f"Unknown study doc id: {doc_id}")
    return STUDY_DOC_BY_ID[doc_id]


_IMG_SRC_RE = re.compile(r'src="assets/images/([^"]+)"', re.IGNORECASE)


def _inline_images_base64(markup: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        name = match.group(1)
        img_path = (IMAGES_DIR / name).resolve()
        if img_path.parent != IMAGES_DIR.resolve() or not img_path.is_file():
            return match.group(0)
        b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
        mime = "image/png" if img_path.suffix.lower() == ".png" else "image/jpeg"
        return f'src="data:{mime};base64,{b64}"'

    return _IMG_SRC_RE.sub(_replace, markup)


def _inline_html_file(filename: str, embedded: bool = True) -> str:
    raw_html = (STUDY_DOCS_DIR / filename).read_text(encoding="utf-8")
    css_text = (ASSETS_DIR / "style.css").read_text(encoding="utf-8")
    js_text = (ASSETS_DIR / "app.js").read_text(encoding="utf-8")

    # Combine base stylesheet with iPhone 15 embedded/standalone overflow rules.
    extra_css = f"\n\n{_EMBEDDED_MOBILE_CSS}" if embedded else (
        "\n\n.table-wrap, .table-scroll, pre, .ascii-diagram, .katex-display { "
        "max-width: 100%; overflow-x: auto; overflow-y: hidden; "
        "-webkit-overflow-scrolling: touch; }"
    )
    style_tag = f"<style>\n{css_text}{extra_css}\n</style>"
    script_tag = f"<script>\n{js_text}\n\n{_KATEX_LOAD_FALLBACK_JS}\n</script>"

    # Remove relative cross-page navigation & pager links so none break inside iframe/download.
    out = _NAV_RE.sub(lambda _: "", raw_html)
    out = _PAGER_RE.sub(lambda _: "", out)

    # Inline CSS, JS, and diagram PNGs as base64 data URIs using lambda to avoid regex escapes.
    out = _CSS_LINK_RE.sub(lambda _: style_tag, out)
    out = _JS_SCRIPT_RE.sub(lambda _: script_tag, out)
    out = _inline_images_base64(out)
    return out


def load_study_html(doc_id: str, embedded: bool = True) -> str:
    """Load a self-contained monochrome dark-mode HTML study guide document."""
    doc = get_doc_meta(doc_id)
    return _inline_html_file(doc["filename"], embedded=embedded)


def load_standalone_html_file(filename: str) -> str:
    """Load any HTML file in STUDY_DOCS_DIR (e.g. de_101.html) as standalone offline HTML."""
    path = (STUDY_DOCS_DIR / filename).resolve()
    if path.parent != STUDY_DOCS_DIR.resolve() or not path.is_file():
        raise ValueError(f"HTML file not found in study_docs: {filename}")
    return _inline_html_file(path.name, embedded=False)


def _extract_plain_text(doc_id: str) -> str:
    doc = get_doc_meta(doc_id)
    raw_html = (STUDY_DOCS_DIR / doc["filename"]).read_text(encoding="utf-8")
    cleaned = _NAV_RE.sub(lambda _: " ", raw_html)
    cleaned = _PAGER_RE.sub(lambda _: " ", cleaned)
    cleaned = _STYLE_BLOCK_RE.sub(lambda _: " ", cleaned)
    cleaned = _SCRIPT_BLOCK_RE.sub(lambda _: " ", cleaned)
    cleaned = _TAG_RE.sub(lambda _: " ", cleaned)
    cleaned = html.unescape(cleaned)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def search_study_docs(keyword: str, snippet_len: int = 160) -> list[dict[str, str]]:
    """Case-insensitive substring search across all 8 study documents."""
    kw = keyword.strip()
    if not kw:
        return []
    kw_lower = kw.lower()
    results: list[dict[str, str]] = []
    for doc in STUDY_DOCS:
        text = _extract_plain_text(doc["id"])
        idx = text.lower().find(kw_lower)
        if idx == -1:
            continue
        half = max(20, (snippet_len - len(kw)) // 2)
        start = max(0, idx - half)
        end = min(len(text), idx + len(kw) + half)
        snippet = text[start:end].strip()
        if start > 0:
            snippet = "…" + snippet
        if end < len(text):
            snippet = snippet + "…"
        results.append(
            {
                "id": doc["id"],
                "short_label": doc["short_label"],
                "title": doc["title"],
                "weight": doc["weight"],
                "snippet": snippet,
            }
        )
    return results
