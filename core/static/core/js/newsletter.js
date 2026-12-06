
document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("newsletterForm");
    const input = document.getElementById("newsletterEmail");
    const message = document.getElementById("newsletterMessage");

    if (!form || !input || !message) {
        return;
    }

    function getCsrfToken() {
        const field = form.querySelector("[name=csrfmiddlewaretoken]");
        if (field) return field.value;

        const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
        return match ? decodeURIComponent(match[1]) : "";
    }

    form.addEventListener("submit", async function (event) {

        event.preventDefault();

        if (!form.reportValidity()) {
            return;
        }

        const button = form.querySelector('[type="submit"]');
        if (button) button.disabled = true;

        const body = new FormData();
        body.append("email", input.value.trim());

        try {
            const response = await fetch("/subscribe/", {
                method: "POST",
                body: body,
                headers: {
                    "X-CSRFToken": getCsrfToken(),
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            let data = {};
            try { data = await response.json(); } catch (e) {}

            if (data.ok) {
                message.textContent = data.already_subscribed
                    ? "You're already subscribed. Thank you!"
                    : "You're subscribed. Thank you!";
                form.reset();
            } else {
                message.textContent =
                    data.error || "Could not subscribe. Please try again.";
            }
        } catch (error) {
            message.textContent = "Network error. Please try again.";
        } finally {
            if (button) button.disabled = false;
        }

    });

});