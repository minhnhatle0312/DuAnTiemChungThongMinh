const ChatbotUI = {
    elements: {},

    init() {
        this.elements = {
            chatWindow: document.getElementById('svms-chat-window'),
            messageBox: document.getElementById('svms-chat-messages'),
            inputField: document.getElementById('svms-chat-input'),
            sendBtn: document.getElementById('svms-chat-send-btn'),
            toggleBtn: document.getElementById('svms-chat-toggle-btn')
        };

        if (!this.elements.chatWindow) return;

        this.elements.toggleBtn?.addEventListener('click', () => this.toggleChat());
        this.elements.sendBtn?.addEventListener('click', () => this.handleSend());
        this.elements.inputField?.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.handleSend();
        });

        this.appendMessage('bot', "Xin chào! Tôi là Trợ lý AI của phòng khám. Bạn cần tôi hỗ trợ gì?");
    },

    toggleChat() {
        this.elements.chatWindow.classList.toggle('active');
        if (this.elements.chatWindow.classList.contains('active')) {
            this.elements.inputField.focus();
        }
    },

    async handleSend() {
        const text = this.elements.inputField.value.trim();
        if (!text) return;

        this.appendMessage('user', text);
        this.elements.inputField.value = '';
        const typingId = this.showTypingIndicator();

        try {
            const userInfo = ApiClient.getUserInfo() || { id: 1 };
            
            // Gọi API Chat endpoint của backend
            const aiResponse = await ApiClient.fetchWithAuth('/api/ai/chat', {
                method: 'POST',
                body: JSON.stringify({ 
                    user_id: userInfo.id || 1, 
                    message: text,
                    context: userInfo.role || 'CUSTOMER'
                })
            });

            this.removeTypingIndicator(typingId);
            this.appendMessage('bot', aiResponse.response || aiResponse.message || "Tôi không hiểu câu hỏi");
            this.processSystemAction(aiResponse.action, aiResponse.payload, aiResponse.is_emergency);

        } catch (error) {
            this.removeTypingIndicator(typingId);
            this.appendMessage('bot', "Hệ thống AI đang bảo trì. Vui lòng gọi Hotline 1900 8888 để được hỗ trợ.");
        }
    },

    appendMessage(sender, text) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `chat-message msg-${sender}`; 
        msgDiv.innerHTML = `
            <div class="msg-bubble">${text}</div>
            <div class="msg-time">${new Date().toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</div>
        `;
        this.elements.messageBox.appendChild(msgDiv);
        this.scrollToBottom();
    },

    showTypingIndicator() {
        const id = 'typing-' + Date.now();
        const msgDiv = document.createElement('div');
        msgDiv.id = id;
        msgDiv.className = 'chat-message msg-bot';
        msgDiv.innerHTML = `<div class="msg-bubble typing-dots"><span>.</span><span>.</span><span>.</span></div>`;
        this.elements.messageBox.appendChild(msgDiv);
        this.scrollToBottom();
        return id;
    },

    removeTypingIndicator(id) {
        document.getElementById(id)?.remove();
    },

    scrollToBottom() {
        this.elements.messageBox.scrollTop = this.elements.messageBox.scrollHeight;
    },

    processSystemAction(action, payload, isEmergency) {
        if (isEmergency || action === "TRIGGER_EMERGENCY_ALARM") {
            document.body.classList.add('emergency-flash');
            alert("⚠️ CẢNH BÁO Y TẾ KHẨN CẤP: Hệ thống đã ghi nhận. Đưa bệnh nhân đến cơ sở gần nhất!");
            setTimeout(() => document.body.classList.remove('emergency-flash'), 10000);
            return;
        }

        switch(action) {
            case "SHOW_SCHEDULE_WIDGET":
                const widgetHtml = `
                    <div class="chat-widget schedule-widget">
                        <h4>📅 Lịch tiêm sắp tới</h4>
                        <p><strong>Vắc-xin:</strong> ${payload?.next_vaccine || 'Chưa xác định'}</p>
                        <p><strong>Ngày dự kiến:</strong> <span style="color:var(--danger-color)">${payload?.date || ''}</span></p>
                        <button class="btn btn-primary" onclick="window.location.href='booking.html'">Đặt lịch ngay</button>
                    </div>
                `;
                const widgetDiv = document.createElement('div');
                widgetDiv.innerHTML = widgetHtml;
                this.elements.messageBox.appendChild(widgetDiv);
                this.scrollToBottom();
                break;
            case "OPEN_MAP_DIRECTIONS":
                this.appendMessage('bot', "👉 <a href='map.html' style='color:var(--primary-color); font-weight:bold;'>Mở Bản đồ chỉ đường</a>");
                break;
            case "OPEN_PRICE_LIST_MODAL":
                const modal = document.getElementById('price-list-modal');
                if (modal) modal.style.display = 'block';
                break;
        }
    }
};

document.addEventListener('DOMContentLoaded', () => ChatbotUI.init());