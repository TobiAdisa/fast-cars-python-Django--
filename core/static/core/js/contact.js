document.addEventListener("DOMContentLoaded", function () {


    const menuToggle = document.getElementById("menuToggle");
    const mainNav = document.getElementById("mainNav");

    if (menuToggle && mainNav) {

        menuToggle.addEventListener("click", function () {
            const isOpen = mainNav.classList.toggle("open");
            menuToggle.setAttribute("aria-expanded", isOpen);
            menuToggle.innerHTML = isOpen
                ? '<i class="fa-solid fa-xmark"></i>'
                : '<i class="fa-solid fa-bars"></i>';
        });

        mainNav.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                mainNav.classList.remove("open");
                menuToggle.setAttribute("aria-expanded", "false");
                menuToggle.innerHTML = '<i class="fa-solid fa-bars"></i>';
            });
        });
    }


    const contactForm = document.getElementById("contactForm");
    const formMessage = document.getElementById("contactFormMessage");

    const formView = document.getElementById("enquiryFormView");
    const chatView = document.getElementById("chatView");
    const chatMessages = document.getElementById("chatMessages");
    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const chatSend = document.getElementById("chatSend");
    const chatSubject = document.getElementById("chatSubject");
    const chatStatus = document.getElementById("chatStatus");
    const chatSelect = document.getElementById("chatSelect");
    const chatNote = document.getElementById("chatNote");
    const newEnquiryBtn = document.getElementById("newEnquiryBtn");

    const POLL_MS = 5000;

    let conversations = [];
    let activeId = null;
    let lastId = 0;
    let renderedKeys = new Set();
    let pollTimer = null;
    let backBtn = null;

    function csrfToken() {
        const field = document.querySelector("[name=csrfmiddlewaretoken]");
        if (field) return field.value;
        const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : "";
    }

    function showChat() {
        if (!chatView || !formView) return;
        formView.hidden = true;
        chatView.hidden = false;
        startPolling();
    }

    function showForm() {
        if (!chatView || !formView) return;
        chatView.hidden = true;
        formView.hidden = false;
        stopPolling();
        updateBackButton();
    }

    function updateBackButton() {
        if (!contactForm) return;

        if (!conversations.length) {
            if (backBtn) backBtn.hidden = true;
            return;
        }

        if (!backBtn) {
            backBtn = document.createElement("button");
            backBtn.type = "button";
            backBtn.className = "chat-new-btn";
            backBtn.style.marginBottom = "14px";
            backBtn.innerHTML =
                '<i class="fa-solid fa-comments"></i> Back to my conversation';
            backBtn.addEventListener("click", function () {
                openConversation(activeId || conversations[0].id);
            });
            formView.insertBefore(backBtn, formView.firstChild);
        }

        backBtn.hidden = false;
    }

    function setStatus(thread) {
        chatSubject.textContent = thread.subject || "";
        chatStatus.textContent = thread.status_label || "";
        chatStatus.className = "chat-status " + (thread.status || "");

        const closed = thread.status === "closed";
        chatInput.disabled = closed;
        chatSend.disabled = closed;
        chatNote.textContent = closed
            ? "This enquiry is closed. Please start a new enquiry."
            : "";
    }

    function renderMessage(msg) {
        const key = String(msg.id);
        if (renderedKeys.has(key)) return;
        renderedKeys.add(key);

        const empty = chatMessages.querySelector(".chat-empty");
        if (empty) empty.remove();

        const row = document.createElement("div");
        row.className = "chat-bubble-row " + msg.sender_type;

        const sender = document.createElement("span");
        sender.className = "chat-sender";
        sender.textContent = msg.sender_name;

        const bubble = document.createElement("div");
        bubble.className = "chat-bubble";
        bubble.textContent = msg.message;   // textContent: never HTML

        const time = document.createElement("small");
        time.className = "chat-time";
        time.textContent = msg.created_at;

        row.append(sender, bubble, time);
        chatMessages.appendChild(row);

        if (msg.id > lastId) lastId = msg.id;
    }

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function appendMessages(list) {
        const nearBottom =
            chatMessages.scrollHeight - chatMessages.scrollTop
            - chatMessages.clientHeight < 80;

        list.forEach(renderMessage);

        if (list.length && nearBottom) scrollToBottom();
    }

    function loadThread(thread) {
        activeId = thread.id;
        lastId = 0;
        renderedKeys = new Set();
        chatMessages.innerHTML = "";

        setStatus(thread);
        thread.messages.forEach(renderMessage);

        if (!thread.messages.some(function (m) { return m.sender_type === "admin"; })) {
            const note = document.createElement("p");
            note.className = "chat-empty";
            note.textContent =
                "Thanks for reaching out. Our team will reply here - " +
                "keep this page open or come back later.";
            chatMessages.appendChild(note);
        }

        scrollToBottom();

        if (chatSelect) chatSelect.value = String(thread.id);
    }

    async function fetchJson(url, options) {
        const response = await fetch(url, options);
        let data = {};
        try { data = await response.json(); } catch (e) {}
        return { response: response, data: data };
    }

    async function openConversation(id) {
        try {
            const result = await fetchJson("/contact/chat/" + id + "/");
            if (result.data.ok) {
                loadThread(result.data.thread);
                showChat();
            }
        } catch (error) { /* visitor can retry */ }
    }

    function fillSelect() {
        if (!chatSelect) return;

        chatSelect.innerHTML = "";

        conversations.forEach(function (c) {
            const option = document.createElement("option");
            option.value = String(c.id);
            option.textContent =
                c.subject + " (" + c.status_label + ", " + c.created_at + ")";
            chatSelect.appendChild(option);
        });

        chatSelect.hidden = conversations.length < 2;

        if (activeId) chatSelect.value = String(activeId);
    }

    async function refreshConversations() {
        try {
            const result = await fetchJson("/contact/chat/");
            if (result.data.ok) {
                conversations = result.data.conversations;
                fillSelect();
            }
        } catch (error) { /* ignore */ }
    }

    async function poll() {
        if (!activeId || chatView.hidden || document.hidden) return;

        try {
            const result = await fetchJson(
                "/contact/chat/" + activeId + "/?after=" + lastId
            );

            if (result.data.ok) {
                setStatus(result.data.thread);
                appendMessages(result.data.thread.messages);
            }
        } catch (error) { /* try again next tick */ }
    }

    function startPolling() {
        stopPolling();
        pollTimer = setInterval(poll, POLL_MS);
    }

    function stopPolling() {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
    }

    document.addEventListener("visibilitychange", function () {
        if (!document.hidden) poll();
    });

    if (chatSelect) {
        chatSelect.addEventListener("change", function () {
            openConversation(chatSelect.value);
        });
    }

    if (newEnquiryBtn) {
        newEnquiryBtn.addEventListener("click", function () {
            if (formMessage) formMessage.hidden = true;
            showForm();
        });
    }

    if (chatForm) {
        chatForm.addEventListener("submit", async function (event) {
            event.preventDefault();

            const text = chatInput.value.trim();
            if (!text || !activeId) return;

            chatSend.disabled = true;
            chatNote.textContent = "";

            const body = new FormData();
            body.append("message", text);

            try {
                const result = await fetchJson(
                    "/contact/chat/" + activeId + "/send/",
                    {
                        method: "POST",
                        body: body,
                        headers: { "X-CSRFToken": csrfToken() }
                    }
                );

                if (result.data.ok) {
                    chatInput.value = "";
                    appendMessages([result.data.message]);
                    scrollToBottom();
                } else {
                    chatNote.textContent =
                        result.data.error || "Could not send your message.";
                }
            } catch (error) {
                chatNote.textContent = "Network error. Please try again.";
            } finally {
                if (!chatInput.disabled) chatSend.disabled = false;
                chatInput.focus();
            }
        });

        chatInput.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                chatForm.requestSubmit();
            }
        });
    }

    if (contactForm && formMessage) {

        contactForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (!contactForm.reportValidity()) {
                return;
            }

            const button = contactForm.querySelector('[type="submit"]');
            if (button) button.disabled = true;

            try {
                const result = await fetchJson("/contact/submit/", {
                    method: "POST",
                    body: new FormData(contactForm),
                    headers: { "X-Requested-With": "XMLHttpRequest" }
                });
                const data = result.data;

                if (data.ok) {
                    formMessage.hidden = true;
                    contactForm.reset();

                    await refreshConversations();
                    loadThread(data.thread);
                    fillSelect();
                    showChat();
                } else {
                    formMessage.hidden = false;
                    formMessage.className = "contact-form-message error";
                    formMessage.textContent =
                        data.error || "Something went wrong. Please try again.";
                }
            } catch (error) {
                formMessage.hidden = false;
                formMessage.className = "contact-form-message error";
                formMessage.textContent = "Network error. Please try again.";
            } finally {
                if (button) button.disabled = false;
            }

        });

    }

    (async function init() {
        if (!chatView) return;

        await refreshConversations();

        if (conversations.length) {
            await openConversation(conversations[0].id);
        }
    })();

});