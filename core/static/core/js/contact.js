document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // MOBILE NAVIGATION
    // =====================================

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

                menuToggle.innerHTML =
                    '<i class="fa-solid fa-bars"></i>';

            });

        });

    }


    // =====================================
    // CONTACT FORM
    // =====================================

    const contactForm = document.getElementById("contactForm");

    const formMessage = document.getElementById("contactFormMessage");

    if (contactForm && formMessage) {

        contactForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (!contactForm.reportValidity()) {
                return;
            }

            const button = contactForm.querySelector('[type="submit"]');
            if (button) button.disabled = true;

            try {
                const response = await fetch("/contact/submit/", {
                    method: "POST",
                    body: new FormData(contactForm),
                    headers: { "X-Requested-With": "XMLHttpRequest" }
                });
                const data = await response.json();

                formMessage.hidden = false;
                formMessage.className = data.ok
                    ? "contact-form-message success"
                    : "contact-form-message error";
                formMessage.textContent = data.ok
                    ? "Thanks - we received your message and will reply within one working day."
                    : (data.error || "Something went wrong. Please try again.");

                if (data.ok) contactForm.reset();
            } catch (error) {
                formMessage.hidden = false;
                formMessage.className = "contact-form-message error";
                formMessage.textContent = "Network error. Please try again.";
            } finally {
                if (button) button.disabled = false;
            }

        });

    }


    // =====================================
    // NEWSLETTER FORM
    // =====================================

    const newsletterForm = document.getElementById("newsletterForm");

    const newsletterMessage =
        document.getElementById("newsletterMessage");

    if (newsletterForm && newsletterMessage) {

        newsletterForm.addEventListener("submit", async function (event) {

            event.preventDefault();

            if (!newsletterForm.reportValidity()) {
                return;
            }

            const csrf = document.querySelector("[name=csrfmiddlewaretoken]");
            const body = new FormData();
            body.append("email", document.getElementById("newsletterEmail").value);

            try {
                const response = await fetch("/subscribe/", {
                    method: "POST",
                    body: body,
                    headers: csrf ? { "X-CSRFToken": csrf.value } : {}
                });
                const data = await response.json();
                newsletterMessage.textContent = data.ok
                    ? "You're subscribed. See you on Friday."
                    : (data.error || "Could not subscribe. Try again.");
                if (data.ok) newsletterForm.reset();
            } catch (error) {
                newsletterMessage.textContent = "Network error. Please try again.";
            }

        });

    }

});