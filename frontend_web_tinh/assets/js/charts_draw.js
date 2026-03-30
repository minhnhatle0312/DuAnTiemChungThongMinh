/**
 * ==========================================
 * SVMS - SMART DASHBOARD CHARTS
 * Chịu trách nhiệm gọi API và vẽ Biểu đồ bằng Chart.js
 * ==========================================
 */

const DashboardCharts = {
    instances: {
        peakHours: null,
        revenue: null,
        profitPie: null
    },

    colors: {
        primary: '#0070f3',
        primaryLight: 'rgba(0, 112, 243, 0.2)',
        success: '#10b981',
        warning: '#f5a623',
        danger: '#ff4d4f',
        textMain: '#1f2937',
        textMuted: '#6b7280',
        gridLines: 'rgba(255, 255, 255, 0.1)' 
    },

    async init() {
        console.log("Khởi động hệ thống Vẽ biểu đồ AI...");
        if (typeof Chart === 'undefined') {
            console.warn("Thư viện Chart.js chưa được tải!");
            return;
        }

        Chart.defaults.font.family = "'Poppins', sans-serif";
        Chart.defaults.color = this.colors.textMuted;

        await Promise.all([
            this.drawPeakHoursChart(),
            this.drawRevenueChart()
        ]);
    },

    async drawPeakHoursChart() {
        const canvasEl = document.getElementById('peakHoursCanvas');
        if (!canvasEl) return;

        try {
            const apiData = await ApiClient.fetchWithAuth('/api/dashboard/peak-hours');
            
            // KIỂM TRA AN TOÀN (CHỐNG SẬP)
            if (!apiData || !apiData.datasets || apiData.datasets.length === 0) {
                console.warn("Chưa có dữ liệu để vẽ biểu đồ Peak Hours");
                return;
            }

            const ctx = canvasEl.getContext('2d');
            let gradient = ctx.createLinearGradient(0, 0, 0, 400);
            gradient.addColorStop(0, this.colors.primaryLight); 
            gradient.addColorStop(1, 'rgba(255, 255, 255, 0)'); 

            if (this.instances.peakHours) this.instances.peakHours.destroy();

            this.instances.peakHours = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: apiData.labels,
                    datasets: [{
                        label: 'Số ca khám trung bình',
                        data: apiData.datasets[0].data,
                        borderColor: this.colors.primary,
                        backgroundColor: gradient,
                        borderWidth: 3,
                        pointBackgroundColor: '#ffffff',
                        pointBorderColor: this.colors.primary,
                        pointBorderWidth: 2,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        fill: true,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            backgroundColor: 'rgba(0, 0, 0, 0.8)',
                            padding: 12,
                            titleFont: { size: 14 },
                            bodyFont: { size: 14 }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            grid: { color: this.colors.gridLines, borderDash: [5, 5] }
                        },
                        x: {
                            grid: { display: false }
                        }
                    }
                }
            });

            const insightBox = document.getElementById('ai-insight-peak-hours');
            if (insightBox) {
                insightBox.innerHTML = `<strong>💡 AI Phân Tích:</strong> ${apiData.ai_insight || 'Hoạt động ổn định'}`;
            }

        } catch (error) {
            console.error("Lỗi vẽ biểu đồ Giờ cao điểm:", error);
            if (canvasEl.parentElement) {
                canvasEl.parentElement.innerHTML = `<p style="color:red; text-align:center; padding:50px;">Lỗi tải dữ liệu biểu đồ.</p>`;
            }
        }
    },

    async drawRevenueChart() {
        const canvasEl = document.getElementById('revenueCanvas');
        if (!canvasEl) return;

        try {
            const summary = await ApiClient.fetchWithAuth('/api/admin/revenue/summary');
            const monthly = summary.monthly_data || [];
            if (!monthly.length) {
                console.warn("Chưa có dữ liệu doanh thu để vẽ biểu đồ");
                return;
            }

            const labels = monthly.map(m => `${m.month}/${String(m.year).slice(-2)}`);
            const dataValues = monthly.map(m => Number(m.total_revenue) || 0);
            const maxVal = Math.max(...dataValues, 1);
            const predicted = summary.percentile_growth ? Number(monthly[monthly.length-1].total_revenue) * (1 + summary.percentile_growth/100) : null;

            const ctx = canvasEl.getContext('2d');
            if (this.instances.revenue) this.instances.revenue.destroy();

            this.instances.revenue = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Doanh thu (VNĐ)',
                        data: dataValues,
                        backgroundColor: dataValues.map((v, i) => i === dataValues.length - 1 ? this.colors.warning : this.colors.primary),
                        borderRadius: 6,
                        barThickness: 40
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    return ' ' + Number(context.raw).toLocaleString('vi-VN') + ' VNĐ';
                                }
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            suggestedMax: maxVal * 1.2,
                            grid: { color: this.colors.gridLines },
                            ticks: {
                                callback: function(value) {
                                    if (value >= 1000000000) return (value / 1000000000).toFixed(1) + 'T';
                                    if (value >= 1000000) return (value / 1000000).toFixed(1) + 'Tr';
                                    return value.toLocaleString('vi-VN');
                                }
                            }
                        },
                        x: { grid: { display: false } }
                    }
                }
            });

            const insightBox = document.getElementById('ai-insight-revenue');
            if (insightBox) {
                let insightText = 'Dữ liệu doanh thu thực tế. '; 
                if (predicted) {
                    insightText += `Dự báo tháng tới: ${Number(predicted).toLocaleString('vi-VN')} đ (${summary.percentile_growth}%).`;
                } else {
                    insightText += 'Thiếu dữ liệu dự báo.';
                }
                insightBox.innerHTML = `<strong>📈 Tầm nhìn Kinh doanh:</strong> ${insightText}`;
            }

        } catch (error) {
            console.error("Lỗi vẽ biểu đồ Doanh thu:", error);
        }
    }
};