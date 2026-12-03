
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
                menuToggle.innerHTML = '<i class="fa-solid fa-bars"></i>';
            });

        });

    }


    // =====================================
    // CAR CATEGORY FILTERS
    // =====================================

    const filterButtons = document.querySelectorAll(".filter-chip");
    const carCards = document.querySelectorAll("[data-car-card]");
    const noCarsMessage = document.getElementById("noCarsMessage");

    filterButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            // Remove active state from all buttons
            filterButtons.forEach(function (filter) {
                filter.classList.remove("active");
            });

            // Activate clicked button
            button.classList.add("active");

            const selectedCategory = button.dataset.filter;

            let visibleCars = 0;

            carCards.forEach(function (card) {

                const carCategory = card.dataset.category;

                const matchesCategory =
                    selectedCategory === "all" ||
                    selectedCategory === carCategory;

                card.hidden = !matchesCategory;

                if (matchesCategory) {
                    visibleCars++;
                }

            });

            if (noCarsMessage) {
                noCarsMessage.hidden = visibleCars !== 0;
            }

        });

    });


    // =====================================
    // BOOKING DATE VALIDATION
    // =====================================

    const pickupDate = document.getElementById("pickupDate");
    const returnDate = document.getElementById("returnDate");
    const bookingSearch = document.getElementById("bookingSearch");

    function formatLocalDate(date) {

        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, "0");
        const day = String(date.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;

    }

    function addDays(dateString, days) {

        const date = new Date(dateString + "T12:00:00");
        date.setDate(date.getDate() + days);

        return formatLocalDate(date);

    }

    const today = formatLocalDate(new Date());

    if (pickupDate && returnDate) {

        pickupDate.min = today;
        returnDate.min = today;

        pickupDate.addEventListener("change", function () {

            if (!pickupDate.value) {
                return;
            }

            const earliestReturn = addDays(pickupDate.value, 1);

            returnDate.min = earliestReturn;

            if (
                returnDate.value &&
                returnDate.value <= pickupDate.value
            ) {
                returnDate.value = earliestReturn;
            }

        });

    }

    if (bookingSearch) {

        bookingSearch.addEventListener("submit", function (event) {

            if (
                pickupDate.value &&
                returnDate.value &&
                returnDate.value <= pickupDate.value
            ) {

                event.preventDefault();

                alert("Your return date must be after your pickup date.");

                returnDate.focus();

            }

        });

    }


    // =====================================
    // NEWSLETTER FORM
    // =====================================

    const newsletterForm = document.getElementById("newsletterForm");

    const newsletterEmail = document.getElementById("newsletterEmail");

    const newsletterMessage = document.getElementById("newsletterMessage");

    if (newsletterForm) {

        newsletterForm.addEventListener("submit", function (event) {

            event.preventDefault();

            const email = newsletterEmail.value.trim();

            if (!email) {
                return;
            }

            newsletterMessage.textContent =
                "The sign-up interface is ready. Email delivery will be connected during EmailJS integration.";

            newsletterForm.reset();

        });

    }

});
