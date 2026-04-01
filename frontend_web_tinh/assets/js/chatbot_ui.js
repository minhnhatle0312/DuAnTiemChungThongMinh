/* =========================================================
   CHATBOT UI CONTROLLER – SVMS PRO (Fixed & Enhanced)
========================================================= */

const ChatbotUI = (() => {
    let chatbotContainer;
    let chatbotBody;
    let chatbotInput;
    let chatbotToggle;

    /* =========================
       INIT
    ========================= */
    function init() {
        chatbotContainer = document.querySelector(".chatbot-container");
        chatbotBody = document.querySelector(".chatbot-body");
        chatbotInput = document.querySelector("#chatbot-input");
        chatbotToggle = document.querySelector(".chatbot-toggle");

        if (!chatbotContainer || !chatbotBody) return;

        bindEvents();
        // Chỉ hiện tin nhắn chào mừng nếu chưa có tin nhắn nào (tránh lặp khi init lại)
        if (chatbotBody.children.length === 0) {
            showWelcomeMessage();
        }
    }

    /* =========================
       EVENTS
    ========================= */
    function bindEvents() {
        chatbotToggle?.addEventListener("click", toggleChatbot);

        document
            .querySelector(".chatbot-close")
            ?.addEventListener("click", toggleChatbot);

        chatbotInput?.addEventListener("keypress", (e) => {
            if (e.key === "Enter" && chatbotInput.value.trim()) {
                const text = chatbotInput.value.trim();
                chatbotInput.value = ""; // Xóa input ngay để trải nghiệm mượt hơn
                sendMessage(text);
            }
        });
    }

    function toggleChatbot() {
        chatbotContainer.classList.toggle("hidden");
        // Nếu trang web có nút toggle riêng
        if (chatbotToggle) {
            chatbotToggle.style.display = chatbotContainer.classList.contains("hidden") ? "flex" : "none";
        }
    }

    /* =========================
       MESSAGE RENDER
    ========================= */
    function addMessage(text, sender = "bot", actions = []) {
        const messageEl = document.createElement("div");
        messageEl.className = `chat-message ${sender} animate__animated animate__fadeInUp`;

        const bubble = document.createElement("div");
        bubble.className = "chat-bubble";
        // FIX: Sử dụng innerText và CSS white-space để hiển thị dấu xuống dòng \n
        bubble.style.whiteSpace = "pre-wrap";
        bubble.innerText = text;

        messageEl.appendChild(bubble);

        // Hiển thị các nút gợi ý (Quick Replies)
        if (actions && actions.length > 0) {
            const actionsEl = document.createElement("div");
            actionsEl.className = "chat-actions";

            actions.forEach(action => {
                const btn = document.createElement("button"); // Dùng button thay vì div để tốt cho SEO/Accessibility
                btn.className = "chat-action-btn";
                btn.innerText = action.label;
                btn.onclick = () => {
                    // Xóa các nút sau khi nhấn để tránh nhấn lại tin nhắn cũ
                    actionsEl.remove();
                    sendMessage(action.value);
                };
                actionsEl.appendChild(btn);
            });

            messageEl.appendChild(actionsEl);
        }

        chatbotBody.appendChild(messageEl);
        scrollToBottom();
    }

    /* =========================
       TYPING INDICATOR
    ========================= */
    function showTyping() {
        // Xóa typing cũ nếu còn tồn tại
        hideTyping();
        const typing = document.createElement("div");
        typing.className = "chat-typing";
        typing.id = "chat-typing";
        typing.innerHTML = "<span></span><span></span><span></span>";
        chatbotBody.appendChild(typing);
        scrollToBottom();
    }

    function hideTyping() {
        document.getElementById("chat-typing")?.remove();
    }

    /* =========================
       SEND MESSAGE
    ========================= */
    async function sendMessage(text) {
        if (!text) return;
        
        addMessage(text, "user");
        showTyping();

        try {
            // FIX: Truyền object { message: text } và sử dụng ChatbotAPI từ api_client.js
            const response = await ChatbotAPI.sendMessage({ message: text });
            hideTyping();

            if (response && response.text) {
                addMessage(response.text, "bot", response.actions || []);
            } else {
                throw new Error("Mất kết nối với AI");
            }
        } catch (error) {
            console.error("Chatbot Error:", error);
            hideTyping();
            addMessage(
                "Xin lỗi Nguyễn Ngọc Sương, hệ thống trợ lý đang bận xử lý dữ liệu. Bạn vui lòng thử lại sau nhé! 🤖",
                "bot"
            );
        }
    }

    /* =========================
       WELCOME MESSAGE
    ========================= */
    function showWelcomeMessage() {
        addMessage(
            "Xin chào! Tôi là trợ lý SVMS Pro 🤖\nTôi có thể hỗ trợ bạn đặt lịch tiêm, kiểm tra số thứ tự và tư vấn vắc xin.",
            "bot",
            [
                { label: "📅 Đặt lịch tiêm", value: "Tôi muốn đặt lịch tiêm" },
                { label: "🔢 Xem hàng đợi", value: "Hàng đợi hiện tại thế nào?" },
                { label: "❓ Hướng dẫn", value: "Giúp tôi" }
            ]
        );
    }

    function scrollToBottom() {
        chatbotBody.scrollTop = chatbotBody.scrollHeight;
    }

    return { init, sendMessage };
})();

document.addEventListener("DOMContentLoaded", ChatbotUI.init);