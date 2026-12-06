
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

                menuToggle.innerHTML =
                    '<i class="fa-solid fa-bars"></i>';

            });

        });

    }

    const mainImage = document.getElementById("mainCarImage");

    const thumbnails = document.querySelectorAll(".thumbnail");

    const imageCounter = document.getElementById("imageCounter");

    thumbnails.forEach(function (thumbnail, index) {

        thumbnail.addEventListener("click", function () {

            const imageUrl = thumbnail.dataset.image;

            if (!imageUrl || !mainImage) {
                return;
            }

            mainImage.src = imageUrl;

            thumbnails.forEach(function (item) {
                item.classList.remove("active");
            });

            thumbnail.classList.add("active");

            if (imageCounter) {
                imageCounter.textContent =
                    `${index + 1} / ${thumbnails.length}`;
            }

        });

    });


    const bookingPanel = document.querySelector(".booking-panel");

    if (!bookingPanel) {
        return;
    }

    const dailyRate = Number(
        bookingPanel.dataset.dailyRate || 0
    );

    const chauffeurRate = Number(
        bookingPanel.dataset.chauffeurRate || 0
    );


    const pickupDate = document.getElementById("pickupDate");

    const returnDate = document.getElementById("returnDate");

    const includeChauffeur = document.getElementById("includeChauffeur");


    const rentalCalculation =
        document.getElementById("rentalCalculation");

    const rentalSubtotal =
        document.getElementById("rentalSubtotal");

    const chauffeurSubtotal =
        document.getElementById("chauffeurSubtotal");

    const chauffeurSummary =
        document.getElementById("chauffeurSummary");

    const rentalTotal =
        document.getElementById("rentalTotal");


    const availabilityMessage =
        document.getElementById("availabilityMessage");


    function formatNaira(amount) {

        return new Intl.NumberFormat("en-NG", {
            style: "currency",
            currency: "NGN",
            maximumFractionDigits: 0
        }).format(amount);

    }


    function localDate(date) {

        const year = date.getFullYear();

        const month = String(date.getMonth() + 1).padStart(2, "0");

        const day = String(date.getDate()).padStart(2, "0");

        return `${year}-${month}-${day}`;

    }


    const today = localDate(new Date());

    if (pickupDate && returnDate) {

        pickupDate.min = today;
        returnDate.min = today;

    }


    function getRentalDays() {

        if (!pickupDate?.value || !returnDate?.value) {
            return 0;
        }

        const start = Date.parse(
            pickupDate.value + "T00:00:00"
        );

        const end = Date.parse(
            returnDate.value + "T00:00:00"
        );

        return Math.round(
            (end - start) / (1000 * 60 * 60 * 24)
        );

    }


    function updateSummary() {

        const days = getRentalDays();

        const validDates = days > 0;

        const rentalCost = dailyRate * days;

        const chauffeurSelected =
            Boolean(includeChauffeur?.checked);

        const chauffeurCost = (
            validDates && chauffeurSelected
                ? chauffeurRate * days
                : 0
        );

        const total = rentalCost + chauffeurCost;


        if (rentalCalculation) {

            rentalCalculation.textContent =
                `${formatNaira(dailyRate)} × ${days} days`;

        }


        if (rentalSubtotal) {

            rentalSubtotal.textContent =
                formatNaira(rentalCost);

        }


        if (chauffeurSubtotal) {

            chauffeurSubtotal.textContent =
                formatNaira(chauffeurCost);

        }


        if (chauffeurSummary) {

            chauffeurSummary.hidden =
                !chauffeurSelected;

        }


        if (rentalTotal) {

            rentalTotal.textContent =
                formatNaira(total);

        }


        if (!availabilityMessage) {
            return;
        }


        if (validDates) {

            availabilityMessage.classList.add("has-dates");

            availabilityMessage.classList.remove("invalid");

            availabilityMessage.innerHTML = `
                <i class="fa-solid fa-calendar-check"></i>
                <span>${days} rental days selected. This is an estimate, not an availability confirmation.</span>
            `;

        } else if (pickupDate?.value && returnDate?.value) {

            availabilityMessage.classList.add("invalid");

            availabilityMessage.classList.remove("has-dates");

            availabilityMessage.innerHTML = `
                <i class="fa-solid fa-circle-exclamation"></i>
                <span>Return date must be after pickup date.</span>
            `;

        } else {

            availabilityMessage.classList.remove(
                "has-dates",
                "invalid"
            );

            availabilityMessage.innerHTML = `
                <i class="fa-solid fa-circle-info"></i>
                <span>Select your dates to calculate your rental estimate.</span>
            `;

        }

    }


    if (pickupDate && returnDate) {

        pickupDate.addEventListener("change", function () {

            if (pickupDate.value) {

                const nextDay = new Date(
                    pickupDate.value + "T00:00:00"
                );

                nextDay.setDate(nextDay.getDate() + 1);

                const minimumReturn = localDate(nextDay);

                returnDate.min = minimumReturn;

                if (
                    returnDate.value &&
                    returnDate.value < minimumReturn
                ) {

                    returnDate.value = minimumReturn;

                }

            }

            updateSummary();

        });


        returnDate.addEventListener("change", updateSummary);

    }


    if (includeChauffeur) {

        includeChauffeur.addEventListener(
            "change",
            updateSummary
        );

    }


    const bookingForm =
        document.getElementById("detailBookingForm");


    if (bookingForm) {

        bookingForm.addEventListener("submit", function (event) {

            event.preventDefault();

            if (!bookingForm.reportValidity()) {
                return;
            }

            if (getRentalDays() <= 0) {

                alert(
                    "Please select a valid pickup and return date."
                );

                return;

            }

            alert(
                "Your estimated rental cost is " +
                rentalTotal.textContent +
                ". Your booking has not yet been submitted."
            );

        });

    }


    updateSummary();

});