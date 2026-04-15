/* =====================================================================
   ShopZone – Global JavaScript (vanilla)
   ===================================================================== */

// ── Toast Notifications ──────────────────────────────────────────────
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span>${escapeHtml(message)}</span>`;

    container.appendChild(toast);

    // Remove after animation
    setTimeout(() => toast.remove(), 4000);
}

// ── HTML Escape ──────────────────────────────────────────────────────
function escapeHtml(text) {
    if (!text) return '';
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' };
    return String(text).replace(/[&<>"']/g, m => map[m]);
}

// ── Star Rating HTML ─────────────────────────────────────────────────
function renderStars(rating) {
    let html = '';
    for (let i = 1; i <= 5; i++) {
        if (i <= Math.floor(rating)) {
            html += '<span class="star">★</span>';
        } else if (i - 0.5 <= rating) {
            html += '<span class="star">★</span>'; // half = full for simplicity
        } else {
            html += '<span class="star empty">★</span>';
        }
    }
    return html;
}

// ── Cart Badge ───────────────────────────────────────────────────────
function updateCartBadge(count) {
    const badge = document.getElementById('cart-badge');
    if (!badge) return;
    if (count > 0) {
        badge.textContent = count;
        badge.style.display = 'flex';
        badge.style.animation = 'none';
        // trigger re-flow
        badge.offsetHeight;
        badge.style.animation = 'badgePop .3s ease';
    } else {
        badge.style.display = 'none';
    }
}

// ── Add to Cart (global helper) ──────────────────────────────────────
async function addToCart(productId, quantity = 1) {
    try {
        const res = await fetch('/api/cart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ product_id: productId, quantity })
        });
        const data = await res.json();

        if (res.ok) {
            showToast(data.message, 'success');
            updateCartBadge(data.cart_count);
        } else if (res.status === 401 || res.status === 302) {
            showToast('Please log in to add items to cart.', 'warning');
            setTimeout(() => window.location.href = '/login', 1200);
        } else {
            showToast(data.error, 'error');
        }
    } catch (err) {
        showToast('Failed to add to cart. Please try again.', 'error');
    }
}

// ── User Menu ────────────────────────────────────────────────────────
async function initUserMenu() {
    const userBtn = document.getElementById('user-btn');
    const dropdown = document.getElementById('user-dropdown');
    const userLabel = document.getElementById('user-label');
    if (!userBtn || !dropdown) return;

    try {
        const res = await fetch('/api/me');
        const data = await res.json();

        if (data.user_id) {
            // Logged in
            const role = data.role || 'customer';
            userLabel.textContent = data.name.split(' ')[0];

            // Role badge
            const roleBadge = role === 'admin' ? '🔑 Admin'
                            : role === 'seller' ? '🏪 Seller'
                            : '🛒 Customer';

            // Build menu items based on role
            let menuItems = '';
            if (role === 'customer') {
                menuItems = `
                <a href="/orders">Your Orders</a>
                <a href="/cart">Your Cart</a>`;
            }
            if (role === 'admin' || role === 'seller') {
                menuItems += `<a href="/admin">📊 Dashboard</a>`;
            }
            if (role === 'admin') {
                menuItems += `<a href="/">Browse Store</a>`;
            }

            dropdown.innerHTML = `
                <div class="dropdown-header">Hello, ${escapeHtml(data.name)}</div>
                <div class="dropdown-role">${roleBadge}</div>
                <div class="dropdown-divider"></div>
                ${menuItems}
                <div class="dropdown-divider"></div>
                <button id="logout-btn">Sign Out</button>`;

            dropdown.querySelector('#logout-btn').addEventListener('click', async () => {
                await fetch('/api/logout', { method: 'POST' });
                showToast('Signed out.', 'info');
                setTimeout(() => window.location.href = '/', 800);
            });

            // Show/hide the dashboard nav link in the header
            const dashNav = document.querySelector('.nav-admin');
            if (dashNav) {
                dashNav.style.display = (role === 'admin' || role === 'seller') ? 'inline-flex' : 'none';
            }
        } else {
            // Not logged in
            userLabel.textContent = 'Sign In';
            dropdown.innerHTML = `
                <div class="dropdown-header">Welcome</div>
                <div class="dropdown-divider"></div>
                <a href="/login">Sign In</a>
                <a href="/register">Create Account</a>`;
        }
    } catch (e) {
        userLabel.textContent = 'Sign In';
        dropdown.innerHTML = `<a href="/login">Sign In</a><a href="/register">Create Account</a>`;
    }

    // Toggle dropdown
    userBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        dropdown.classList.toggle('show');
    });
    document.addEventListener('click', () => dropdown.classList.remove('show'));
}

// ── Load Cart Badge on Page Load ─────────────────────────────────────
async function initCartBadge() {
    try {
        const res = await fetch('/api/me');
        const me = await res.json();
        if (!me.user_id) return;

        const cartRes = await fetch('/api/cart');
        const cartData = await cartRes.json();
        if (cartData.items) {
            const total = cartData.items.reduce((sum, item) => sum + item.quantity, 0);
            updateCartBadge(total);
        }
    } catch (e) {
        // Silently fail – badge will just not show
    }
}

// ── Search Handler ───────────────────────────────────────────────────
function initSearch() {
    const searchBtn = document.getElementById('search-btn');
    const searchInput = document.getElementById('search-input');
    const searchCategory = document.getElementById('search-category');

    if (!searchBtn || !searchInput) return;

    function doSearch() {
        const q = searchInput.value.trim();
        const cat = searchCategory ? searchCategory.value : '';

        // If we're on the home page, use the JS products loader
        if (typeof loadProducts === 'function') {
            // Also update filter-seller if available
            const filterSeller = document.getElementById('filter-seller');
            if (filterSeller && cat) filterSeller.value = cat;
            loadProducts(1);
        } else {
            // Navigate to home with query
            let url = `/?q=${encodeURIComponent(q)}`;
            if (cat) url += `&seller_id=${cat}`;
            window.location.href = url;
        }
    }

    searchBtn.addEventListener('click', doSearch);
    searchInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') doSearch();
    });
}

// ── Init ─────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    initUserMenu();
    initCartBadge();
    initSearch();
});
