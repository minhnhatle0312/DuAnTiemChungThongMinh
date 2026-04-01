// =========================================================
// api_client.js
// SVMS Pro – Cốt lõi giao tiếp API (Enterprise Version)
// Tích hợp: Xử lý Token, Auto-refresh, Bắt lỗi FastAPI 422, Đầy đủ Modules
// =========================================================

const API_CONFIG = {
    BASE_URL: localStorage.getItem("SVMS_BASE_URL") || "http://localhost:8000/api", 
    TIMEOUT: 15000 
};

let authToken = null;
let refreshTokenValue = null;

// =========================
// 1. TOKEN STORAGE
// =========================
const TokenStorage = {
    setTokens(access, refresh) {
        authToken = access;
        refreshTokenValue = refresh;
        localStorage.setItem("svms_access_token", access || "");
        localStorage.setItem("svms_refresh_token", refresh || "");
        localStorage.setItem("access_token", access || ""); 
    },
    loadTokens() {
        authToken = localStorage.getItem("svms_access_token") || null;
        refreshTokenValue = localStorage.getItem("svms_refresh_token") || null;
    },
    clear() {
        authToken = null;
        refreshTokenValue = null;
        localStorage.removeItem("svms_access_token");
        localStorage.removeItem("svms_refresh_token");
        localStorage.removeItem("access_token");
        localStorage.removeItem("svms_user_role"); 
    },
    getAccess() {
        if (!authToken) this.loadTokens();
        return authToken;
    },
    getRefresh() {
        if (!refreshTokenValue) this.loadTokens();
        return refreshTokenValue;
    }
};

TokenStorage.loadTokens();

// =========================
// 2. HELPER: BUILD QUERY PARAMS
// =========================
function buildQuery(params = {}) {
    const query = Object.entries(params)
        .filter(([, v]) => v !== undefined && v !== null && v !== "")
        .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
        .join("&");
    return query ? `?${query}` : "";
}

// =========================
// 3. CORE REQUEST ENGINE
// =========================
async function request(method, endpoint, data = null, params = null, options = {}) {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), API_CONFIG.TIMEOUT);

    const url = API_CONFIG.BASE_URL + endpoint + buildQuery(params || {});
    const headers = {
        "Content-Type": "application/json",
        "Accept": "application/json"
    };

    const token = TokenStorage.getAccess();
    if (token) headers["Authorization"] = `Bearer ${token}`;

    const fetchOptions = {
        method,
        headers,
        signal: controller.signal
    };

    if (data) fetchOptions.body = JSON.stringify(data);

    try {
        const res = await fetch(url, fetchOptions);
        clearTimeout(timeoutId);

        if (res.status === 401 && !options._retry) {
            const refreshed = await AuthAPI.refreshToken();
            if (refreshed) {
                return request(method, endpoint, data, params, { _retry: true });
            } else {
                TokenStorage.clear();
                window.location.href = "login.html"; 
                throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
            }
        }

        if (!res.ok) {
            const text = await res.text();
            let errMsg = `Lỗi hệ thống (${res.status})`;
            try {
                const json = JSON.parse(text);
                if (json.detail) {
                    if (Array.isArray(json.detail)) {
                        errMsg = json.detail.map(d => `${d.loc[d.loc.length - 1]}: ${d.msg}`).join(" | ");
                    } else {
                        errMsg = json.detail;
                    }
                } else if (json.message) {
                    errMsg = json.message;
                }
            } catch (_) {
                errMsg = text || errMsg;
            }
            throw new Error(errMsg);
        }

        if (res.status === 204) return null;

        const contentType = res.headers.get("Content-Type") || "";
        if (contentType.includes("application/json")) {
            return await res.json();
        }
        return await res.text();

    } catch (err) {
        clearTimeout(timeoutId);
        if (err.name === "AbortError") {
            throw new Error("Máy chủ phản hồi quá lâu. Vui lòng thử lại.");
        }
        throw err;
    }
}

// =========================
// 4. MODULES API
// =========================

const AuthAPI = {
    async login(phone, password) {
        const res = await request("POST", "/auth/login", { phone, password });
        if (res && res.access_token) TokenStorage.setTokens(res.access_token, res.refresh_token);
        return res;
    },
    async register(data) { return request("POST", "/auth/register", data); },
    async logout() {
        try { await request("POST", "/auth/logout", { refresh_token: TokenStorage.getRefresh() }); } catch (_) {}
        TokenStorage.clear();
    },
    async refreshToken() {
        const refresh = TokenStorage.getRefresh();
        if (!refresh) return false;
        try {
            const res = await request("POST", "/auth/refresh", { refresh_token: refresh }, null, { _retry: true });
            if (res && res.access_token) {
                TokenStorage.setTokens(res.access_token, res.refresh_token || refresh);
                return true;
            }
            return false;
        } catch (_) { return false; }
    }
};

const PatientAPI = {
    async listPatients(params = {}) { return request("GET", "/patients", null, params); },
    async getPatient(id) { return request("GET", `/patients/${id}`); },
    async createPatient(data) { return request("POST", "/patients", data); },
    async updatePatient(id, data) { return request("PUT", `/patients/${id}`, data); },
    async deletePatient(id) { return request("DELETE", `/patients/${id}`); },
    async getVaccinationHistory(id) { return request("GET", `/patients/${id}/vaccinations`); },
    async addVaccinationRecord(id, data) { return request("POST", `/patients/${id}/vaccinations`, data); },
    async getScreeningHistory(id) { return request("GET", `/patients/${id}/screenings`); },
    async addScreeningRecord(id, data) { return request("POST", `/patients/${id}/screenings`, data); },
    async aiSuggestVaccines(id) { return request("POST", "/ai/suggest-vaccines", { patient_id: id }); },
    async aiAnalyzeHistory(id) { return request("POST", "/ai/analyze-history", { patient_id: id }); }
};

const InventoryAPI = {
    async listBatches(params = {}) { return request("GET", "/inventory/items", null, params); },
    async createBatch(data) { return request("POST", "/inventory/items", data); },
    async updateBatch(id, data) { return request("PUT", `/inventory/items/${id}`, data); },
    async deleteBatch(id) { return request("DELETE", `/inventory/items/${id}`); },
    async updateBatchStock(vaccineName, quantityChange) { return request("PATCH", `/inventory/stock`, { name: vaccineName, change: quantityChange }); },
    async aiPredictStock() { return request("POST", "/ai/predict-stock", {}); },
    async aiExpiryAlert() { return request("POST", "/ai/expiry-alert", {}); }
};

const ScheduleAPI = {
    async listAppointments(params = {}) { return request("GET", "/appointments", null, params); },
    async createAppointment(data) { return request("POST", "/appointments", data); },
    async updateAppointment(id, data) { return request("PUT", `/appointments/${id}`, data); },
    async cancelAppointment(id) { return request("DELETE", `/appointments/${id}`); },
    async aiSuggestTime(patientId, date) { return request("POST", "/ai/suggest-time", { patient_id: patientId, date }); },
    async aiCheckConflicts(patientId, date) { return request("POST", "/ai/check-conflicts", { patient_id: patientId, date }); }
};

const QueueAPI = {
    async listQueue(params = {}) { return request("GET", "/queue", null, params); },
    async createQueueNumber(data) { return request("POST", "/queue", data); },
    async updateQueueStatus(id, status) { return request("PUT", `/queue/${id}`, { status }); }
};

const StaffAPI = {
    async listShifts(params = {}) { return request("GET", "/staff/shifts", null, params); },
    async createShift(data) { return request("POST", "/staff/shifts", data); },
    async updateShift(id, data) { return request("PUT", `/staff/shifts/${id}`, data); },
    async deleteShift(id) { return request("DELETE", `/staff/shifts/${id}`); }
};

const VaccineAPI = {
    async listVaccines(params = {}) { return request("GET", "/vaccines", null, params); },
    async getVaccine(id) { return request("GET", `/vaccines/${id}`); },
    async createVaccine(data) { return request("POST", "/vaccines", data); },
    async updateVaccine(id, data) { return request("PUT", `/vaccines/${id}`, data); }
};

const BillingAPI = {
    async createInvoice(data) { return request("POST", "/billing/invoice", data); },
    async getInvoice(id) { return request("GET", `/billing/invoice/${id}`); },
    async listInvoices() { return request("GET", "/billing/invoices"); }
};

const ChatbotAPI = {
    async sendMessage(data) { return request("POST", "/chatbot/message", data); },
    async ping() { return request("GET", "/chatbot/ping"); }
};

// =========================
// 5. EXPORT GLOBAL
// =========================
window.TokenStorage = TokenStorage;
window.AuthAPI = AuthAPI;
window.PatientAPI = PatientAPI;
window.InventoryAPI = InventoryAPI;
window.ScheduleAPI = ScheduleAPI;
window.QueueAPI = QueueAPI;
window.StaffAPI = StaffAPI;
window.VaccineAPI = VaccineAPI;
window.BillingAPI = BillingAPI;
window.ChatbotAPI = ChatbotAPI;

window.API = {
    ...AuthAPI,
    AuthAPI, PatientAPI, InventoryAPI, ScheduleAPI, QueueAPI, StaffAPI, VaccineAPI, BillingAPI, ChatbotAPI,
    clearToken: () => TokenStorage.clear(),
    forgotPassword: (phone) => request("POST", "/auth/forgot-password", { phone }),
    getInventory: () => InventoryAPI.listBatches(),
    addInventory: (data) => InventoryAPI.createBatch(data)
};

console.log("🟢 API Client (Enterprise) loaded successfully.");