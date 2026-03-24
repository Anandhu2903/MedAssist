// ===============================
// MedAssist Frontend Script
// ===============================

const API_BASE = "http://127.0.0.1:8000";

document.addEventListener("DOMContentLoaded", function () {

    // =====================================
    // DOCTOR LOGIN
    // =====================================
    if (window.location.pathname.includes("doctor-login.html")) {

        const loginForm = document.querySelector("form");

        if (loginForm) {
            loginForm.addEventListener("submit", async function (e) {
                e.preventDefault();

                const email = document.getElementById("email").value.trim();
                const password = document.getElementById("password").value.trim();

                try {
                    const response = await fetch(`${API_BASE}/doctor/login`, {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            email: email,
                            password: password
                        })
                    });

                    const data = await response.json();

                    if (response.ok) {
                        // Store doctor JWT token
                        localStorage.setItem("doctor_token", data.access_token);

                        // Redirect to dashboard
                        window.location.href = "doctor-dashboard.html";
                    } else {
                        alert(data.detail || "Login failed");
                    }

                } catch (error) {
                    console.error("Error:", error);
                    alert("Server error");
                }
            });
        }
    }

    // =====================================
    // PROTECT DOCTOR DASHBOARD
    // =====================================
    if (window.location.pathname.includes("doctor-dashboard.html")) {

        const token = localStorage.getItem("doctor_token");

        if (!token) {
            window.location.href = "doctor-login.html";
        }
    }

});


// =====================================
// OPTIONAL: LOGOUT FUNCTION
// =====================================

function doctorLogout() {
    localStorage.removeItem("doctor_token");
    window.location.href = "doctor-login.html";
}