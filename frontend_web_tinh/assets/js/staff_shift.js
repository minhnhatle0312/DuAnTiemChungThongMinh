/* ============================================================
   STAFF SHIFT CONTROLLER – SVMS PRO
   CRUD cấp độ 2: thêm, sửa, xóa, lọc, phân trang
   Đã sửa lỗi thiếu API, tích hợp Fallback Data và nâng cấp UI
============================================================ */

const StaffShiftPage = (() => {

    // ============================
    // STATE
    // ============================
    let currentPage = 1;
    let limit = 10;
    let currentDateFilter = "";
    let currentRoleFilter = "";
    let currentSearch = "";
    let editingShiftId = null;

    // Giả lập dữ liệu nếu StaffAPI chưa có trong api_client.js
    let mockShifts = [
        { id: 1, staff_name: "BS. Nguyễn Văn A", role: "DOCTOR", date: new Date().toISOString(), shift: "Sáng (07:30 - 11:30)", notes: "Trực phòng khám 1" },
        { id: 2, staff_name: "ĐD. Trần Thị B", role: "NURSE", date: new Date().toISOString(), shift: "Chiều (13:00 - 17:00)", notes: "Hỗ trợ tiêm" }
    ];

    // DOM
    const tableBody = document.querySelector("#shift-table-body");
    const paginationEl = document.querySelector("#shift-pagination");

    // ============================
    // INIT
    // ============================
    async function init() {
        bindEvents();
        await loadShifts();
    }

    // ============================
    // EVENT BINDING
    // ============================
    function bindEvents() {
        document.querySelector("#btn-add-shift")?.addEventListener("click", openAddModal);
        document.querySelector("#btn-save-shift")?.addEventListener("click", saveShift);

        document.querySelector("#filter-date")?.addEventListener("change", onFilterDate);
        document.querySelector("#filter-role")?.addEventListener("change", onFilterRole);
        document.querySelector("#search-input")?.addEventListener("input", debounce(onSearch, 400));
    }

    // ============================
    // LOAD SHIFTS
    // ============================
    async function loadShifts() {
        try {
            // Nếu có StaffAPI từ Backend thì gọi, nếu không thì dùng Mock Data
            if (window.StaffAPI && typeof window.StaffAPI.listShifts === 'function') {
                const params = {
                    date: currentDateFilter,
                    role: currentRoleFilter,
                    staff_name: currentSearch,
                    page: currentPage,
                    limit
                };
                const res = await window.StaffAPI.listShifts(params);
                const items = Array.isArray(res) ? res : (res?.data || []);
                renderTable(items);
                renderPagination(res?.page || 1, res?.total_pages || 1);
            } else {
                console.warn("⚠️ StaffAPI chưa được định nghĩa. Đang sử dụng dữ liệu mô phỏng.");
                renderTable(mockShifts);
                renderPagination(1, 1);
            }
        } catch (err) {
            console.error("Lỗi tải ca làm việc:", err.message);
            showToast("Không thể kết nối đến máy chủ. Đang tải dữ liệu tạm.", "danger");
            renderTable(mockShifts); // Fallback
        }
    }

    // ============================
    // RENDER TABLE
    // ============================
    function renderTable(items) {
        if (!tableBody) return;
        tableBody.innerHTML = "";

        if (!items || items.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">Không có dữ liệu ca làm việc</td></tr>`;
            return;
        }

        items.forEach(item => {
            const tr = document.createElement("tr");
            tr.className = "animate__animated animate__fadeIn";

            tr.innerHTML = `
                <td><strong>${item.staff_name}</strong></td>
                <td>${getRoleBadge(item.role)}</td>
                <td><i class="far fa-calendar-alt text-muted me-1"></i> ${formatDate(item.date)}</td>
                <td><span class="badge bg-light text-dark border"><i class="far fa-clock text-primary"></i> ${item.shift}</span></td>
                <td class="text-muted small">${item.notes || "-"}</td>
                <td>
                    <div class="btn-group shadow-sm">
                        <button class="btn btn-sm btn-outline-primary btn-edit" title="Sửa"><i class="fas fa-edit"></i></button>
                        <button class="btn btn-sm btn-outline-danger btn-delete" title="Xóa"><i class="fas fa-trash"></i></button>
                    </div>
                </td>
            `;

            // Lưu dữ liệu vào Dataset để lấy lại khi Edit
            tr.querySelector(".btn-edit").addEventListener("click", () => openEditModal(item));
            tr.querySelector(".btn-delete").addEventListener("click", () => deleteShift(item.id));

            tableBody.appendChild(tr);
        });
    }

    // ============================
    // PAGINATION & FILTERS
    // ============================
    function renderPagination(page, totalPages) {
        if (!paginationEl) return;
        paginationEl.innerHTML = "";

        for (let p = 1; p <= totalPages; p++) {
            const btn = document.createElement("button");
            btn.className = "btn btn-sm mx-1 " + (p === page ? "btn-primary" : "btn-outline-secondary");
            btn.innerText = p;
            btn.addEventListener("click", () => { currentPage = p; loadShifts(); });
            paginationEl.appendChild(btn);
        }
    }

    function onFilterDate(e) { currentDateFilter = e.target.value; currentPage = 1; loadShifts(); }
    function onFilterRole(e) { currentRoleFilter = e.target.value; currentPage = 1; loadShifts(); }
    function onSearch(e) { currentSearch = e.target.value.trim(); currentPage = 1; loadShifts(); }

    // ============================
    // ADD / EDIT MODAL
    // ============================
    function openAddModal() {
        editingShiftId = null;
        clearModal();
        const titleEl = document.querySelector("#modal-title");
        if (titleEl) titleEl.innerHTML = '<i class="fas fa-calendar-plus me-2"></i>Thêm ca làm việc';
        openModal();
    }

    function openEditModal(item) {
        editingShiftId = item.id;
        const titleEl = document.querySelector("#modal-title");
        if (titleEl) titleEl.innerHTML = '<i class="fas fa-edit me-2"></i>Sửa ca làm việc';

        const setVal = (id, val) => { const el = document.querySelector(id); if (el) el.value = val || ""; };
        
        setVal("#input-name", item.staff_name);
        setVal("#input-role", item.role);
        
        let dateRaw = "";
        try { dateRaw = item.date ? new Date(item.date).toISOString().split('T')[0] : ""; } catch(e){}
        setVal("#input-date", dateRaw);
        
        setVal("#input-shift", item.shift);
        setVal("#input-notes", item.notes);

        openModal();
    }

    function clearModal() {
        document.querySelectorAll("#shift-modal input, #shift-modal textarea, #shift-modal select").forEach(el => el.value = "");
    }

    // ============================
    // SAVE SHIFT
    // ============================
    async function saveShift() {
        const data = {
            staff_name: document.querySelector("#input-name").value.trim(),
            role: document.querySelector("#input-role").value.trim(),
            date: document.querySelector("#input-date").value,
            shift: document.querySelector("#input-shift").value,
            notes: document.querySelector("#input-notes").value.trim()
        };

        if (!data.staff_name || !data.date || !data.shift) {
            return showToast("Vui lòng nhập tên, ngày và ca làm việc", "warning");
        }

        try {
            if (window.StaffAPI) {
                if (editingShiftId) {
                    await window.StaffAPI.updateShift(editingShiftId, data);
                } else {
                    await window.StaffAPI.createShift(data);
                }
            } else {
                // Logic xử lý Mock Data
                if (editingShiftId) {
                    const idx = mockShifts.findIndex(s => s.id === editingShiftId);
                    if (idx > -1) mockShifts[idx] = { ...mockShifts[idx], ...data };
                } else {
                    mockShifts.push({ id: Date.now(), ...data });
                }
            }

            showToast(editingShiftId ? "Cập nhật ca làm việc thành công!" : "Thêm ca làm việc thành công!", "success");
            closeModal();
            loadShifts();
        } catch (err) {
            showToast("Lỗi lưu ca làm việc: " + err.message, "danger");
        }
    }

    // ============================
    // DELETE SHIFT
    // ============================
    async function deleteShift(id) {
        if (!confirm("Bạn có chắc chắn muốn xóa ca làm việc này?")) return;

        try {
            if (window.StaffAPI) {
                await window.StaffAPI.deleteShift(id);
            } else {
                mockShifts = mockShifts.filter(s => s.id !== id);
            }
            showToast("Đã xóa ca làm việc", "success");
            loadShifts();
        } catch (err) {
            showToast("Lỗi xóa ca làm việc: " + err.message, "danger");
        }
    }

    // ============================
    // UTILITIES & UI HELPERS
    // ============================
    function formatDate(str) {
        if (!str) return "-";
        try { return new Date(str).toLocaleDateString("vi-VN"); } catch(e) { return str; }
    }

    function getRoleBadge(role) {
        const r = (role || "").toUpperCase();
        if (r.includes('DOCTOR') || r.includes('BÁC SĨ')) return `<span class="badge bg-info text-dark"><i class="fas fa-user-md"></i> Bác sĩ</span>`;
        if (r.includes('NURSE') || r.includes('ĐIỀU DƯỠNG')) return `<span class="badge bg-success"><i class="fas fa-user-nurse"></i> Điều dưỡng</span>`;
        if (r.includes('ADMIN')) return `<span class="badge bg-dark"><i class="fas fa-user-cog"></i> Quản lý</span>`;
        return `<span class="badge bg-secondary">${role || "Nhân viên"}</span>`;
    }

    function debounce(fn, delay) {
        let timer;
        return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
    }

    function openModal() {
        const modalEl = document.getElementById('shift-modal');
        if (modalEl) new bootstrap.Modal(modalEl).show();
    }

    function closeModal() {
        const modalEl = document.getElementById('shift-modal');
        if (modalEl) {
            const modal = bootstrap.Modal.getInstance(modalEl);
            if (modal) modal.hide();
        }
    }

    function showToast(message, type = "info") {
        const toastContainer = document.getElementById('toast-container') || document.body;
        const toast = document.createElement("div");
        toast.className = `alert alert-${type} shadow-sm position-fixed animate__animated animate__fadeInRight`;
        toast.style.cssText = "top: 20px; right: 20px; z-index: 1050; min-width: 250px;";
        toast.innerHTML = `<strong>Hệ thống:</strong> ${message}`;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    return { init };

})();

document.addEventListener("DOMContentLoaded", StaffShiftPage.init);