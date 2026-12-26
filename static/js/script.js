// Ask before deleting something
document.querySelectorAll(".delete-form").forEach(function (form) {
    form.addEventListener("submit", function (event) {
        if (!confirm(form.dataset.message)) {
            event.preventDefault();
        }
    });
});