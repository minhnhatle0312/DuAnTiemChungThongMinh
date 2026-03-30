/**
 * ==========================================
 * SVMS - API CLIENT CORE
 * Hệ thần kinh trung ương giao tiếp với Backend FastAPI
 * ==========================================
 */

const API_BASE_URL = 'http://localhost:8002';

const ApiClient = {
    async fetchWithAuth(endpoint, options = {}) {
        const token = localStorage.getItem('svms_token');
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        const config = {
            ...options,
            headers
        };

        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, config);

            if (response.status === 401) {
                console.warn("Phiên đăng nhập hết hạn hoặc truy cập trái phép!");
                this.logout();
                throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
            }

            // BẮT LỖI THÔNG MINH CHỐNG CRASH "Unexpected Token I"
            const textResponse = await response.text();
            let data;
            try {
                data = JSON.parse(textResponse);
            } catch (err) {
                console.error("Lỗi từ máy chủ (Raw Response):", textResponse);
                throw new Error("Máy chủ báo lỗi (500 Internal Server Error). Vui lòng xem log ở màn hình đen Terminal Python.");
            }

            if (!response.ok) {
                throw new Error(data.detail || data.message || "Lỗi kết nối máy chủ");
            }

            return data;
        } catch (error) {
            console.error(`[API Lỗi tại ${endpoint}]:`, error);
            throw error;
        }
    },

    async login(phone, password) {
        try {
            const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ phone, password })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Đăng nhập thất bại");
            }

            localStorage.setItem('svms_token', data.access_token);
            localStorage.setItem('svms_user', JSON.stringify(data.user_info));

            return data;
        } catch (error) {
            throw error;
        }
    },

    logout() {
        localStorage.removeItem('svms_token');
        localStorage.removeItem('svms_user');
        window.location.href = '/login.html'; // Đã sửa thành đường dẫn tuyệt đối
    },

    getUserInfo() {
        const userStr = localStorage.getItem('svms_user');
        return userStr ? JSON.parse(userStr) : null;
    },

    requireLogin() {
        const token = localStorage.getItem('svms_token');
        const isLoginPage = window.location.pathname.includes('login.html');
        
        if (!token && !isLoginPage) {
            window.location.replace('/login.html'); // Đã sửa thành đường dẫn tuyệt đối
        }
        
        if (token && isLoginPage) {
            window.location.replace('/dashboard.html'); // Đã sửa thành đường dẫn tuyệt đối
        }
    }
};

ApiClient.requireLogin();