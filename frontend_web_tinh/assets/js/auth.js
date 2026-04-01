/* =========================================================
   AUTH CONTROLLER – SVMS PRO (Enterprise Level)
   Tính năng: Đăng nhập, Đăng ký, Quên mật khẩu, Điều hướng
   Tối ưu: Chống spam click, Giao diện Toast, Kiểm tra Auth 2 chiều
========================================================= */

const AuthController = (() => {

    /* =========================
       ELEMENTS
    ========================= */
    let loginForm = null;
    let registerForm = null;
    let forgotForm = null;
    let logoutBtn = null;

    /* =========================
       INIT
    ========================= */
    function init() {
        loginForm = document.querySelector("#login-form");
        registerForm = document.querySelector("#register-form");
        forgotForm = document.querySelector("#forgot-form");
        // Hỗ trợ nhiều nút đăng xuất trên cùng một trang (ví dụ: Sidebar và Header)
        const logoutBtns = document.querySelectorAll("#logout-btn, .btn-logout");

        bindEvents(logoutBtns);
        checkAuth();
    }

    /* =========================
       EVENTS BINDING
    ========================= */
    function bindEvents(logoutBtns) {
        if (loginForm) loginForm.addEventListener("submit", handleLogin);
        if (registerForm) registerForm.addEventListener("submit", handleRegister);
        if (forgotForm) forgotForm.addEventListener("submit", handleForgot);
        
        logoutBtns.forEach(btn => {
            btn.addEventListener("click", (e) => {
                e.preventDefault();
                handleLogout();
            });
        });
    }

    /* =========================
       1. LOGIN HANDLER
    ========================= */
    async function handleLogin(e) {
        e.preventDefault();

        const phone = loginForm.querySelector('#phone')?.value.trim() || '';
        const password = loginForm.querySelector('#password')?.value.trim() || '';

        if (!phone || !password) {
            return showError(loginForm, "Vui lòng nhập đầy đủ Số điện thoại và Mật khẩu.");
        }

        setLoading(loginForm, true);

        try {
            // Sử dụng hàm login từ api_client.js
            const res = await window.AuthAPI.login(phone, password);
            
            if (!res || !res.access_token) {
                throw new Error('Đăng nhập không thành công. Hệ thống không phản hồi Token.');
            }

            // Lưu Token qua TokenStorage
            if (window.TokenStorage) {
                window.TokenStorage.setTokens(res.access_token, res.refresh_token || '');
            }

            // Phân tích Role và lưu trữ tạm để điều hướng mượt hơn
            const role = (res.user_info?.role || 'CUSTOMER').toUpperCase();
            localStorage.setItem("svms_user_role", role);
            
            showToast("Đăng nhập thành công! Đang chuyển hướng...", "success");

            // Chuyển hướng sau 0.5s để người dùng kịp thấy thông báo
            setTimeout(() => {
                redirectBasedOnRole(role);
            }, 500);

        } catch (err) {
            console.error('Login error:', err);
            showError(loginForm, err.message || "Tài khoản hoặc mật khẩu không chính xác.");
        } finally {
            setLoading(loginForm, false);
        }
    }

    /* =========================
       2. REGISTER HANDLER
    ========================= */
    async function handleRegister(e) {
        e.preventDefault();

        const fullName = registerForm.querySelector('[name="full_name"]')?.value.trim() || registerForm.querySelector('#full_name')?.value.trim();
        const phone = registerForm.querySelector('[name="phone"]')?.value.trim() || registerForm.querySelector('#phone')?.value.trim();
        const password = registerForm.querySelector('[name="password"]')?.value.trim() || registerForm.querySelector('#password')?.value.trim();
        const repassword = registerForm.querySelector('#repassword')?.value.trim();

        if (repassword && password !== repassword) {
            return showError(registerForm, "Mật khẩu xác nhận không khớp.");
        }

        setLoading(registerForm, true);

        try {
            await window.AuthAPI.register({ full_name: fullName, phone, password });
            showToast("Đăng ký thành công! Vui lòng đăng nhập.", "success");
            
            setTimeout(() => {
                window.location.href = "login.html";
            }, 1500);
        } catch (err) {
            showError(registerForm, err.message || "Đăng ký thất bại. Vui lòng thử lại.");
        } finally {
            setLoading(registerForm, false);
        }
    }

    /* =========================
       3. FORGOT PASSWORD
    ========================= */
    async function handleForgot(e) {
        e.preventDefault();
        const phone = forgotForm.querySelector('#phone')?.value.trim();

        if (!phone) return showError(forgotForm, "Vui lòng nhập số điện thoại.");

        setLoading(forgotForm, true);

        try {
            // Sử dụng alias từ api_client.js
            await window.API.forgotPassword(phone);
            showToast("Yêu cầu đã được gửi! Vui lòng kiểm tra tin nhắn (hoặc Mock console).", "success");
            
            setTimeout(() => {
                window.location.href = "login.html";
            }, 2000);
        } catch (err) {
            showError(forgotForm, err.message || "Không thể gửi yêu cầu đặt lại mật khẩu.");
        } finally {
            setLoading(forgotForm, false);
        }
    }

    /* =========================
       4. LOGOUT HANDLER
    ========================= */
    async function handleLogout() {
        if (!confirm("Bạn có chắc chắn muốn đăng xuất khỏi hệ thống?")) return;

        try {
            if (window.AuthAPI && typeof window.AuthAPI.logout === 'function') {
                await window.AuthAPI.logout();
            }
        } catch (e) {
            console.warn("Lỗi API Đăng xuất, tiến hành xóa token nội bộ.");
        } finally {
            if (window.TokenStorage) window.TokenStorage.clear();
            localStorage.removeItem("svms_user_role");
            window.location.href = "../pages/login.html"; // Trở về trang login
        }
    }

    /* =========================
       5. TWO-WAY AUTH CHECK (Điều hướng thông minh)
    ========================= */
    function checkAuth() {
        if (!window.TokenStorage) return;

        const token = window.TokenStorage.getAccess();
        const path = window.location.pathname.toLowerCase();
        
        const isProtectedPage = path.includes("dashboard") || path.includes("bac_si_kham") || path.includes("admin");
        const isAuthPage = path.includes("login") || path.includes("register");

        // Chiều 1: Chưa đăng nhập mà vào trang cấm -> Đuổi về Login
        if (!token && isProtectedPage) {
            console.warn("Chưa đăng nhập. Redirect to login.");
            window.location.href = "login.html";
        }

        // Chiều 2: Đã đăng nhập rồi mà lỡ vào lại trang Login -> Đưa thẳng vào Dashboard
        if (token && isAuthPage) {
            console.info("Đã đăng nhập. Chuyển hướng tự động vào Hệ thống.");
            const role = localStorage.getItem("svms_user_role") || "CUSTOMER";
            redirectBasedOnRole(role);
        }
    }

    function redirectBasedOnRole(role) {
        let redirectUrl = '/frontend_web_tinh/pages/khach_hang_dashboard.html'; // Default

        if (role === 'ADMIN') {
            redirectUrl = '/frontend_web_tinh/pages/admin_dashboard.html';
        } else if (role === 'DOCTOR' || role === 'NURSE') {
            redirectUrl = '/frontend_web_tinh/pages/bac_si_kham.html';
        }

        window.location.href = redirectUrl;
    }

    /* =========================
       6. UI HELPERS
    ========================= */
    function setLoading(form, isLoading) {
        if (!form) return;
        form.classList.toggle("auth-loading", isLoading);
        
        const btn = form.querySelector('button[type="submit"]');
        if (btn) {
            btn.disabled = isLoading;
            if (isLoading) {
                // Lưu lại text gốc để trả về sau khi load xong
                btn.dataset.originalText = btn.innerHTML;
                btn.innerHTML = `<i class="fas fa-spinner fa-spin me-2"></i>Đang xử lý...`;
            } else {
                btn.innerHTML = btn.dataset.originalText || "Xác nhận";
            }
        }
    }

    function showError(form, message) {
        if (!form) return showToast(message, "danger");

        const errorEl = form.querySelector("#login-error") || form.querySelector(".auth-alert");
        if (errorEl) {
            errorEl.classList.remove("d-none");
            errorEl.style.display = "block";
            const msgEl = errorEl.querySelector("#error-message") || errorEl;
            msgEl.innerText = message;
        } else {
            showToast(message, "danger");
        }
    }

    function showToast(message, type = "info") {
        const toastContainer = document.getElementById('toast-container') || document.body;
        const toast = document.createElement("div");
        toast.className = `alert alert-${type} shadow-sm position-fixed animate__animated animate__fadeInRight`;
        toast.style.cssText = "top: 20px; right: 20px; z-index: 9999; min-width: 250px;";
        
        const icon = type === 'success' ? 'fa-check-circle' : type === 'danger' ? 'fa-exclamation-triangle' : 'fa-info-circle';
        toast.innerHTML = `<i class="fas ${icon} me-2"></i> ${message}`;
        
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 3500);
    }

    return { init, logout: handleLogout };
})();

/* =========================
   AUTO INIT
========================= */
document.addEventListener("DOMContentLoaded", AuthController.init);