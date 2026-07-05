// Core Authentication & Theme Logic for AI Fraud Shield

// Automatically adapt base URL depending on environment
const API_URL = window.location.hostname === '127.0.0.1' || 
                window.location.hostname === 'localhost' || 
                window.location.protocol === 'file:' ||
                window.location.hostname === ''
    ? 'http://127.0.0.1:5000'
    : 'https://fraud-detection-backend-flask.onrender.com'; // Fallback production backend URL

// Retrieve elements from storage
function getToken() {
    return localStorage.getItem('fs_token');
}

function getUser() {
    const userStr = localStorage.getItem('fs_user');
    return userStr ? JSON.parse(userStr) : null;
}

function isAuthenticated() {
    return getToken() !== null;
}

function logout() {
    localStorage.removeItem('fs_token');
    localStorage.removeItem('fs_user');
    window.location.href = 'login.html';
}

function getAuthHeaders() {
    const token = getToken();
    return {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
    };
}

// Redirect checking based on role
function checkAuthAndRedirect(requiredRole = 'user') {
    if (!isAuthenticated()) {
        window.location.href = 'login.html';
        return;
    }
    
    const user = getUser();
    if (!user) {
        logout();
        return;
    }
    
    if (requiredRole && user.role !== requiredRole) {
        if (user.role === 'admin') {
            window.location.href = 'admin_dashboard.html';
        } else {
            window.location.href = 'user_dashboard.html';
        }
    }
}

// Global Dark/Light Theme Handler
function initTheme() {
    const savedTheme = localStorage.getItem('fs_theme') || 'dark';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeToggleIcon(savedTheme);
}

function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('fs_theme', newTheme);
    updateThemeToggleIcon(newTheme);
}

function updateThemeToggleIcon(theme) {
    const icon = document.getElementById('theme-toggle-icon');
    if (!icon) return;
    
    if (theme === 'light') {
        icon.className = 'bi bi-moon-fill';
    } else {
        icon.className = 'bi bi-sun-fill';
    }
}

// Execute Theme load immediately
document.addEventListener('DOMContentLoaded', () => {
    initTheme();
    
    const themeBtn = document.getElementById('theme-toggle-btn');
    if (themeBtn) {
        themeBtn.addEventListener('click', toggleTheme);
    }
    
    // Bind global logout button if it exists
    const logoutBtn = document.getElementById('logout-btn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', (e) => {
            e.preventDefault();
            logout();
        });
    }
});
