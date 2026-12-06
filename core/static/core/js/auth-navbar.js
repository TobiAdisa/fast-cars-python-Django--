
document.addEventListener("DOMContentLoaded", function () {
    const userMenu = document.getElementById("userMenu");
    const userMenuTrigger = document.getElementById("userMenuTrigger");
    const userDropdown = document.getElementById("userDropdown");

    if (!userMenu || !userMenuTrigger || !userDropdown) {
        return;
    }

    userMenuTrigger.setAttribute("aria-expanded", "false");

    userMenuTrigger.addEventListener("click", function (event) {
        event.stopPropagation();

        const isOpen = userDropdown.classList.toggle("open");

        userMenuTrigger.setAttribute("aria-expanded", isOpen);
    });

    userDropdown.addEventListener("click", function (event) {
        event.stopPropagation();
    });

    document.addEventListener("click", function () {
        userDropdown.classList.remove("open");
        userMenuTrigger.setAttribute("aria-expanded", "false");
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            userDropdown.classList.remove("open");
            userMenuTrigger.setAttribute("aria-expanded", "false");
        }
    });
});
