/* =========================================================
   CHART DRAW ENGINE – SVMS PRO (Optimized Version)
   Cải tiến: Tự động hủy biểu đồ cũ & Kiểm tra an toàn Canvas
========================================================= */

/* =========================
   GLOBAL CHART CONFIG
======================== */
if (typeof Chart !== 'undefined') {
    Chart.defaults.font.family = "Segoe UI, Roboto, Helvetica, Arial, sans-serif";
    Chart.defaults.color = "#4b5563"; // Gray-600 cho giao diện hiện đại
    Chart.defaults.plugins.tooltip.backgroundColor = "rgba(17, 24, 39, 0.9)";
}

// Đối tượng lưu trữ các instance biểu đồ để tránh chồng lấp
const chartInstances = {};

/* =========================
   HELPER: SAFE GET CONTEXT
========================= */
function getSafeContext(canvasId) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) {
        console.warn(`ChartDraw: Canvas ID "${canvasId}" không tồn tại trên trang này.`);
        return null;
    }
    // Hủy biểu đồ cũ nếu đã tồn tại trên canvas này
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
    }
    return canvas.getContext("2d");
}

/* =========================
   QUEUE STATUS CHART (Doughnut)
========================= */
function drawQueueChart(canvasId, data = {}) {
    const ctx = getSafeContext(canvasId);
    if (!ctx) return null;

    chartInstances[canvasId] = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels: ["Chờ khám", "Đang tiêm", "Hoàn tất"],
            datasets: [{
                data: [
                    data.waiting || 0,
                    data.processing || 0,
                    data.done || 0
                ],
                backgroundColor: ["#f59e0b", "#3b82f6", "#10b981"],
                hoverOffset: 4,
                borderWidth: 2,
                borderColor: "#ffffff"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: "bottom" }
            },
            cutout: "65%" // Làm vòng tròn thanh mảnh hơn
        }
    });
    return chartInstances[canvasId];
}

/* =========================
   DAILY SCHEDULE CHART (Bar)
========================= */
function drawScheduleChart(canvasId, labels = [], values = []) {
    const ctx = getSafeContext(canvasId);
    if (!ctx) return null;

    chartInstances[canvasId] = new Chart(ctx, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Số lịch hẹn",
                data: values,
                backgroundColor: "rgba(59, 130, 246, 0.8)",
                borderRadius: 6,
                hoverBackgroundColor: "#3b82f6"
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { precision: 0 } // Chỉ hiển thị số nguyên
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
    return chartInstances[canvasId];
}

/* =========================
   INVENTORY STOCK CHART (Horizontal Bar)
========================= */
function drawInventoryChart(canvasId, labels = [], values = []) {
    const ctx = getSafeContext(canvasId);
    if (!ctx) return null;

    chartInstances[canvasId] = new Chart(ctx, {
        type: "bar",
        data: {
            labels: labels,
            datasets: [{
                label: "Tồn kho",
                data: values,
                backgroundColor: values.map(v => 
                    v < 20 ? "#ef4444" : // Nguy cấp (Đỏ)
                    v < 50 ? "#f59e0b" : // Sắp hết (Cam)
                    "#10b981"            // An toàn (Xanh)
                ),
                borderRadius: 4
            }]
        },
        options: {
            indexAxis: 'y', // Chuyển thành biểu đồ ngang cho dễ đọc tên vắc xin
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            }
        }
    });
    return chartInstances[canvasId];
}

/* =========================
   LINE CHART (TREND)
========================= */
function drawLineChart(canvasId, labels = [], values = [], label = "Xu hướng") {
    const ctx = getSafeContext(canvasId);
    if (!ctx) return null;

    chartInstances[canvasId] = new Chart(ctx, {
        type: "line",
        data: {
            labels: labels,
            datasets: [{
                label: label,
                data: values,
                borderColor: "#3b82f6",
                backgroundColor: "rgba(59, 130, 246, 0.1)",
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                intersect: false,
                mode: 'index'
            }
        }
    });
    return chartInstances[canvasId];
}

/* =========================
   DESTROY CHART
========================= */
function destroyChart(canvasId) {
    if (chartInstances[canvasId]) {
        chartInstances[canvasId].destroy();
        delete chartInstances[canvasId];
    }
}

/* =========================
   EXPORT GLOBAL
========================= */
window.Charts = {
    drawQueueChart,
    drawScheduleChart,
    drawInventoryChart,
    drawLineChart,
    destroyChart
};