/* CSDL HK261 — Minimal Monochrome Document Script (Dark Mode Only) */

(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', function () {
    /* 1. Copy buttons for code blocks */
    document.querySelectorAll('.copy-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        const block = btn.closest('.code-block');
        const codeEl = block ? block.querySelector('pre code') : null;
        if (!codeEl) return;
        const text = codeEl.innerText;

        function markCopied() {
          const orig = btn.dataset.origLabel || btn.textContent;
          btn.dataset.origLabel = orig;
          btn.textContent = 'Đã chép';
          setTimeout(function () {
            btn.textContent = orig;
          }, 1400);
        }

        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(markCopied).catch(function () {
            fallbackCopy(text, markCopied);
          });
        } else {
          fallbackCopy(text, markCopied);
        }
      });
    });

    function fallbackCopy(text, cb) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity = '0';
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand('copy');
        cb();
      } catch (_) {}
      document.body.removeChild(ta);
    }

    /* 2. Toggle all <details class="qa-answer"> */
    const toggleBtn = document.querySelector('[data-toggle-all-answers]');
    if (toggleBtn) {
      let allOpen = false;
      toggleBtn.addEventListener('click', function () {
        allOpen = !allOpen;
        document.querySelectorAll('details.qa-answer').forEach(function (d) {
          d.open = allOpen;
        });
        toggleBtn.textContent = allOpen ? 'Thu gọn tất cả đáp án' : 'Mở tất cả đáp án';
      });
    }

    /* 3. Checklist persistence in localStorage */
    const pageId = document.body.getAttribute('data-page-id') || 'default';
    const storageKey = 'csdl_checklist_' + pageId;
    const checkboxes = Array.from(document.querySelectorAll('.checklist-item input[type="checkbox"]'));
    const statusEl = document.querySelector('[data-checklist-status]');

    function loadState() {
      try {
        const raw = localStorage.getItem(storageKey);
        return raw ? JSON.parse(raw) : {};
      } catch (_) {
        return {};
      }
    }

    function saveState(obj) {
      try {
        localStorage.setItem(storageKey, JSON.stringify(obj));
      } catch (_) {}
    }

    function updateStatus() {
      if (!statusEl || !checkboxes.length) return;
      const done = checkboxes.filter(function (c) { return c.checked; }).length;
      const pct = Math.round((done / checkboxes.length) * 100);
      statusEl.textContent = 'Đã hoàn thành: ' + done + ' / ' + checkboxes.length + ' (' + pct + '%)';
    }

    const saved = loadState();
    checkboxes.forEach(function (cb, idx) {
      const id = cb.id || 'item-' + idx;
      if (saved[id]) {
        cb.checked = true;
        cb.closest('.checklist-item').classList.add('checked');
      }
      cb.addEventListener('change', function () {
        const next = loadState();
        next[id] = cb.checked;
        saveState(next);
        cb.closest('.checklist-item').classList.toggle('checked', cb.checked);
        updateStatus();
      });
    });
    updateStatus();

    /* 4. KaTeX auto-render */
    if (typeof window.renderMathInElement === 'function') {
      window.renderMathInElement(document.body, {
        delimiters: [
          { left: '$$', right: '$$', display: true },
          { left: '$', right: '$', display: false },
          { left: '\\[', right: '\\]', display: true },
          { left: '\\(', right: '\\)', display: false }
        ],
        throwOnError: false
      });
    }
  });
})();
