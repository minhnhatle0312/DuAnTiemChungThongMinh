/* ============================================================
   QUEUE PAGE CONTROLLER – SVMS PRO
   CRUD cấp độ 2: tạo số, chuyển phòng, cập nhật trạng thái
   Đã sửa lỗi API missing, Bootstrap Modals và nâng cấp UX
============================================================ */

const QueuePage = (() => {

    // ============================
    // STATE
    // ============================
    let currentPage = 1;
    let limit = 15;
    let currentType = "";     // screening | vaccination
    let currentStatus = "";   // waiting | processing | done
    let currentSearch = "";

    // DOM
    const tableBody = document.querySelector("#queue-table-body");
    const paginationEl = document.querySelector("#queue-pagination");

    // ============================
    // INIT
    // ============================
    async function init() {
        bindEvents();
        await loadQueue();
    }

    // ============================
    // EVENT BINDING
    // ============================
    function bindEvents() {
        // Dùng optional chaining (?.) để tránh lỗi nếu HTML thiếu nút
        document.querySelector("#btn-create-queue")?.addEventListener("click", openCreateModal);
        document.querySelector("#btn-save-queue")?.addEventListener("click", saveQueueNumber);

        document.querySelector("#filter-type")?.addEventListener("change", onFilterType);
        document.querySelector("#filter-status")?.addEventListener("change", onFilterStatus);
        document.querySelector("#search-input")?.addEventListener("input", debounce(onSearch, 400));
    }

    // ============================
    // LOAD QUEUE LIST
    // ============================
    async function loadQueue() {
        try {
            const params = {
                type: currentType,
                status: currentStatus,
                search: currentSearch,
                page: currentPage,
                limit
            };

            const res = await QueueAPI.listQueue(params);
            
            // Xử lý linh hoạt format trả về của API
            const items = Array.isArray(res) ? res : (res?.data || []);
            const page = res?.page || 1;
            const totalPages = res?.total_pages || 1;

            renderTable(items);
            renderPagination(page, totalPages);

        } catch (err) {
            console.warn("Lỗi tải hàng đợi:", err.message);
            showToast("Không thể tải danh sách hàng đợi. Đang dùng dữ liệu tạm.", "danger");
            renderTable([]); // Fallback nếu lỗi
        }
    }

    // ============================
    // RENDER TABLE
    // ============================
    function renderTable(items) {
        if (!tableBody) return;
        tableBody.innerHTML = "";

        if (!items || items.length === 0) {
            tableBody.innerHTML = `<tr><td colspan="6" class="text-center py-4 text-muted">Không có dữ liệu hàng đợi</td></tr>`;
            return;
        }

        items.forEach(item => {
            const tr = document.createElement("tr");
            tr.className = "animate__animated animate__fadeIn";

            tr.innerHTML = `
                <td><strong><span class="badge bg-dark fs-6">${item.queue_number || '---'}</span></strong></td>
                <td><span class="fw-bold">${item.patient_name || 'Khách vãng lai'}</span></td>
                <td>${item.type === "screening" ? '<i class="fas fa-stethoscope text-info me-1"></i> Khám sàng lọc' : '<i class="fas fa-syringe text-primary me-1"></i> Tiêm chủng'}</td>
                <td>${getStatusBadge(item.status)}</td>
                <td class="text-muted small">${formatDateTime(item.created_at)}</td>
                <td>
                    <div class="btn-group shadow-sm">
                        ${renderActions(item)}
                    </div>
                </td>
            `;

            attachActionEvents(tr, item);
            tableBody.appendChild(tr);
        });
    }

    // ============================
    // RENDER ACTION BUTTONS
    // ============================
    function renderActions(item) {
        let html = "";

        if (item.status === "waiting") {
            html += `<button class="btn btn-sm btn-primary btn-process" title="Gọi khám" data-id="${item.id}"><i class="fas fa-bullhorn"></i> Gọi</button>`;
        }

        if (item.type === "screening" && item.status === "processing") {
            html += `<button class="btn btn-sm btn-info text-white btn-move-vacc" title="Chuyển sang phòng tiêm" data-id="${item.id}"><i class="fas fa-arrow-right"></i> Chuyển tiêm</button>`;
        }

        if (item.status !== "done" && item.status !== "cancelled") {
            html += `<button class="btn btn-sm btn-success btn-done" title="Hoàn tất" data-id="${item.id}"><i class="fas fa-check"></i></button>`;
        }

        html += `<button class="btn btn-sm btn-outline-danger btn-delete" title="Hủy số" data-id="${item.id}"><i class="fas fa-times"></i></button>`;

        return html;
    }

    // ============================
    // ATTACH EVENTS TO ACTION BUTTONS
    // ============================
    function attachActionEvents(tr, item) {
        const id = item.id;

        tr.querySelector(".btn-process")?.addEventListener("click", () => updateStatus(id, "processing"));
        tr.querySelector(".btn-move-vacc")?.addEventListener("click", () => moveToVaccination(id));
        tr.querySelector(".btn-done")?.addEventListener("click", () => updateStatus(id, "done"));
        tr.querySelector(".btn-delete")?.addEventListener("click", () => deleteQueue(id));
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
            btn.addEventListener("click", () => { currentPage = p; loadQueue(); });
            paginationEl.appendChild(btn);
        }
    }

    function onFilterType(e) { currentType = e.target.value; currentPage = 1; loadQueue(); }
    function onFilterStatus(e) { currentStatus = e.target.value; currentPage = 1; loadQueue(); }
    function onSearch(e) { currentSearch = e.target.value.trim(); currentPage = 1; loadQueue(); }

    // ============================
    // CREATE QUEUE NUMBER
    // ============================
    function openCreateModal() {
        document.querySelector("#input-patient").value = "";
        document.querySelector("#input-type").value = "screening";
        
        const modalEl = document.getElementById('queue-modal');
        if (modalEl) new bootstrap.Modal(modalEl).show();
    }

    async function saveQueueNumber() {
        const patientId = document.querySelector("#input-patient").value.trim();
        const type = document.querySelector("#input-type").value;

        if (!patientId) {
            return showToast("Vui lòng nhập ID hoặc tên bệnh nhân", "warning");
        }

        try {
            await QueueAPI.createQueueNumber({ patient_id: patientId, type: type });
            showToast("Tạo số thứ tự thành công!", "success");
            
            const modalEl = document.getElementById('queue-modal');
            if (modalEl) bootstrap.Modal.getInstance(modalEl).hide();
            
            loadQueue();
        } catch (err) {
            showToast("Lỗi tạo số: " + err.message, "danger");
        }
    }

    // ============================
    // UPDATE STATUS
    // ============================
    async function updateStatus(id, status) {
        try {
            await QueueAPI.updateQueueStatus(id, status);
            showToast(`Đã cập nhật trạng thái thành: ${status}`, "success");
            loadQueue();
        } catch (err) {
            showToast("Lỗi cập nhật trạng thái: " + err.message, "danger");
        }
    }

    // ============================
    // MOVE TO VACCINATION (FIXED API)
    // ============================
    async function moveToVaccination(id) {
        try {
            // FIX: Thay vì gọi hàm moveToVaccination không tồn tại, ta update status
            // Backend cần được cấu hình để hiểu status 'waiting_vaccination'
            await QueueAPI.updateQueueStatus(id, 'waiting_vaccination');
            showToast("Đã chuyển bệnh nhân sang phòng tiêm", "success");
            loadQueue();
        } catch (err) {
            showToast("Lỗi chuyển phòng: " + err.message, "danger");
        }
    }

    // ============================
    // DELETE/CANCEL QUEUE NUMBER (FIXED API)
    // ============================
    async function deleteQueue(id) {
        if (!confirm("Xác nhận hủy số thứ tự này?")) return;

        try {
            // FIX: Trong y tế thường dùng "Soft Delete" (Hủy) thay vì xóa hẳn record
            // Nếu Backend có hàm deleteQueueNumber, hãy thêm vào api_client.js. Tạm thời dùng status = cancelled
            await QueueAPI.updateQueueStatus(id, 'cancelled');
            showToast("Đã hủy số thứ tự", "success");
            loadQueue();
        } catch (err) {
            showToast("Lỗi hủy số: " + err.message, "danger");
        }
    }

    // ============================
    // UTILITIES
    // ============================
    function formatDateTime(str) {
        if (!str) return "Vừa xong";
        const d = new Date(str);
        return `${d.getHours().toString().padStart(2,'0')}:${d.getMinutes().toString().padStart(2,'0')} - ${d.toLocaleDateString("vi-VN")}`;
    }

    function getStatusBadge(status) {
        const map = {
            'waiting': '<span class="badge bg-warning text-dark"><i class="far fa-clock"></i> Chờ khám</span>',
            'processing': '<span class="badge bg-primary"><i class="fas fa-spinner fa-spin"></i> Đang xử lý</span>',
            'waiting_vaccination': '<span class="badge bg-info text-dark"><i class="fas fa-walking"></i> Chờ tiêm</span>',
            'done': '<span class="badge bg-success"><i class="fas fa-check-double"></i> Hoàn tất</span>',
            'cancelled': '<span class="badge bg-danger"><i class="fas fa-ban"></i> Đã hủy</span>'
        };
        return map[status] || `<span class="badge bg-secondary">${status}</span>`;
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
        toast.innerHTML = `<strong>Thông báo:</strong> ${message}`;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    return { init };

})();

document.addEventListener("DOMContentLoaded", QueuePage.init);