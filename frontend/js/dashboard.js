
/* =====================================================
   SAFE RIDE - CUSTOMER DASHBOARD
   Backend API Integration
===================================================== */

const API_BASE_URL = "http://127.0.0.1:8000";

// -----------------------------------------------------
// GET ACCESS TOKEN
// -----------------------------------------------------

function getAccessToken() {
    return localStorage.getItem("safeRideAccessToken");
}

// -----------------------------------------------------
// CLEAR CUSTOMER SESSION
// -----------------------------------------------------

function clearCustomerSession() {
    localStorage.removeItem("safeRideAccessToken");
    localStorage.removeItem("safeRideRefreshToken");
    localStorage.removeItem("safeRideUserEmail");
}

// -----------------------------------------------------
// API REQUEST
// -----------------------------------------------------

async function apiRequest(endpoint, options = {}) {
    const token = getAccessToken();

    if (!token) {
        window.location.href = "customer-auth.html";
        throw new Error("Please log in to continue.");
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            "Authorization": `Bearer ${token}`,
            ...options.headers
        }
    });

    if (response.status === 401) {
        clearCustomerSession();
        window.location.href = "customer-auth.html";

        throw new Error("Your session has expired. Please log in again.");
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.detail || data.message || "Unable to complete request."
        );
    }

    return data;
}

// -----------------------------------------------------
// SAFE DOM UPDATE
// -----------------------------------------------------

function setText(id, value) {
    const element = document.getElementById(id);

    if (element) {
        element.textContent = value;
    }
}

// -----------------------------------------------------
// DISPLAY CUSTOMER INFORMATION
// -----------------------------------------------------

function displayCustomerProfile(customer) {
    const name = customer.name || "Customer";
    const email = customer.email || "Not available";
    const phone = customer.phone || "Not available";
    const address = customer.address || "Not provided";

    const firstLetter = name.trim().charAt(0).toUpperCase() || "C";

    setText("sidebarUserName", name);
    setText("headerUserName", name);
    setText("welcomeUserName", name);

    setText("sidebarAvatar", firstLetter);
    setText("headerAvatar", firstLetter);
    setText("profileAvatar", firstLetter);

    setText("profileName", name);
    setText("profileEmail", email);
    setText("profilePhone", phone);
    setText("profileAddress", address);
}

// -----------------------------------------------------
// LOAD CUSTOMER PROFILE
// -----------------------------------------------------

async function loadCustomerProfile() {
    try {
        const customer = await apiRequest("/users/me");

        if (customer.role && customer.role !== "customer") {
            throw new Error(
                "This dashboard is only for customer accounts."
            );
        }

        displayCustomerProfile(customer);

        console.log("Customer profile loaded successfully.");

    } catch (error) {
        console.error("Profile error:", error.message);
    }
}

// -----------------------------------------------------
// LOAD CUSTOMER BOOKINGS
// -----------------------------------------------------

async function loadCustomerBookings() {
    const tableBody = document.getElementById("recentBookingsBody");

    if (!tableBody) {
        console.warn("Booking table element not found.");
        return;
    }

    try {
        const result = await apiRequest("/users/my-bookings");

        const bookings = Array.isArray(result.bookings)
            ? result.bookings
            : [];

        setText(
            "totalBookings",
            result.total_bookings ?? bookings.length
        );

        const completedCount = bookings.filter(booking =>
            String(booking.status || "").toLowerCase() === "completed"
        ).length;

        setText("completedTrips", completedCount);

        if (bookings.length === 0) {
            tableBody.innerHTML = `
                <tr>
                    <td colspan="5" class="empty-bookings">
                        You haven't made any bookings yet.
                    </td>
                </tr>
            `;
            return;
        }

        tableBody.innerHTML = "";

        bookings.slice(0, 5).forEach(booking => {
            const row = document.createElement("tr");

            const bookingDate = booking.created_at
                ? new Date(booking.created_at).toLocaleDateString("en-IN")
                : "Not available";

            const amount = Number(booking.total_amount || 0);

            const cells = [
                `#${booking.booking_id ?? "N/A"}`,
                booking.service_name || "Unknown",
                bookingDate,
                booking.status || "Unknown",
                `₹ ${amount.toFixed(2)}`
            ];

            cells.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            tableBody.appendChild(row);
        });

        console.log("Customer bookings loaded successfully.");

    } catch (error) {
        console.error("Bookings error:", error.message);

        tableBody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-bookings">
                    Unable to load bookings. Please try again.
                </td>
            </tr>
        `;
    }
}

// -----------------------------------------------------
// MOBILE SIDEBAR
// -----------------------------------------------------

function initializeSidebar() {
    const menuToggle = document.getElementById("menuToggle");
    const sidebar = document.getElementById("dashboardSidebar");

    if (menuToggle && sidebar) {
        menuToggle.addEventListener("click", () => {
            sidebar.classList.toggle("open");
        });
    }

    document.querySelectorAll(".sidebar-link").forEach(link => {
        link.addEventListener("click", () => {
            document.querySelectorAll(".sidebar-link")
                .forEach(item => item.classList.remove("active"));

            link.classList.add("active");

            sidebar?.classList.remove("open");
        });
    });
}

// -----------------------------------------------------
// LOGOUT
// -----------------------------------------------------

function initializeLogout() {
    const logoutButton = document.getElementById("logoutButton");

    if (!logoutButton) return;

    logoutButton.addEventListener("click", () => {
        const confirmation = confirm(
            "Are you sure you want to log out?"
        );

        if (!confirmation) return;

        clearCustomerSession();

        window.location.href = "customer-auth.html";
    });
}

// -----------------------------------------------------
// NOTIFICATION BUTTON
// -----------------------------------------------------

function initializeNotifications() {
    const notificationButton =
        document.getElementById("headerNotification");

    if (!notificationButton) return;

    notificationButton.addEventListener("click", () => {
        alert("Notifications will be available here soon.");
    });
}

// -----------------------------------------------------
// INITIALIZE DASHBOARD
// -----------------------------------------------------

document.addEventListener("DOMContentLoaded", async () => {

    initializeSidebar();
    initializeLogout();
    initializeNotifications();

    if (!getAccessToken()) {
        window.location.href = "customer-auth.html";
        return;
    }

    await loadCustomerProfile();
    await loadCustomerBookings();

    if (window.lucide) {
        lucide.createIcons();
    }

    console.log("Safe Ride customer dashboard initialized.");
});
