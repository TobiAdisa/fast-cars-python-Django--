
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
    // FAQ ACCORDIONS
    // =====================================

    const faqItems = document.querySelectorAll(".faq-item");

    faqItems.forEach(function (item) {

        item.addEventListener("toggle", function () {

            if (!item.open) {
                return;
            }

            // Only one FAQ stays open at a time.

            faqItems.forEach(function (otherItem) {

                if (otherItem !== item) {
                    otherItem.open = false;
                }

            });

        });

    });


    // =====================================
    // TERMS SIDEBAR NAVIGATION
    // =====================================

    const navigationLinks =
        document.querySelectorAll(".terms-nav-link");

    const termsSections =
        document.querySelectorAll(".terms-section");


    navigationLinks.forEach(function (link) {

        link.addEventListener("click", function () {

            navigationLinks.forEach(function (item) {
                item.classList.remove("active");
            });

            link.classList.add("active");

        });

    });


    // Highlight the current section while scrolling.

    if ("IntersectionObserver" in window) {

        const observer = new IntersectionObserver(

            function (entries) {

                entries.forEach(function (entry) {

                    if (!entry.isIntersecting) {
                        return;
                    }

                    const activeId = entry.target.id;

                    navigationLinks.forEach(function (link) {

                        const matches =
                            link.getAttribute("href") === "#" + activeId;

                        link.classList.toggle("active", matches);

                    });

                });

            },

            {
                root: null,
                rootMargin: "-15% 0px -70% 0px",
                threshold: 0
            }

        );


        termsSections.forEach(function (section) {
            observer.observe(section);
        });

    }


    // =====================================
    // NEWSLETTER FORM
    // =====================================

    const newsletterForm =
        document.getElementById("newsletterForm");

    const newsletterMessage =
        document.getElementById("newsletterMessage");


    if (newsletterForm && newsletterMessage) {

        newsletterForm.addEventListener("submit", function (event) {

            event.preventDefault();

            if (!newsletterForm.reportValidity()) {
                return;
            }

            newsletterMessage.textContent =
                "Newsletter delivery will be connected during email integration.";

        });

    }

});