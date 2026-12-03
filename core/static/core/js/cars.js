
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
    // PRICE RANGE SLIDERS
    // =====================================

    const minPrice = document.getElementById("minPrice");
    const maxPrice = document.getElementById("maxPrice");

    const minPriceLabel = document.getElementById("minPriceLabel");
    const maxPriceLabel = document.getElementById("maxPriceLabel");

    const priceRange = document.getElementById("priceRange");


    function formatPrice(value) {

        return "₦" + Number(value).toLocaleString("en-NG");

    }


    function updatePriceSlider(changedInput) {

        if (!minPrice || !maxPrice || !priceRange) {
            return;
        }

        let minimum = Number(minPrice.value);
        let maximum = Number(maxPrice.value);

        const lowerLimit = Number(minPrice.min);
        const upperLimit = Number(maxPrice.max);

        const step = Number(minPrice.step) || 1000;

        if (minimum > maximum - step) {

            if (changedInput === minPrice) {
                minimum = maximum - step;
                minPrice.value = minimum;
            } else {
                maximum = minimum + step;
                maxPrice.value = maximum;
            }

        }

        if (minimum < lowerLimit) {
            minimum = lowerLimit;
            minPrice.value = minimum;
        }

        if (maximum > upperLimit) {
            maximum = upperLimit;
            maxPrice.value = maximum;
        }

        minPriceLabel.textContent = formatPrice(minimum);
        maxPriceLabel.textContent = formatPrice(maximum);

        const totalRange = upperLimit - lowerLimit;

        const start = totalRange > 0
            ? ((minimum - lowerLimit) / totalRange) * 100
            : 0;

        const end = totalRange > 0
            ? ((maximum - lowerLimit) / totalRange) * 100
            : 100;

        priceRange.style.setProperty("--range-start", start + "%");
        priceRange.style.setProperty("--range-end", end + "%");

    }


    if (minPrice && maxPrice) {

        minPrice.addEventListener("input", function () {
            updatePriceSlider(minPrice);
        });

        maxPrice.addEventListener("input", function () {
            updatePriceSlider(maxPrice);
        });

        updatePriceSlider();

    }


    // =====================================
    // SORTING
    // =====================================

    const sortCars = document.getElementById("sortCars");

    if (sortCars) {

        sortCars.addEventListener("change", function () {

            const params = new URLSearchParams(window.location.search);

            params.set("sort", sortCars.value);

            window.location.href =
                window.location.pathname + "?" + params.toString();

        });

    }


    // =====================================
    // NEWSLETTER INTERFACE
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
