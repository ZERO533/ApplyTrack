
const companyInput = document.getElementById("company-name-input");
const suggestionsContainer = document.getElementById("company-suggestions");

let debounceTimer;
let latestRequestId = 0;


// Company Search
companyInput.addEventListener("input", function () {

    // Generate a new ID for every input change
    const currentRequestId = ++latestRequestId;

    clearTimeout(debounceTimer);

    const companyName = companyInput.value.trim();

    if (companyName.length < 2) {
        suggestionsContainer.innerHTML = "";
        return;
    }

    debounceTimer = setTimeout(function () {

        fetch(`/company-suggestions/?q=${encodeURIComponent(companyName)}`)
            .then(response => response.json())
            .then(data => {

                // Ignore outdated responses
                if (currentRequestId !== latestRequestId) {
                    return;
                }

                suggestionsContainer.innerHTML = "";

                if (data.error) {
                    suggestionsContainer.textContent = data.error;
                    return;
                }

                data.companies.forEach(function (company) {

                    const suggestion = document.createElement("button");
                    suggestion.type = "button";

                    const logo = document.createElement("img");
                    logo.src = company.logo_url;
                    logo.alt = company.name + " logo";
                    logo.width = 35;
                    logo.height = 35;

                    const name = document.createElement("span");
                    name.textContent = company.name;

                    const domain = document.createElement("span");
                    domain.textContent = company.domain;

                    // Assign CSS classes
                    suggestion.className = "company-suggestion";
                    logo.className = "company-suggestion-logo";
                    name.className = "company-suggestion-name";
                    domain.className = "company-suggestion-domain";

                    suggestion.appendChild(logo);
                    suggestion.appendChild(name);
                    suggestion.appendChild(domain);

                    // Select Company
                    suggestion.addEventListener("click", function () {

                        // Invalidate pending search responses
                        latestRequestId++;
                        clearTimeout(debounceTimer);

                        const csrfToken = document.querySelector(
                            '[name=csrfmiddlewaretoken]'
                        ).value;

                        fetch("/select-company/", {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/x-www-form-urlencoded",
                                "X-CSRFToken": csrfToken
                            },
                            body: new URLSearchParams({
                            selection_token: company.selection_token
                            })
                        })
                            .then(response => response.json())
                            .then(result => {

                                if (result.success) {
                                    companyInput.value = result.company.name;
                                    suggestionsContainer.innerHTML = "";
                                } else {
                                    suggestionsContainer.textContent = result.error;
                                }

                            })
                            .catch(error => {
                                console.error("Company selection failed:", error);
                            });

                    });

                    suggestionsContainer.appendChild(suggestion);
                });

            })
            .catch(error => {

                if (currentRequestId === latestRequestId) {
                    console.error("Company search failed:", error);
                }

            });

    }, 2000);

});
