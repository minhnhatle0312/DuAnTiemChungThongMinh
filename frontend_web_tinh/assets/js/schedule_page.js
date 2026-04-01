/* ============================================================
   SCHEDULE PAGE CONTROLLER – SVMS PRO
   CRUD cấp độ 2 + AI gợi ý thời gian + kiểm tra trùng lịch
   Đã đồng bộ API, sửa lỗi Bootstrap Modal và thêm Toast UI
============================================================ */

const SchedulePage = (() => {

    // ============================
    // STATE
    // ============================
    let currentPage = 1;
    let limit = 10;
    let currentSearch = "";
    let currentDateFilter = "";
    let currentClinicFilter = "";
    let editingAppointmentId = null;

    // DOM
    const tableBody = document.querySelector("#schedule-table-body");
    const paginationEl = document.querySelector("#schedule-pagination");

    // ============================
    // INIT
    // ============================
    async function init() {
        bindEvents();
        await loadAppointments();
    }

    // ============================
    // EVENT BINDING
    // ============================
    function bindEvents() {
        document.querySelector("#btn-add-appointment")?.addEventListener("click", openAddModal);
        document.querySelector("#btn-save-appointment")?.addEventListener("click", saveAppointment);

        document.querySelector("#search-input")?.addEventListener("input", debounce(onSearch, 400));
        document.querySelector("#filter-date")?.addEventListener("change", onFilterDate);
        document.querySelector("#filter-clinic")?.addEventListener("change", onFilterClinic);

        document.querySelector("#btn-ai-suggest")?.addEventListener("click", aiSuggestTime);
        document.querySelector("#input-date")?.addEventListener("change", aiCheckConflicts);
        document.querySelector("#input-time")?.addEventListener("change", aiCheckConflicts);
    }

    // ============================
    // LOAD APPOINTMENTS
    // ============================
    async function loadAppointments() {
        try {
            const params = {
                page: currentPage,
                limit,
                search: currentSearch,
                date: currentDateFilter,
                clinic: currentClinicFilter
            };

            const res = await ScheduleAPI.listAppointments(params);
            
            const items = Array.isArray(res) ? res : (res?.data || []);
            const page = res?.page || 1;
            const totalPages = res?.total_pages || 1;

            renderTable(items);
            renderPagination(page, totalPages);
        } catch (err) {
            console.warn("Lỗi tải lịch hẹn:", err.message);
            showToast("Không thể tải dữ liệu lịch hẹn từ máy chủ.", "danger");
            renderTable([]); // Fallback
        }
    }

    // ============================
    // RENDER TABLE
    // ============================
    function renderTable(items) {
        if (!tableBody) return;
        tableBody.innerHTML = "";

        if (!items || items.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">Chưa có lịch hẹn nào</td></tr>`;
            return;
        }

        items.forEach(item => {
            const tr = document.createElement("tr");
            tr.className = "animate__animated animate__fadeIn";

            // Đồng bộ tên trường dữ liệu giống với dashboard.js
            const patientName = item.patient_name || item.patient || "Khách vãng lai";
            const vaccineName = item.vaccine_name || item.vaccine || "Tư vấn";
            const dateStr = item.scheduled_at || item.date;

            tr.innerHTML = `
                <td><strong>${patientName}</strong></td>
                <td><i class="fas fa-syringe text-primary me-1"></i> ${vaccineName}</td>
                <td>${formatDateObj(dateStr).date}</td>
                <td><span class="badge bg-light text-dark border"><i class="far fa-clock"></i> ${item.time || formatDateObj(dateStr).time}</span></td>
                <td>${item.clinic || "Phòng chung"}</td>
                <td>${getStatusBadge(item.status)}</td>
                <td>
                    <div class="btn-group shadow-sm">
                        <button class="btn btn-sm btn-outline-primary btn-edit" title="Chỉnh sửa"><i class="fas fa-edit"></i></button>
                        <button class="btn btn-sm btn-outline-danger btn-delete" title="Hủy lịch"><i class="fas fa-times"></i></button>
                    </div>
                </td>
            `;

            tr.querySelector(".btn-edit").addEventListener("click", () => openEditModal(item));
            tr.querySelector(".btn-delete").addEventListener("click", () => cancelAppointment(item.id));

            tableBody.appendChild(tr);
        });
    }

    // ============================
    // PAGINATION
    // ============================
    function renderPagination(page, totalPages) {
        if (!paginationEl) return;
        paginationEl.innerHTML = "";

        for (let p = 1; p <= totalPages; p++) {
            const btn = document.createElement("button");
            btn.className = "btn btn-sm mx-1 " + (p === page ? "btn-primary" : "btn-outline-secondary");
            btn.innerText = p;
            btn.addEventListener("click", () => { currentPage = p; loadAppointments(); });
            paginationEl.appendChild(btn);
        }
    }

    // ============================
    // FILTERS
    // ============================
    function onSearch(e) { currentSearch = e.target.value.trim(); currentPage = 1; loadAppointments(); }
    function onFilterDate(e) { currentDateFilter = e.target.value; currentPage = 1; loadAppointments(); }
    function onFilterClinic(e) { currentClinicFilter = e.target.value; currentPage = 1; loadAppointments(); }

    // ============================
    // ADD / EDIT MODAL
    // ============================
    function openAddModal() {
        editingAppointmentId = null;
        clearModal();
        const titleEl = document.querySelector("#modal-title");
        if (titleEl) titleEl.innerHTML = '<i class="fas fa-calendar-plus me-2"></i> Tạo lịch hẹn mới';
        openModal();
    }

    function openEditModal(item) {
        editingAppointmentId = item.id;
        const titleEl = document.querySelector("#modal-title");
        if (titleEl) titleEl.innerHTML = '<i class="fas fa-edit me-2"></i> Cập nhật lịch hẹn';

        const setVal = (id, val) => { const el = document.querySelector(id); if (el) el.value = val || ""; };
        
        setVal("#input-patient", item.patient_id || "");
        setVal("#input-vaccine", item.vaccine || item.vaccine_name || "");
        
        const dateTimeInfo = formatDateObj(item.scheduled_at || item.date);
        setVal("#input-date", dateTimeInfo.rawDate);
        setVal("#input-time", item.time || dateTimeInfo.time);
        
        setVal("#input-clinic", item.clinic || "");
        setVal("#input-notes", item.notes || "");

        openModal();
    }

    function clearModal() {
        document.querySelectorAll("#schedule-modal input, #schedule-modal textarea, #schedule-modal select").forEach(el => el.value = "");
    }

    // ============================
    // SAVE APPOINTMENT
    // ============================
    async function saveAppointment() {
        const data = {
            patient_id: document.querySelector("#input-patient").value.trim(),
            vaccine: document.querySelector("#input-vaccine").value.trim(),
            date: document.querySelector("#input-date").value,
            time: document.querySelector("#input-time").value,
            clinic: document.querySelector("#input-clinic").value.trim(),
            notes: document.querySelector("#input-notes").value.trim()
        };

        if (!data.patient_id || !data.date || !data.time) {
            return showToast("Vui lòng nhập ID bệnh nhân, ngày và giờ", "warning");
        }

        // Tạo trường scheduled_at để chuẩn hóa cho backend
        data.scheduled_at = `${data.date}T${data.time}:00`;

        try {
            if (editingAppointmentId) {
                await ScheduleAPI.updateAppointment(editingAppointmentId, data);
                showToast("Cập nhật lịch hẹn thành công!", "success");
            } else {
                await ScheduleAPI.createAppointment(data);
                showToast("Tạo lịch hẹn thành công!", "success");
            }

            closeModal();
            loadAppointments();
        } catch (err) {
            showToast("Lỗi lưu lịch hẹn: " + err.message, "danger");
        }
    }

    // ============================
    // CANCEL APPOINTMENT
    // ============================
    async function cancelAppointment(id) {
        if (!confirm("Bạn có chắc chắn muốn hủy lịch hẹn này?")) return;

        try {
            // Thay vì dùng hàm cancel riêng, cập nhật status để đồng bộ
            await ScheduleAPI.updateAppointment(id, { status: 'cancelled' });
            showToast("Đã hủy lịch hẹn", "success");
            loadAppointments();
        } catch (err) {
            showToast("Lỗi hủy lịch: " + err.message, "danger");
        }
    }

    // ============================
    // AI: SUGGEST TIME (Đã sửa gọi đúng API)
    // ============================
    async function aiSuggestTime() {
        const patientId = document.querySelector("#input-patient").value;
        const date = document.querySelector("#input-date").value;

        if (!patientId || !date) {
            return showToast("Vui lòng chọn Bệnh nhân và Ngày trước khi gọi AI", "info");
        }

        const btn = document.querySelector("#btn-ai-suggest");
        const originalText = btn.innerHTML;
        btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Đang tính toán...';
        btn.disabled = true;

        try {
            // FIX: Gọi ScheduleAPI thay vì AIAPI
            const res = await ScheduleAPI.aiSuggestTime(patientId, date);
            if (res && res.suggested_time) {
                document.querySelector("#input-time").value = res.suggested_time;
                showToast("✨ AI đã tìm được khung giờ tối ưu: " + res.suggested_time, "success");
            }
        } catch (err) {
            showToast("Lỗi AI gợi ý: " + err.message, "warning");
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    }

    // ============================
    // AI: CHECK CONFLICTS (Đã sửa gọi đúng API)
    // ============================
    async function aiCheckConflicts() {
        const patientId = document.querySelector("#input-patient").value;
        const date = document.querySelector("#input-date").value;
        const time = document.querySelector("#input-time").value;

        if (!patientId || !date || !time) return;

        try {
            // FIX: Gọi ScheduleAPI thay vì AIAPI
            const res = await ScheduleAPI.aiCheckConflicts(patientId, `${date}T${time}`);
            if (res && res.conflict) {
                showToast(`⚠️ AI Cảnh báo: Trùng lịch! ${res.reason || ''}`, "danger");
            }
        } catch (err) {
            console.warn("AI conflict check offline:", err.message);
        }
    }

    // ============================
    // UTILITIES & UI HELPERS
    // ============================
    function formatDateObj(dateStr) {
        if (!dateStr) return { date: "-", time: "-", rawDate: "" };
        try {
            const d = new Date(dateStr);
            if (isNaN(d.getTime())) return { date: dateStr, time: "-", rawDate: dateStr };
            
            return {
                date: d.toLocaleDateString("vi-VN"),
                time: `${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')}`,
                rawDate: d.toISOString().split('T')[0]
            };
        } catch(e) {
            return { date: "-", time: "-", rawDate: "" };
        }
    }

    function getStatusBadge(status) {
        const map = {
            'scheduled': '<span class="badge bg-primary">Đã đặt</span>',
            'confirmed': '<span class="badge bg-info text-dark">Đã xác nhận</span>',
            'in-progress': '<span class="badge bg-warning text-dark">Đang xử lý</span>',
            'completed': '<span class="badge bg-success">Hoàn thành</span>',
            'cancelled': '<span class="badge bg-danger">Đã hủy</span>'
        };
        return map[status] || `<span class="badge bg-secondary">${status || 'Chờ'}</span>`;
    }

    function debounce(fn, delay) {
        let timer;
        return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
    }

    function showToast(message, type = "info") {
        const toastContainer = document.getElementById('toast-container') || document.body;
        const toast = document.createElement("div");
        toast.className = `alert alert-${type} shadow-sm position-fixed animate__animated animate__fadeInRight`;
        toast.style.cssText = "top: 20px; right: 20px; z-index: 1050; min-width: 280px;";
        toast.innerHTML = `<strong>SVMS Pro:</strong> ${message}`;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 4000);
    }

    function openModal() {
        const modalEl = document.getElementById('schedule-modal');
        if (modalEl) new bootstrap.Modal(modalEl).show();
    }

    function closeModal() {
        const modalEl = document.getElementById('schedule-modal');
        if (modalEl) {
            const modal = bootstrap.Modal.getInstance(modalEl);
            if (modal) modal.hide();
        }
    }

    return { init };

})();

document.addEventListener("DOMContentLoaded", SchedulePage.init);