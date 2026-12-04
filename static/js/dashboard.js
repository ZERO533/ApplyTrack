
const companyLogos = document.querySelectorAll(".company-logo");

companyLogos.forEach(function (logo) {

    logo.addEventListener("error", function () {

        const fallback = logo.nextElementSibling;

        if (fallback) {
            fallback.style.display = "inline-flex";
        }

        logo.remove();

    });

});
