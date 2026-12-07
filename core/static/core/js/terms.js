
document.addEventListener("DOMContentLoaded", function () {

        // Style the introductory heading in admin-managed Terms content
        const termsCard = document.querySelector(".terms-card");

        if (termsCard) {
            const introHeading = termsCard.querySelector("strong, b");

            if (introHeading) {
                introHeading.classList.add("terms-intro-heading");
            }
        }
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




const navigationLinks = document.querySelectorAll(".terms-nav-link");
const termsCard = document.querySelector(".terms-card");

if (termsCard && navigationLinks.length) {

    const headings = Array.from(
        termsCard.querySelectorAll("h2, h3")
    );

    const keywordGroups = {
        "who can rent": [
            "eligibility",
            "eligible",
            "who can rent",
            "minimum age",
            "age requirements",
            "requirements to rent"
        ],

        "documents": [
            "documents",
            "identification",
            "identity",
            "driver licence",
            "driving licence",
            "driver's licence",
            "licence requirements"
        ],

        "payment": [
            "payment",
            "deposit",
            "fees",
            "charges",
            "rental cost",
            "pricing"
        ],

        "cancellations": [
            "cancellation",
            "cancel",
            "refund",
            "rescheduling",
            "reschedule"
        ],

        "fuel": [
            "fuel",
            "mileage",
            "distance",
            "refuelling",
            "refueling"
        ],

        "damage": [
            "damage",
            "insurance",
            "accident",
            "liability",
            "vehicle damage"
        ]
    };

    const normalize = text =>
        text.toLowerCase().replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();

    const usedHeadings = new Set();
    const matchedSections = [];

    navigationLinks.forEach(link => {

        const label = normalize(link.textContent);

        const groupKey = Object.keys(keywordGroups).find(key =>
            label.includes(key) || key.includes(label)
        );

        if (!groupKey) return;

        const keywords = keywordGroups[groupKey];

        let bestHeading = null;
        let bestScore = 0;

        headings.forEach(heading => {

            if (usedHeadings.has(heading)) return;

            const headingText = normalize(heading.textContent);

            let score = 0;

            keywords.forEach(keyword => {

                if (headingText.includes(normalize(keyword))) {
                    score += normalize(keyword).length;
                }

            });

            if (score > bestScore) {
                bestScore = score;
                bestHeading = heading;
            }

        });

        if (bestHeading && bestScore > 0) {

            const sectionId = "terms-section-" + groupKey.replace(/\s+/g, "-");

            bestHeading.id = sectionId;
            bestHeading.classList.add("terms-section");

            link.href = "#" + sectionId;

            usedHeadings.add(bestHeading);

            matchedSections.push({
                link: link,
                heading: bestHeading
            });

            link.addEventListener("click", function (event) {

                event.preventDefault();

                bestHeading.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });

            });

        } else {

            link.style.display = "none";

        }

    });

    if ("IntersectionObserver" in window) {

        const observer = new IntersectionObserver(

            entries => {

                entries.forEach(entry => {

                    if (!entry.isIntersecting) return;

                    matchedSections.forEach(section => {

                        section.link.classList.toggle(
                            "active",
                            section.heading === entry.target
                        );

                    });

                });

            },

            {
                rootMargin: "-15% 0px -70% 0px",
                threshold: 0
            }

        );

        matchedSections.forEach(section => {
            observer.observe(section.heading);
        });

    }

}


});