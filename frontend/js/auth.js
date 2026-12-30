
const API_BASE_URL = "http://127.0.0.1:8000";

// Current registration email, used for OTP verification.
let pendingVerificationEmail = "";

// ------------------------------------------
// DOM ELEMENTS
// ------------------------------------------

const registerPanel = document.getElementById("registerPanel");
const otpPanel = document.getElementById("otpPanel");
const loginPanel = document.getElementById("loginPanel");

const registerForm = document.getElementById("registerForm");
const otpForm = document.getElementById("otpForm");
const loginForm = document.getElementById("loginForm");

const authMessage = document.getElementById("authMessage");

// ------------------------------------------
// MESSAGE HANDLING
// ------------------------------------------

function showMessage(message, type = "error") {
    if (!authMessage) return;

    authMessage.textContent = message;
    authMessage.className = type;
    authMessage.style.display = "block";
}

function clearMessage() {
    if (!authMessage) return;

    authMessage.textContent = "";
    authMessage.className = "";
    authMessage.style.display = "none";
}

// ------------------------------------------
// PANEL SWITCHING
// ------------------------------------------

function showPanel(panelName) {
    clearMessage();

    registerPanel?.classList.remove("active");
    otpPanel?.classList.remove("active");
    loginPanel?.classList.remove("active");

    if (panelName === "register") {
        registerPanel?.classList.add("active");
    } else if (panelName === "otp") {
        otpPanel?.classList.add("active");
    } else if (panelName === "login") {
        loginPanel?.classList.add("active");
    }
}

document.querySelectorAll("[data-show]").forEach(button => {
    button.addEventListener("click", () => {
        showPanel(button.dataset.show);
    });
});

// ------------------------------------------
// API REQUEST HANDLER
// ------------------------------------------

async function apiRequest(endpoint, method, body) {
    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: method,
        headers: {
            "Content-Type": "application/json"
        },
        body: body ? JSON.stringify(body) : undefined
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        data = {};
    }

    if (!response.ok) {
        throw new Error(
            data.detail || data.message || "Something went wrong. Please try again."
        );
    }

    return data;
}

// ------------------------------------------
// BUTTON LOADING HANDLER
// ------------------------------------------

function setButtonLoading(button, loading, normalText) {
    if (!button) return;

    button.disabled = loading;
    button.textContent = loading ? "Please wait..." : normalText;
}

// ------------------------------------------
// CUSTOMER REGISTRATION
// ------------------------------------------

registerForm?.addEventListener("submit", async event => {
    event.preventDefault();
    clearMessage();

    const name = document.getElementById("registerName").value.trim();
    const email = document.getElementById("registerEmail").value.trim();
    const phone = document.getElementById("registerPhone").value.trim();
    const address = document.getElementById("registerAddress").value.trim();
    const password = document.getElementById("registerPassword").value;
    const confirmPassword = document.getElementById("confirmPassword").value;

    const registerButton = document.getElementById("registerButton");

    if (password !== confirmPassword) {
        showMessage("Passwords do not match.");
        return;
    }

    if (password.length < 8) {
        showMessage("Password must contain at least 8 characters.");
        return;
    }

    const registrationData = {
        name: name,
        email: email,
        phone: phone,
        password: password,
        address: address || null
    };

    try {
        setButtonLoading(registerButton, true, "Create Account");

        const result = await apiRequest(
            "/users/register",
            "POST",
            registrationData
        );

        pendingVerificationEmail = result.email || email;

        document.getElementById("otpEmailDisplay").textContent =
            pendingVerificationEmail;

        registerForm.reset();

        showPanel("otp");

        showMessage(
            "Registration successful! Please check your email for the OTP.",
            "success"
        );

    } catch (error) {
        showMessage(error.message);
    } finally {
        setButtonLoading(registerButton, false, "Create Account");
    }
});

// ------------------------------------------
// EMAIL OTP VERIFICATION
// ------------------------------------------

otpForm?.addEventListener("submit", async event => {
    event.preventDefault();
    clearMessage();

    const otp = document.getElementById("otpInput").value.trim();
    const verifyButton = document.getElementById("verifyButton");

    if (!pendingVerificationEmail) {
        showMessage("Registration email not found. Please register again.");
        return;
    }

    if (!/^[0-9]{6}$/.test(otp)) {
        showMessage("Please enter a valid 6-digit OTP.");
        return;
    }

    try {
        setButtonLoading(verifyButton, true, "Verify Email");

        const result = await apiRequest(
            "/email-otp/verify",
            "POST",
            {
                email: pendingVerificationEmail,
                otp: otp
            }
        );

        otpForm.reset();

        // Move to login only after successful verification.
        document.getElementById("loginEmail").value =
            pendingVerificationEmail;

        showPanel("login");

        showMessage(
            result.message || "Email verified successfully! You can now log in.",
            "success"
        );

        pendingVerificationEmail = "";

    } catch (error) {
        showMessage(error.message);
    } finally {
        setButtonLoading(verifyButton, false, "Verify Email");
    }
});

// ------------------------------------------
// RESEND EMAIL OTP
// ------------------------------------------

document.getElementById("resendOtpButton")?.addEventListener(
    "click",
    async event => {
        clearMessage();

        const resendButton = event.currentTarget;

        if (!pendingVerificationEmail) {
            showMessage("Registration email not found. Please register again.");
            return;
        }

        try {
            setButtonLoading(resendButton, true, "Resend OTP");

            const result = await apiRequest(
                "/email-otp/resend",
                "POST",
                {
                    email: pendingVerificationEmail
                }
            );

            showMessage(
                result.message || "A new OTP has been sent to your email.",
                "success"
            );

        } catch (error) {
            showMessage(error.message);
        } finally {
            setButtonLoading(resendButton, false, "Resend OTP");
        }
    }
);

// ------------------------------------------
// CUSTOMER LOGIN
// ------------------------------------------

loginForm?.addEventListener("submit", async event => {
    event.preventDefault();
    clearMessage();

    const email = document.getElementById("loginEmail").value.trim();
    const password = document.getElementById("loginPassword").value;

    const loginButton = document.getElementById("loginButton");

    try {
        setButtonLoading(loginButton, true, "Login");

        const result = await apiRequest(
            "/auth/login",
            "POST",
            {
                email: email,
                password: password
            }
        );

        // Save tokens only after successful login.
        localStorage.setItem("safeRideAccessToken", result.access_token);
        localStorage.setItem("safeRideRefreshToken", result.refresh_token);
        localStorage.setItem("safeRideUserEmail", email);

        showMessage("Login successful!", "success");

        console.log("Safe Ride customer login successful.");

        // We will connect this to the customer dashboard
        window.location.href = "customer-dashboard.html";
        // after the dashboard page is ready.


    } catch (error) {
        const message = error.message;

        if (
            message.toLowerCase().includes("verify your email") ||
            message.toLowerCase().includes("email is not verified")
        ) {
            showMessage(
                "Your email is not verified. Please verify your email using the OTP sent to your registered email address."
            );
        } else {
            showMessage(message);
        }
    } finally {
        setButtonLoading(loginButton, false, "Login");
    }
});

// ------------------------------------------
// INITIAL PAGE STATE
// ------------------------------------------

showPanel("register");
