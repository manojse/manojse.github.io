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
    });
})();
