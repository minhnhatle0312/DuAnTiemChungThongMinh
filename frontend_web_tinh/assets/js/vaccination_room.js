/* ============================================================
   VACCINATION ROOM CONTROLLER – SVMS PRO
   CRUD cấp độ 2: nhận bệnh nhân, tiêm, hoàn tất, ghi chú
   Tự động cập nhật hàng đợi + lịch sử tiêm + kho vắc xin
   Tích hợp UI Toast và Fallback Data chống lỗi Connection Refused
============================================================ */

const VaccinationRoom = (() => {

    // ============================
    // STATE
    // ============================
    let currentPatient = null;
    let currentQueueId = null;

    // Giả lập dữ liệu phòng tiêm khi Backend sập (ERR_CONNECTION_REFUSED)
    let mockWaitingList = [
        { id: 101, queue_number: "V001", patient_name: "Bé Nguyễn A", patient_id: "P-001", status: "waiting_vaccination" },
        { id: 102, queue_number: "V002", patient_name: "Lê Văn C", patient_id: "P-002", status: "waiting_vaccination" }
    ];

    // DOM Elements
    const patientInfoBox = document.querySelector("#patient-info");
    const historyList = document.querySelector("#vaccination-history");
    const vaccineSelect = document.querySelector("#input-vaccine");
    const noteInput = document.querySelector("#input-note");
    const waitingListEl = document.querySelector("#waiting-list");

    // ============================
    // INIT
    // ============================
    async function init() {
        bindEvents();
        await loadWaitingList();
        await loadVaccineList();
    }

    // ============================
    // EVENT BINDING
    // ============================
    function bindEvents() {
        document.querySelector("#btn-refresh")?.addEventListener("click", () => {
            showToast("Đang làm mới hàng đợi...", "info");
            loadWaitingList();
        });
        document.querySelector("#btn-start")?.addEventListener("click", startVaccination);
        document.querySelector("#btn-complete")?.addEventListener("click", completeVaccination);
    }

    // ============================
    // LOAD WAITING LIST (QUEUE)
    // ============================
    async function loadWaitingList() {
        try {
            if (window.QueueAPI && typeof QueueAPI.listQueue === 'function') {
                // Tìm những bệnh nhân có trạng thái chờ tiêm
                const res = await QueueAPI.listQueue({ status: "waiting_vaccination" });
                const items = Array.isArray(res) ? res : (res?.data || []);
                renderWaitingList(items);
            } else {
                throw new Error("QueueAPI chưa sẵn sàng");
            }
        } catch (err) {
            console.warn("⚠️ Mất kết nối Backend hàng đợi. Dùng dữ liệu tạm.");
            renderWaitingList(mockWaitingList);
        }
    }

    function renderWaitingList(items) {
        if (!waitingListEl) return;
        waitingListEl.innerHTML = "";

        if (!items || items.length === 0) {
            waitingListEl.innerHTML = `<div class="text-center text-muted py-4"><i class="fas fa-bed fa-2x mb-2"></i><br>Không có bệnh nhân chờ</div>`;
            return;
        }

        items.forEach(item => {
            const div = document.createElement("div");
            div.className = "waiting-item d-flex justify-content-between align-items-center p-3 mb-2 border rounded shadow-sm animate__animated animate__fadeIn";
            div.style.backgroundColor = "#f8f9fc";

            div.innerHTML = `
                <div>
                    <span class="badge bg-primary fs-6 me-2">${item.queue_number || 'V---'}</span>
                    <strong class="text-dark">${item.patient_name || 'Khách hàng'}</strong>
                </div>
                <button class="btn btn-sm btn-outline-success btn-select" data-id="${item.id}" data-patient="${item.patient_id}">
                    <i class="fas fa-hand-holding-medical"></i> Gọi vào
                </button>
            `;

            div.querySelector(".btn-select").addEventListener("click", () => selectPatient(item));
            waitingListEl.appendChild(div);
        });
    }

    // ============================
    // SELECT PATIENT
    // ============================
    async function selectPatient(queueItem) {
        currentQueueId = queueItem.id;
        showToast(`Đã gọi bệnh nhân: ${queueItem.patient_name}`, "info");

        try {
            if (window.PatientAPI && typeof PatientAPI.getPatient === 'function') {
                currentPatient = await PatientAPI.getPatient(queueItem.patient_id);
            } else {
                throw new Error("API Offline");
            }
        } catch (err) {
            console.warn("⚠️ Dùng dữ liệu hồ sơ giả lập.");
            // Dùng Mock Data nếu API sập
            currentPatient = (window.API && window.API.getPatientMock) 
                ? window.API.getPatientMock(queueItem.patient_id) 
                : { id: queueItem.patient_id, name: queueItem.patient_name, dob: "2025-01-01", gender: "Chưa rõ", guardian_name: "Chưa rõ", guardian_phone: "---" };
        }

        renderPatientInfo();
        await loadVaccinationHistory();
    }

    function renderPatientInfo() {
        if (!currentPatient || !patientInfoBox) return;

        patientInfoBox.innerHTML = `
            <h4 class="text-primary mb-3"><i class="fas fa-user-circle"></i> ${currentPatient.name}</h4>
            <div class="row">
                <div class="col-md-6"><p><strong>Ngày sinh:</strong> ${formatDate(currentPatient.dob)}</p></div>
                <div class="col-md-6"><p><strong>Giới tính:</strong> ${currentPatient.gender}</p></div>
                <div class="col-md-6"><p><strong>Người giám hộ:</strong> ${currentPatient.guardian_name}</p></div>
                <div class="col-md-6"><p><strong>SĐT:</strong> ${currentPatient.guardian_phone}</p></div>
            </div>
        `;
    }

    // ============================
    // LOAD VACCINATION HISTORY
    // ============================
    async function loadVaccinationHistory() {
        if (!currentPatient || !historyList) return;
        historyList.innerHTML = `<div class="text-center text-muted"><i class="fas fa-spinner fa-spin"></i> Đang tải...</div>`;

        try {
            let items = [];
            if (window.PatientAPI && typeof PatientAPI.getVaccinationHistory === 'function') {
                const res = await PatientAPI.getVaccinationHistory(currentPatient.id);
                items = res?.data || res || [];
            }
            renderHistory(items);
        } catch (err) {
            console.warn("Lỗi lịch sử tiêm, dùng mock trống.");
            renderHistory([]);
        }
    }

    function renderHistory(items) {
        historyList.innerHTML = "";

        if (!items || items.length === 0) {
            historyList.innerHTML = `<div class="text-muted fst-italic py-2">Chưa có lịch sử tiêm chủng trên hệ thống.</div>`;
            return;
        }

        items.forEach(item => {
            const div = document.createElement("div");
            div.className = "history-item border-start border-3 border-info ps-3 mb-3";
            div.innerHTML = `
                <div class="fw-bold text-dark">${item.vaccine_name} <span class="badge bg-light text-dark">Mũi ${item.dose || 1}</span></div>
                <div class="text-muted small"><i class="far fa-calendar-alt"></i> ${formatDate(item.date)}</div>
                <div class="small mt-1"><i class="fas fa-info-circle text-warning"></i> ${item.reaction || "Không ghi nhận phản ứng phụ"}</div>
            `;
            historyList.appendChild(div);
        });
    }

    // ============================
    // LOAD VACCINE LIST (Tự động quét từ Kho)
    // ============================
    async function loadVaccineList() {
        if (!vaccineSelect) return;
        try {
            let items = [];
            // Ưu tiên lấy trực tiếp từ Inventory để biết Vắc xin nào thực sự còn hàng
            if (window.InventoryAPI && typeof InventoryAPI.listBatches === 'function') {
                const res = await InventoryAPI.listBatches();
                const batches = Array.isArray(res) ? res : (res?.data || []);
                // Lọc ra các tên vắc xin duy nhất
                items = [...new Set(batches.map(b => b.name))].map(name => ({ name }));
            } else if (window.VaccineAPI && typeof VaccineAPI.listVaccines === 'function') {
                const res = await VaccineAPI.listVaccines({ limit: 200 });
                items = Array.isArray(res) ? res : (res?.data || []);
            } else {
                throw new Error("Không tìm thấy API Vắc xin/Kho");
            }
            renderVaccineSelect(items);
        } catch (err) {
            console.warn("Dùng danh sách vắc xin giả lập.");
            renderVaccineSelect([{name: "6 trong 1 Hexaxim"}, {name: "Viêm gan B Engerix"}, {name: "Phế cầu Synflorix"}]);
        }
    }

    function renderVaccineSelect(items) {
        vaccineSelect.innerHTML = `<option value="">-- Chọn Vắc xin thực hiện tiêm --</option>`;
        items.forEach(v => {
            if (!v.name) return;
            const opt = document.createElement("option");
            opt.value = v.name;
            opt.innerText = v.name;
            vaccineSelect.appendChild(opt);
        });
    }

    // ============================
    // START VACCINATION
    // ============================
    async function startVaccination() {
        if (!currentQueueId) return showToast("Vui lòng 'Gọi vào' một bệnh nhân trước khi bắt đầu.", "warning");

        try {
            if (window.QueueAPI) {
                await QueueAPI.updateQueueStatus(currentQueueId, "processing");
            } else {
                const idx = mockWaitingList.findIndex(q => q.id === currentQueueId);
                if(idx > -1) mockWaitingList[idx].status = "processing";
            }
            
            showToast("Bắt đầu quy trình tiêm. Đang cập nhật trạng thái...", "success");
            loadWaitingList(); // Cập nhật lại danh sách bên trái
        } catch (err) {
            showToast("Lỗi bắt đầu tiêm: " + err.message, "danger");
        }
    }

    // ============================
    // COMPLETE VACCINATION
    // ============================
    async function completeVaccination() {
        if (!currentPatient) return showToast("Chưa có hồ sơ bệnh nhân.", "warning");
        
        const vaccine = vaccineSelect?.value;
        if (!vaccine) return showToast("Bắt buộc phải chọn loại vắc xin đã tiêm!", "warning");

        const note = noteInput?.value.trim() || "Tiêm chủng an toàn, hướng dẫn theo dõi 30 phút.";

        // Đổi text nút thành loading
        const btn = document.querySelector("#btn-complete");
        const oldText = btn.innerHTML;
        btn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Đang xử lý...`;
        btn.disabled = true;

        try {
            // 1. Ghi lịch sử tiêm
            if (window.PatientAPI) {
                await PatientAPI.addVaccinationRecord(currentPatient.id, {
                    vaccine_name: vaccine,
                    date: new Date().toISOString(),
                    reaction: note
                });
            }

            // 2. Trừ kho an toàn (Chỉ chạy nếu hàm tồn tại để không gây sập app)
            if (window.InventoryAPI && typeof InventoryAPI.updateBatchStock === 'function') {
                await InventoryAPI.updateBatchStock(vaccine, -1);
            }

            // 3. Cập nhật hàng đợi
            if (currentQueueId) {
                if (window.QueueAPI) {
                    await QueueAPI.updateQueueStatus(currentQueueId, "done");
                } else {
                    mockWaitingList = mockWaitingList.filter(q => q.id !== currentQueueId);
                }
            }

            showToast("Đã hoàn tất tiêm chủng và trừ kho tự động!", "success");

            // Reset UI cho lượt tiếp theo
            currentPatient = null;
            currentQueueId = null;
            if(patientInfoBox) patientInfoBox.innerHTML = `<div class="text-muted text-center py-5">Vui lòng chọn bệnh nhân từ hàng đợi</div>`;
            if(historyList) historyList.innerHTML = "";
            if(vaccineSelect) vaccineSelect.value = "";
            if(noteInput) noteInput.value = "";

            loadWaitingList();

        } catch (err) {
            showToast("Lỗi hệ thống khi hoàn tất: " + err.message, "danger");
        } finally {
            btn.innerHTML = oldText;
            btn.disabled = false;
        }
    }

    // ============================
    // UTILITIES
    // ============================
    function formatDate(str) {
        if (!str) return "-";
        try { return new Date(str).toLocaleDateString("vi-VN"); } catch(e) { return str; }
    }

    function showToast(message, type = "info") {
        const toastContainer = document.getElementById('toast-container') || document.body;
        const toast = document.createElement("div");
        toast.className = `alert alert-${type} shadow-sm position-fixed animate__animated animate__fadeInRight`;
        toast.style.cssText = "top: 20px; right: 20px; z-index: 1050; min-width: 250px;";
        toast.innerHTML = `<strong>SVMS:</strong> ${message}`;
        toastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 3500);
    }

    return { init };

})();

document.addEventListener("DOMContentLoaded", VaccinationRoom.init);