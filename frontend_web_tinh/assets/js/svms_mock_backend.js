/* =========================================================
 * SVMS PRO - MOCK BACKEND SERVICE
 * Cung cấp dữ liệu dự phòng khi API thật chưa sẵn sàng
 * Không can thiệp DOM, tương thích hoàn toàn với kiến trúc mới
 * ========================================================= */

const MockBackend = (() => {

    /* =========================
       MOCK DATABASE (Cơ sở dữ liệu tạm)
    ========================= */
    const DB = {
        users: [
            { id: 1, phone: "0909123456", password: "123456", role: "ADMIN", name: "Admin Hệ Thống" },
            { id: 2, phone: "0909111111", password: "123456", role: "DOCTOR", name: "BS. Nguyễn Ngọc A" },
            { id: 3, phone: "0909222222", password: "123456", role: "CUSTOMER", name: "Khách hàng B" }
        ],
        appointments: [
            { id: "APT-101", patient_name: "Bé Nguyễn A", vaccine_name: "6 trong 1 Hexaxim", scheduled_at: "2026-04-15T08:30:00", status: "scheduled" },
            { id: "APT-102", patient_name: "Lê Văn C", vaccine_name: "Viêm gan B", scheduled_at: "2026-04-15T09:00:00", status: "in-progress" }
        ],
        queue: [
            { id: 1, queue_number: "A001", patient_name: "Nguyễn D", type: "screening", status: "waiting", created_at: new Date().toISOString() },
            { id: 2, queue_number: "A002", patient_name: "Trần E", type: "vaccination", status: "processing", created_at: new Date().toISOString() }
        ],
        inventory: [
            { id: 1, name: "6 trong 1 Hexaxim", batch: "VX-2026-01", quantity: 120, expiry_date: "2026-12-30", manufacturer: "Sanofi", storage_temp: "2-8°C", price: 1050000 },
            { id: 2, name: "Viêm gan B Engerix", batch: "VX-2025-09", quantity: 15, expiry_date: "2026-05-15", manufacturer: "GSK", storage_temp: "2-8°C", price: 150000 }
        ],
        staffShifts: [],
        patients: [
            { id: "P-001", name: "Bé Nguyễn A", dob: "2025-01-10", gender: "Nam", guardian_name: "Nguyễn Văn Cha", guardian_phone: "0988112233" }
        ]
    };

    /* =========================
       UTIL
    ========================= */
    // Giả lập độ trễ mạng (Network latency) để UX giống thật nhất
    const delay = (ms = 400) => new Promise(resolve => setTimeout(resolve, ms));

    /* =========================
       MOCK API METHODS
    ========================= */
    const mockMethods = {
        // --- AUTH ---
        async login(phone, password) {
            await delay(600);
            const user = DB.users.find(u => u.phone === phone && u.password === password);
            if (!user) throw new Error("Sai số điện thoại hoặc mật khẩu");
            
            return {
                access_token: "mock_jwt_access_token_" + Date.now(),
                refresh_token: "mock_jwt_refresh_token_" + Date.now(),
                user_info: user
            };
        },

        // --- INVENTORY ---
        async getInventory() {
            await delay();
            return [...DB.inventory];
        },
        async addInventory(item) {
            await delay();
            const newItem = { id: Date.now(), ...item };
            DB.inventory.push(newItem);
            return newItem;
        },

        // --- PATIENTS ---
        getPatientMock(id) {
            // Hàm đồng bộ phục vụ fallback nhanh
            return DB.patients.find(p => p.id === id || p.id === "P-001") || DB.patients[0];
        },

        // --- DASHBOARD ---
        async getDashboardStats() {
            await delay();
            return {
                appointments: DB.appointments.length,
                queue: DB.queue.length,
                inventory: DB.inventory.length,
                staff: DB.staffShifts.length || 12
            };
        },

        // --- CHATBOT ---
        async chatbot(message) {
            await delay(800);
            const msgLower = message.toLowerCase();
            let replyText = "Tôi chưa hiểu ý bạn. Bạn có thể nói rõ hơn về việc đặt lịch hoặc tra cứu không?";
            
            if (msgLower.includes("đặt lịch")) {
                replyText = "Để đặt lịch tiêm, vui lòng truy cập mục 'Đặt lịch' trên menu hoặc nhấn vào nút bên dưới.";
            } else if (msgLower.includes("hàng đợi") || msgLower.includes("số thứ tự")) {
                replyText = "Hệ thống hàng đợi hiện đang có " + DB.queue.length + " người đang chờ.";
            }

            return {
                text: replyText,
                actions: [{ label: "Đến trang đặt lịch", value: "Tôi muốn đặt lịch" }]
            };
        }
    };

    /* =========================
       INJECT TO GLOBAL API
    ========================= */
    function init() {
        // Đảm bảo window.API tồn tại (từ api_client.js)
        window.API = window.API || {};

        // Bơm các hàm Mock vào hệ thống nếu API thật chưa có
        for (const [key, func] of Object.entries(mockMethods)) {
            if (!window.API[key]) {
                window.API[key] = func;
            }
        }
        
        console.log("🟢 SVMS Mock Backend initialized and injected successfully.");
    }

    return { init, DB, methods: mockMethods };
})();

// Tự động khởi chạy Mock Backend
MockBackend.init();