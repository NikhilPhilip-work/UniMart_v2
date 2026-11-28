// =========================================================
// UniMart V2 - JavaScript
// =========================================================

// Global Toast Dismissal Helper
function dismissToast(toastEl) {
    if (!toastEl) return;
    toastEl.classList.add('toast-hiding');
    setTimeout(() => {
        toastEl.remove();
        const container = document.getElementById('toastContainer');
        if (container && container.children.length === 0) {
            container.remove();
        }
    }, 320);
}

window.dismissToast = dismissToast;

document.addEventListener('DOMContentLoaded', function () {

    // 1. Mobile Menu Toggle
    const menuToggle = document.getElementById('menuToggle');
    const navLinks = document.getElementById('navLinks');

    if (menuToggle && navLinks) {
        menuToggle.addEventListener('click', function () {
            navLinks.classList.toggle('show');
            navLinks.classList.toggle('active');
        });
    }

    // 2. Navigation Active Link (Match current page path or click)
    const links = document.querySelectorAll('.nav-link');
    const currentPath = window.location.pathname;

    links.forEach(function (link) {
        const linkPath = link.getAttribute('href');
        if (linkPath === currentPath || (currentPath === '/' && linkPath.includes('home'))) {
            link.classList.add('active');
        }

        link.addEventListener('click', function () {
            links.forEach(function (item) {
                item.classList.remove('active');
            });
            this.classList.add('active');
            if (navLinks) {
                navLinks.classList.remove('show');
                navLinks.classList.remove('active');
            }
        });
    });

    // 3. Quick Tag Click: put clicked tag into search input
    const searchInput = document.getElementById('searchInput');
    const tagButtons = document.querySelectorAll('.tag-btn');

    tagButtons.forEach(function (btn) {
        btn.addEventListener('click', function () {
            if (searchInput) {
                searchInput.value = this.innerText;
                searchInput.focus();
            }
        });
    });

    // 4. Toast Notifications Auto-Dismiss
    const toastAlerts = document.querySelectorAll('.toast-alert');
    toastAlerts.forEach(function (toast) {
        let timer = setTimeout(function () {
            dismissToast(toast);
        }, 4500);

        // Pause countdown if user hovers to read
        toast.addEventListener('mouseenter', function () {
            clearTimeout(timer);
        });

        // Resume countdown on mouse leave
        toast.addEventListener('mouseleave', function () {
            timer = setTimeout(function () {
                dismissToast(toast);
            }, 2500);
        });
    });

});


    // 5. Asynchronous Live Instant Search Dropdown (Fetch API)
    const searchInputs = document.querySelectorAll('.search-capsule-input, .hub-search-input');

    searchInputs.forEach(function (input) {
        const form = input.closest('form');
        if (!form) return;

        // Container positioning
        const wrapper = input.closest('.search-capsule-wrapper, .hub-search-wrapper') || form.parentElement;
        wrapper.style.position = 'relative';

        // Create dropdown element
        const dropdown = document.createElement('div');
        dropdown.className = 'live-search-dropdown';
        dropdown.setAttribute('aria-label', 'Live Search Suggestions');
        wrapper.appendChild(dropdown);

        let debounceTimer = null;

        input.addEventListener('input', function () {
            const query = this.value.trim();
            clearTimeout(debounceTimer);

            if (query.length < 2) {
                dropdown.innerHTML = '';
                dropdown.classList.remove('active');
                return;
            }

            // Detect current hub context (buy, rent, exchange) if applicable
            let typeParam = '';
            const path = window.location.pathname;
            if (path.includes('/buy/')) typeParam = '&type=buy';
            else if (path.includes('/rent/')) typeParam = '&type=rent';
            else if (path.includes('/exchange/')) typeParam = '&type=exchange';

            debounceTimer = setTimeout(() => {
                // Call Django backend asynchronously with standard Fetch API
                fetch(`/api/search/suggestions/?q=${encodeURIComponent(query)}${typeParam}`)
                    .then(response => {
                        if (!response.ok) throw new Error('Network response was not ok');
                        return response.json();
                    })
                    .then(data => {
                        dropdown.innerHTML = '';
                        if (!data.results || data.results.length === 0) {
                            dropdown.innerHTML = `
                                <div class="live-search-empty">
                                    <span>🔍 No active campus listings matching "<strong>${escapeHtml(query)}</strong>"</span>
                                </div>`;
                            dropdown.classList.add('active');
                            return;
                        }

                        const list = document.createElement('div');
                        list.className = 'live-search-list';

                        data.results.forEach(item => {
                            const row = document.createElement('a');
                            row.href = item.url;
                            row.className = 'live-search-item';

                            const thumbHtml = item.image
                                ? `<img src="${item.image}" alt="${escapeHtml(item.title)}" class="live-search-thumb" onerror="this.outerHTML='<span class=\\'live-search-fallback\\'>📦</span>'">`
                                : `<span class="live-search-fallback">📦</span>`;

                            row.innerHTML = `
                                ${thumbHtml}
                                <div class="live-search-info">
                                    <div class="live-search-title">${escapeHtml(item.title)}</div>
                                    <div class="live-search-meta">
                                        <span class="live-search-badge type-${item.listing_type.toLowerCase()}">${escapeHtml(item.listing_type)}</span>
                                        <span class="live-search-cat">${escapeHtml(item.category)}</span>
                                    </div>
                                </div>
                                <div class="live-search-price">${escapeHtml(item.price)}</div>
                            `;
                            list.appendChild(row);
                        });

                        dropdown.appendChild(list);
                        dropdown.classList.add('active');
                    })
                    .catch(err => {
                        console.error('Fetch live search error:', err);
                        dropdown.classList.remove('active');
                    });
            }, 220); // 220ms debounce
        });

        // Close dropdown when clicking outside
        document.addEventListener('click', function (e) {
            if (!wrapper.contains(e.target)) {
                dropdown.classList.remove('active');
            }
        });

        // Re-open if user clicks back into input with text
        input.addEventListener('focus', function () {
            if (dropdown.children.length > 0 && this.value.trim().length >= 2) {
                dropdown.classList.add('active');
            }
        });
    });

    function escapeHtml(str) {
        if (!str) return '';
        return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }
