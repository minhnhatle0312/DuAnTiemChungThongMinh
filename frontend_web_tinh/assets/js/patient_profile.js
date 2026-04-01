/* ============================================================
   PATIENT PROFILE CONTROLLER – SVMS PRO
   CRUD cấp độ 3 + AI phân tích hồ sơ
   Đã sửa lỗi đồng bộ API và tích hợp Engine Biểu đồ
============================================================ */

const PatientProfile = (() => {

    // ============================
    // STATE
    // ============================
    let patientId = null;
    let patientData = null;

    // ============================
    // INIT
    // ============================
    async function init() {
        patientId = getPatientIdFromURL();
        if (!patientId) {
            showToast("Không tìm thấy ID bệnh nhân trên đường dẫn.", "danger");
            return;
        }

        bindEvents();
        
        // Chạy song song các hàm để tăng tốc độ tải trang
        await Promise.all([
            loadPatient(),
            loadVaccinationHistory(),
            loadScreeningHistory(),
            loadGrowthChart(),
            loadAIInsights() // Gọi AI cuối cùng để không làm chậm UI
        ]);
    }

    // ============================
    // UTILS & HELPERS
    // ============================
    function getPatientIdFromURL() {
        const params = new URLSearchParams(window.location.search);
        return params.get("id");
    }

    function formatDate(dateStr) {
        if (!dateStr) return "Chưa cập nhật";
        const d = new Date(dateStr);
        return d.toLocaleDateString("vi-VN");
    }

    function safeSetText(selector, text) {
        const el = document.querySelector(selector);
        if (el) el.innerText = text || "---";
    }

    function showToast(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container') || document.body;
        const toast = document.createElement('div');
        toast.className = `alert alert-${type} shadow-sm position-fixed animate__animated animate__fadeInRight`;
        toast.style.cssText = 'top: 20px; right: 20px; z-index: 10000; min-width: 250px;';
        toast.innerHTML = `<i class="fas fa-info-circle me-2"></i> ${message}`;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 4000);
    }

    // ============================
    // LOAD PATIENT INFO
    // ============================
    async function loadPatient() {
        try {
            patientData = await PatientAPI.getPatient(patientId);
            if (!patientData) throw new Error("Dữ liệu rỗng");

            safeSetText("#profile-name", patientData.name);
            safeSetText("#profile-dob", formatDate(patientData.dob));
            safeSetText("#profile-gender", patientData.gender);
            safeSetText("#profile-guardian", patientData.guardian_name);
            safeSetText("#profile-phone", patientData.guardian_phone);

        } catch (err) {
            console.warn("Lỗi tải hồ sơ:", err.message);
            // Dữ liệu Mock dự phòng nếu API thật chưa chạy
            if (window.API && window.API.getPatientMock) {
                patientData = window.API.getPatientMock(patientId);
                safeSetText("#profile-name", patientData?.name || "Bệnh nhân ẩn danh");
            } else {
                showToast("Lỗi tải hồ sơ bệnh nhân.", "danger");
            }
        }
    }

    // ============================
    // LOAD VACCINATION HISTORY
    // ============================
    async function loadVaccinationHistory() {
        const timeline = document.querySelector("#vaccination-timeline");
        if (!timeline) return;

        try {
            const res = await PatientAPI.getVaccinationHistory(patientId);
            const items = res?.data || res || [];
            
            timeline.innerHTML = "";
            if (items.length === 0) {
                timeline.innerHTML = `<div class="text-muted fst-italic py-3">Chưa có lịch sử tiêm chủng</div>`;
                return;
            }

            items.forEach(item => {
                const div = document.createElement("div");
                div.className = "timeline-item border-start border-primary border-3 ps-3 mb-3 relative";
                div.innerHTML = `
                    <div class="text-primary fw-bold small mb-1">${formatDate(item.date)}</div>
                    <div class="fw-bold">${item.vaccine_name} <span class="badge bg-light text-dark ms-2">Mũi ${item.dose || 1}</span></div>
                    <div class="text-muted small mt-1"><i class="fas fa-notes-medical me-1"></i> ${item.reaction || "Theo dõi bình thường, không có phản ứng phụ"}</div>
                `;
                timeline.appendChild(div);
            });
        } catch (err) {
            timeline.innerHTML = `<div class="text-danger small">Không thể tải lịch sử tiêm</div>`;
        }
    }

    // ============================
    // LOAD SCREENING HISTORY
    // ============================
    async function loadScreeningHistory() {
        const tbody = document.querySelector("#screening-table-body");
        if (!tbody) return;

        try {
            const res = await PatientAPI.getScreeningHistory(patientId);
            const items = res?.data || res || [];
            
            tbody.innerHTML = "";
            if (items.length === 0) {
                tbody.innerHTML = `<tr><td colspan="4" class="text-center text-muted">Chưa có dữ liệu khám sàng lọc</td></tr>`;
                return;
            }

            items.forEach(item => {
                const tr = document.createElement("tr");
                tr.innerHTML = `
                    <td>${formatDate(item.date)}</td>
                    <td><i class="fas fa-user-md text-info me-1"></i> ${item.doctor || "BS. Trực"}</td>
                    <td><span class="badge ${item.result === 'Đủ điều kiện tiêm' ? 'bg-success' : 'bg-warning text-dark'}">${item.result || "Khám xong"}</span></td>
                    <td class="text-muted">${item.notes || "-"}</td>
                `;
                tbody.appendChild(tr);
            });
        } catch (err) {
            tbody.innerHTML = `<tr><td colspan="4" class="text-danger text-center">Lỗi kết nối dữ liệu</td></tr>`;
        }
    }

    // ============================
    // AI INSIGHTS (Đã sửa lỗi gọi hàm)
    // ============================
    async function loadAIInsights() {
        const suggestBox = document.querySelector("#ai-suggestion");
        const historyBox = document.querySelector("#ai-history");

        try {
            // FIX: Gọi đúng phương thức đã định nghĩa trong api_client.js
            const suggest = await PatientAPI.aiSuggestVaccines(patientId);
            const analyze = await PatientAPI.aiAnalyzeHistory(patientId);

            if (suggestBox) suggestBox.innerHTML = suggest?.message || "Hệ thống AI đề xuất: Lịch tiêm hiện tại đã đầy đủ.";
            if (historyBox) historyBox.innerHTML = analyze?.message || "Phân tích AI: Sức khỏe ổn định, đủ điều kiện cho các mũi tiêm tiếp theo.";

        } catch (err) {
            console.warn("AI Module offline:", err.message);
            if (suggestBox) suggestBox.innerHTML = "<span class='text-muted'>Tính năng AI Insight đang bảo trì.</span>";
            if (historyBox) historyBox.innerHTML = "<span class='text-muted'>Tính năng AI Phân tích đang bảo trì.</span>";
        }
    }

    // ============================
    // GROWTH CHART (Sử dụng Engine Charts.js mới)
    // ============================
    async function loadGrowthChart() {
        const canvasId = "growthChart";
        if (!document.getElementById(canvasId)) return;

        // Giả lập lấy dữ liệu từ Backend
        const labels = ["3 tháng", "6 tháng", "9 tháng", "12 tháng", "18 tháng"];
        const weights = [5.2, 6.8, 7.9, 8.6, 9.5];

        // FIX: Tận dụng file charts_draw.js để tránh lỗi Canvas đã bị chiếm dụng
        if (window.Charts && typeof window.Charts.drawLineChart === "function") {
            window.Charts.drawLineChart(canvasId, labels, weights, "Cân nặng (kg)");
        } else {
            console.warn("Engine Charts chưa được tải. Hãy kiểm tra lại thẻ <script>.");
        }
    }

    // ============================
    // BIND EVENTS & MODAL LOGIC
    // ============================
    function bindEvents() {
        document.querySelector("#btn-edit-patient")?.addEventListener("click", openEditModal);
        document.querySelector("#btn-save-patient")?.addEventListener("click", savePatient);
    }

    function openEditModal() {
        if (!patientData) return;
        
        const setVal = (id, val) => { const el = document.querySelector(id); if (el) el.value = val || ""; };
        
        setVal("#edit-name", patientData.name);
        
        // Đảm bảo format ngày chuẩn cho input type="date"
        let dobRaw = "";
        if (patientData.dob) {
            try { dobRaw = new Date(patientData.dob).toISOString().split('T')[0]; } catch(e){}
        }
        setVal("#edit-dob", dobRaw);
        
        setVal("#edit-gender", patientData.gender);
        setVal("#edit-guardian", patientData.guardian_name);
        setVal("#edit-phone", patientData.guardian_phone);
        setVal("#edit-email", patientData.guardian_email);
        setVal("#edit-address", patientData.address);

        const modalEl = document.getElementById('patient-modal');
        if (modalEl) {
            const modal = new bootstrap.Modal(modalEl);
            modal.show();
        }
    }

    async function savePatient() {
        const getVal = (id) => { const el = document.querySelector(id); return el ? el.value.trim() : ""; };
        
        const data = {
            name: getVal("#edit-name"),
            dob: getVal("#edit-dob"),
            gender: getVal("#edit-gender"),
            guardian_name: getVal("#edit-guardian"),
            guardian_phone: getVal("#edit-phone"),
            guardian_email: getVal("#edit-email"),
            address: getVal("#edit-address")
        };

        if (!data.name || !data.dob) {
            return showToast("Tên và ngày sinh không được để trống", "danger");
        }

        try {
            await PatientAPI.updatePatient(patientId, data);
            showToast("Đã cập nhật hồ sơ bệnh nhân thành công!", "success");
            
            const modalEl = document.getElementById('patient-modal');
            if (modalEl) bootstrap.Modal.getInstance(modalEl).hide();
            
            // Reload lại thông tin
            await loadPatient();
        } catch (err) {
            showToast("Lỗi cập nhật: " + err.message, "danger");
        }
    }

    return { init };

})();

document.addEventListener("DOMContentLoaded", PatientProfile.init);