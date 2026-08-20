// Toggle password visibility on login page
document.addEventListener("DOMContentLoaded", function () {
  const toggle = document.getElementById("togglePassword");
  const pwdField = document.getElementById("password");
  if (toggle && pwdField) {
    toggle.addEventListener("click", function () {
      const isPassword = pwdField.getAttribute("type") === "password";
      pwdField.setAttribute("type", isPassword ? "text" : "password");
      const icon = toggle.querySelector("i") || toggle;
      icon.classList.toggle("bi-eye");
      icon.classList.toggle("bi-eye-slash");
    });
  }

  // Generic confirm-delete for any form with class "confirm-delete"
  document.querySelectorAll(".confirm-delete").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      const name = form.getAttribute("data-name") || "this record";
      if (!confirm("Are you sure you want to delete " + name + "? This action cannot be undone.")) {
        e.preventDefault();
      }
    });
  });

  // Auto-dismiss alerts after 5 seconds
  document.querySelectorAll(".alert").forEach(function (alertEl) {
    setTimeout(function () {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      if (bsAlert) bsAlert.close();
    }, 5000);
  });

  // "Mark all present" / "Mark all absent" quick buttons on attendance page
  const markAllPresent = document.getElementById("markAllPresent");
  const markAllAbsent = document.getElementById("markAllAbsent");
  if (markAllPresent) {
    markAllPresent.addEventListener("click", function () {
      document.querySelectorAll('input[type=radio][value=Present]').forEach(r => r.checked = true);
    });
  }
  if (markAllAbsent) {
    markAllAbsent.addEventListener("click", function () {
      document.querySelectorAll('input[type=radio][value=Absent]').forEach(r => r.checked = true);
    });
  }

  // Simple client-side search filter for tables with data-search-target
  const searchBox = document.getElementById("quickSearch");
  if (searchBox) {
    searchBox.addEventListener("keyup", function () {
      const filter = searchBox.value.toLowerCase();
      const table = document.getElementById(searchBox.getAttribute("data-search-target"));
      if (!table) return;
      table.querySelectorAll("tbody tr").forEach(function (row) {
        row.style.display = row.textContent.toLowerCase().includes(filter) ? "" : "none";
      });
    });
  }
});
