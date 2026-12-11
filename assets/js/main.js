/* Skrollmates — shared behaviour for every page (loaded with `defer`). */
(function () {
    'use strict';

    var DESKTOP = window.matchMedia('(min-width: 961px)');

    /* ---------- Chart.js theme (only if the page uses charts) ---------- */
    if (window.Chart && Chart.defaults) {
        Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
        Chart.defaults.color = '#64748b';
        Chart.defaults.borderColor = '#e2e8f0';
        if (Chart.defaults.plugins && Chart.defaults.plugins.legend) {
            Chart.defaults.plugins.legend.labels.usePointStyle = true;
            Chart.defaults.plugins.legend.labels.boxWidth = 8;
        }
    }

    /* ---------- Header navigation ---------- */
    function initNav() {
        var toggle = document.querySelector('.nav-toggle');
        var nav = document.getElementById('site-nav');
        var megaItem = document.querySelector('.has-mega');
        var megaBtn = megaItem && megaItem.querySelector('.mega-toggle');
        if (!nav) return;

        function setMega(open) {
            if (!megaItem) return;
            megaItem.classList.toggle('open', open);
            megaBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
        }

        function setNav(open) {
            nav.classList.toggle('open', open);
            document.body.classList.toggle('nav-open', open);
            toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
            toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
            if (!open) setMega(false);
        }

        if (toggle) {
            toggle.addEventListener('click', function () {
                setNav(!nav.classList.contains('open'));
            });
        }

        if (megaItem) {
            megaBtn.addEventListener('click', function (e) {
                e.stopPropagation();
                setMega(!megaItem.classList.contains('open'));
            });

            // Desktop: open on hover with a short close delay
            var closeTimer;
            megaItem.addEventListener('mouseenter', function () {
                if (!DESKTOP.matches) return;
                clearTimeout(closeTimer);
                setMega(true);
            });
            megaItem.addEventListener('mouseleave', function () {
                if (!DESKTOP.matches) return;
                closeTimer = setTimeout(function () { setMega(false); }, 150);
            });

            document.addEventListener('click', function (e) {
                if (DESKTOP.matches && !megaItem.contains(e.target)) setMega(false);
            });
        }

        document.addEventListener('keydown', function (e) {
            if (e.key !== 'Escape') return;
            if (megaItem && megaItem.classList.contains('open')) {
                setMega(false);
                megaBtn.focus();
            } else if (nav.classList.contains('open')) {
                setNav(false);
                toggle.focus();
            }
        });

        DESKTOP.addEventListener && DESKTOP.addEventListener('change', function () { setNav(false); });
    }

    /* ---------- FAQ accordion ---------- */
    function initFaq() {
        document.querySelectorAll('.faq-question').forEach(function (btn) {
            var item = btn.closest('.faq-item');
            var answer = item && item.querySelector('.faq-answer');
            if (!item || !answer) return;
            btn.setAttribute('aria-expanded', item.classList.contains('open') ? 'true' : 'false');
            answer.hidden = !item.classList.contains('open');

            btn.addEventListener('click', function () {
                var open = !item.classList.contains('open');
                var group = item.parentElement;
                if (open && group) {
                    group.querySelectorAll('.faq-item.open').forEach(function (other) {
                        if (other === item) return;
                        other.classList.remove('open');
                        var b = other.querySelector('.faq-question');
                        var a = other.querySelector('.faq-answer');
                        if (b) b.setAttribute('aria-expanded', 'false');
                        if (a) a.hidden = true;
                    });
                }
                item.classList.toggle('open', open);
                btn.setAttribute('aria-expanded', open ? 'true' : 'false');
                answer.hidden = !open;
            });
        });
    }

    /* ---------- Calculator search (home + /calculators/) ---------- */
    function initSearch() {
        var input = document.getElementById('calc-search');
        if (!input) return;
        var cards = Array.prototype.slice.call(document.querySelectorAll('.tool-card[data-search]'));
        var sections = Array.prototype.slice.call(document.querySelectorAll('.catalog-section'));
        var empty = document.querySelector('.catalog-empty');

        function apply() {
            var terms = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
            var shown = 0;
            cards.forEach(function (card) {
                var hay = card.getAttribute('data-search');
                var match = terms.every(function (t) { return hay.indexOf(t) !== -1; });
                card.hidden = !match;
                if (match) shown++;
            });
            sections.forEach(function (s) {
                s.hidden = !s.querySelector('.tool-card:not([hidden])');
            });
            if (empty) empty.hidden = shown !== 0;
        }

        input.addEventListener('input', apply);
        input.addEventListener('keydown', function (e) {
            if (e.key === 'Enter') {
                var first = cards.filter(function (c) { return !c.hidden; })[0];
                if (first && input.value.trim()) window.location.href = first.href;
            }
        });

        // Support /?s=term (used by the WebSite SearchAction structured data)
        var q = new URLSearchParams(window.location.search).get('s');
        if (q) {
            input.value = q;
            apply();
            var target = document.getElementById('calculators');
            if (target) target.scrollIntoView();
        }
    }

    /* ---------- Share a calculation (inputs saved in the URL) ---------- */
    function shareableFields() {
        var main = document.getElementById('main');
        if (!main || !main.querySelector('.calc-btn, #emiForm, [data-shareable]')) return [];
        return Array.prototype.slice.call(main.querySelectorAll('input[id], select[id], textarea[id]'))
            .filter(function (el) {
                var t = (el.type || '').toLowerCase();
                return ['hidden', 'file', 'range', 'search', 'button', 'submit', 'password'].indexOf(t) === -1
                    && el.id !== 'calc-search' && !el.closest('[data-no-share]');
            });
    }

    function isChanged(el) {
        if (el.type === 'checkbox' || el.type === 'radio') return el.checked !== el.defaultChecked;
        if (el.tagName === 'SELECT') {
            var def = Array.prototype.filter.call(el.options, function (o) { return o.defaultSelected; })[0] || el.options[0];
            return !!def && el.value !== def.value;
        }
        return el.value !== el.defaultValue;
    }

    function shareUrl() {
        var params = new URLSearchParams();
        shareableFields().forEach(function (el) {
            if (!isChanged(el)) return;
            params.set(el.id, (el.type === 'checkbox' || el.type === 'radio') ? (el.checked ? '1' : '0') : el.value);
        });
        var qs = params.toString();
        return window.location.origin + window.location.pathname + (qs ? '?' + qs : '');
    }

    function applySharedInputs() {
        var params = new URLSearchParams(window.location.search);
        var fields = shareableFields();
        var applied = false;
        fields.forEach(function (el) {
            if (!params.has(el.id)) return;
            var v = params.get(el.id);
            if (el.type === 'checkbox' || el.type === 'radio') el.checked = v === '1';
            else el.value = v;
            el.dispatchEvent(new Event('input', { bubbles: true }));
            el.dispatchEvent(new Event('change', { bubbles: true }));
            applied = true;
        });
        if (applied) {
            var btn = document.querySelector('#main .calc-btn');
            if (btn) btn.click();
        }
    }

    function initShare() {
        if (!shareableFields().length) return;
        var anchor = document.querySelector('#main .print-btn') || document.querySelector('#main .calc-btn') || document.getElementById('emiForm');
        if (!anchor) return;

        var bar = document.createElement('div');
        bar.className = 'share-bar';
        bar.innerHTML =
            '<button type="button" class="share-btn share-whatsapp">' +
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2Zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2Zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.7.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.4.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.7a2.7 2.7 0 0 0 1.8-1.3 2.2 2.2 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3Z"/></svg>' +
            '<span>Share on WhatsApp</span></button>' +
            '<button type="button" class="share-btn share-copy"><span>Copy link</span></button>';
        anchor.insertAdjacentElement('afterend', bar);

        var title = (document.querySelector('#main h1') || {}).textContent || document.title;
        bar.querySelector('.share-whatsapp').addEventListener('click', function () {
            var text = title.trim() + ' — see my numbers: ' + shareUrl();
            window.open('https://wa.me/?text=' + encodeURIComponent(text), '_blank', 'noopener');
        });
        var copyBtn = bar.querySelector('.share-copy');
        copyBtn.addEventListener('click', function () {
            var url = shareUrl();
            var label = copyBtn.querySelector('span');
            function done(msg) {
                label.textContent = msg;
                setTimeout(function () { label.textContent = 'Copy link'; }, 2000);
            }
            if (navigator.share && window.matchMedia('(pointer: coarse)').matches) {
                navigator.share({ title: title.trim(), url: url }).catch(function () {});
            } else if (navigator.clipboard) {
                navigator.clipboard.writeText(url).then(function () { done('Link copied ✓'); }, function () { window.prompt('Copy this link:', url); });
            } else {
                window.prompt('Copy this link:', url);
            }
        });
    }

    /* ---------- Misc ---------- */
    function initYear() {
        var year = String(new Date().getFullYear());
        document.querySelectorAll('.site-footer .footer-bottom p:first-child').forEach(function (p) {
            p.innerHTML = p.innerHTML.replace(/\d{4}/, year);
        });
    }

    function ready(fn) {
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
        else fn();
    }

    ready(function () {
        initNav();
        initFaq();
        initSearch();
        initYear();
        initShare();
    });

    // Fill in shared inputs after each page's own setup has run
    window.addEventListener('load', applySharedInputs);
})();
