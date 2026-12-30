
/* ==========================================
   SAFE RIDE - MAIN JAVASCRIPT
   Map + GPS + OSRM Route Calculation
========================================== */


/* ---------- ELEMENTS ---------- */

const serviceTabs = document.querySelectorAll(".service-tab");

const pickupInput = document.getElementById("pickup");
const dropoffInput = document.getElementById("dropoff");

const seePricesBtn = document.getElementById("seePrices");

const changeCityBtn = document.getElementById("changeCity");
const selectedCity = document.getElementById("selectedCity");

const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");

const mapElement = document.getElementById("safeRideMap");
const locateMeBtn = document.getElementById("locateMeBtn");
const selectPickupBtn = document.getElementById("selectPickupBtn");
const selectDropoffBtn = document.getElementById("selectDropoffBtn");
const mapStatus = document.getElementById("mapStatus");


/* ---------- SERVICE TABS ---------- */

let currentService = "ride";

const servicePlaceholders = {
    ride: {
        pickup: "Enter pickup location",
        dropoff: "Where do you want to go?"
    },
    delivery: {
        pickup: "Enter parcel pickup location",
        dropoff: "Enter delivery destination"
    },
    food: {
        pickup: "Enter your delivery location",
        dropoff: "Enter food delivery destination"
    }
};

serviceTabs.forEach(tab => {
    tab.addEventListener("click", () => {
        serviceTabs.forEach(item => item.classList.remove("active"));

        tab.classList.add("active");
        currentService = tab.dataset.service;

        if (pickupInput && dropoffInput) {
            pickupInput.placeholder =
                servicePlaceholders[currentService].pickup;

            dropoffInput.placeholder =
                servicePlaceholders[currentService].dropoff;
        }

        console.log("Selected service:", currentService);
    });
});


/* ---------- CITY COORDINATES ---------- */

const availableCities = [
    "Bengaluru",
    "Hyderabad",
    "Chennai",
    "Mumbai",
    "Delhi",
    "Pune",
    "Vijayawada",
    "Visakhapatnam"
];

const cityCoordinates = {
    Bengaluru: [12.9716, 77.5946],
    Hyderabad: [17.3850, 78.4867],
    Chennai: [13.0827, 80.2707],
    Mumbai: [19.0760, 72.8777],
    Delhi: [28.6139, 77.2090],
    Pune: [18.5204, 73.8567],
    Vijayawada: [16.5062, 80.6480],
    Visakhapatnam: [17.6868, 83.2185]
};


/* ---------- MAP VARIABLES ---------- */

let safeRideMap = null;

let pickupMarker = null;
let dropoffMarker = null;

let routeLayer = null;
let activeLocationType = "pickup";

let routeRequestNumber = 0;

let routeDistanceKm = null;
let routeDurationMinutes = null;


/* ---------- MAP STATUS ---------- */

function setMapStatus(message) {
    if (mapStatus) {
        mapStatus.textContent = message;
    }
}


/* ---------- ROUTE SUMMARY UI ---------- */

let routeSummary = null;

function createRouteSummary() {
    if (!mapElement || routeSummary) return;

    routeSummary = document.createElement("div");

    routeSummary.id = "routeSummary";

    routeSummary.style.cssText = `
        display: none;
        margin-top: 15px;
        padding: 16px 20px;
        background: rgba(118, 80, 255, 0.12);
        border: 1px solid rgba(160, 130, 255, 0.35);
        border-radius: 14px;
        color: #ffffff;
        display: none;
        gap: 24px;
        flex-wrap: wrap;
        align-items: center;
    `;

    routeSummary.innerHTML = `
        <div>
            <small style="color:#b9acd9;">ROAD DISTANCE</small>
            <div id="routeDistance"
                 style="font-size:21px;font-weight:700;margin-top:5px;">
                --
            </div>
        </div>

        <div>
            <small style="color:#b9acd9;">ESTIMATED TIME</small>
            <div id="routeDuration"
                 style="font-size:21px;font-weight:700;margin-top:5px;">
                --
            </div>
        </div>
    `;

    mapElement.insertAdjacentElement("afterend", routeSummary);
}


/* ---------- REVERSE GEOCODING ---------- */

async function getAddressFromCoordinates(latitude, longitude) {

    const url =
        "https://nominatim.openstreetmap.org/reverse" +
        `?format=jsonv2&lat=${encodeURIComponent(latitude)}` +
        `&lon=${encodeURIComponent(longitude)}`;

    const response = await fetch(url, {
        headers: {
            "Accept": "application/json"
        }
    });

    if (!response.ok) {
        throw new Error("Address lookup failed");
    }

    const data = await response.json();

    return data.display_name ||
        `${latitude.toFixed(6)}, ${longitude.toFixed(6)}`;
}


/* ---------- UPDATE ROUTE SUMMARY ---------- */

function updateRouteSummary(distance, duration) {

    if (!routeSummary) return;

    const distanceElement =
        document.getElementById("routeDistance");

    const durationElement =
        document.getElementById("routeDuration");

    if (!distanceElement || !durationElement) return;

    distanceElement.textContent =
        `${distance.toFixed(2)} km`;

    durationElement.textContent =
        `${Math.max(1, Math.round(duration))} min`;

    routeSummary.style.display = "flex";
}


/* ---------- CLEAR ROUTE ---------- */

function clearRoute() {

    routeRequestNumber++;

    if (routeLayer && safeRideMap) {
        safeRideMap.removeLayer(routeLayer);
        routeLayer = null;
    }

    routeDistanceKm = null;
    routeDurationMinutes = null;

    if (routeSummary) {
        routeSummary.style.display = "none";
    }
}


/* ---------- CALCULATE ROAD ROUTE ---------- */

/*
   OSRM expects longitude,latitude order.
   Leaflet markers use latitude,longitude order.
*/

async function calculateRoute() {

    if (!safeRideMap || !pickupMarker || !dropoffMarker) {
        return;
    }

    const requestNumber = ++routeRequestNumber;

    const pickup = pickupMarker.getLatLng();
    const dropoff = dropoffMarker.getLatLng();

    const url =
        "https://router.project-osrm.org/route/v1/driving/" +
        `${pickup.lng},${pickup.lat};${dropoff.lng},${dropoff.lat}` +
        "?overview=full&geometries=geojson";

    setMapStatus("Calculating road route...");

    try {

        const response = await fetch(url);

        if (!response.ok) {
            throw new Error("Routing service request failed.");
        }

        const data = await response.json();

        // Ignore an older request if the user has moved a marker.
        if (requestNumber !== routeRequestNumber) {
            return;
        }

        if (
            data.code !== "Ok" ||
            !data.routes ||
            data.routes.length === 0
        ) {
            throw new Error("No driving route was found.");
        }

        const route = data.routes[0];

        // Remove the previous route.
        if (routeLayer) {
            safeRideMap.removeLayer(routeLayer);
        }

        // Draw the new road route.
        routeLayer = L.geoJSON(route.geometry, {
            style: {
                color: "#9875ff",
                weight: 6,
                opacity: 0.9
            }
        }).addTo(safeRideMap);

        routeDistanceKm = route.distance / 1000;

        routeDurationMinutes = route.duration / 60;

        updateRouteSummary(
            routeDistanceKm,
            routeDurationMinutes
        );

        safeRideMap.fitBounds(
            routeLayer.getBounds(),
            {
                padding: [40, 40]
            }
        );

        setMapStatus("Road route calculated successfully.");

        console.log("Route calculation:", {
            distance_km: routeDistanceKm,
            duration_minutes: routeDurationMinutes
        });

    } catch (error) {

        if (requestNumber !== routeRequestNumber) {
            return;
        }

        console.error("Route calculation error:", error);

        setMapStatus(
            "Unable to calculate the route. Please try again."
        );

        if (routeSummary) {
            routeSummary.style.display = "none";
        }
    }
}


/* ---------- SELECT LOCATION ---------- */

async function setSelectedLocation(
    latitude,
    longitude,
    locationType
) {

    if (!safeRideMap || !window.L) return;

    const coordinates = [latitude, longitude];

    if (locationType === "pickup") {

        if (pickupMarker) {
            pickupMarker.setLatLng(coordinates);
        } else {
            pickupMarker = L.marker(coordinates)
                .addTo(safeRideMap)
                .bindPopup("Pickup Location");
        }

    } else {

        if (dropoffMarker) {
            dropoffMarker.setLatLng(coordinates);
        } else {
            dropoffMarker = L.marker(coordinates)
                .addTo(safeRideMap)
                .bindPopup("Drop-off Location");
        }
    }

    clearRoute();

    const targetInput =
        locationType === "pickup"
            ? pickupInput
            : dropoffInput;

    setMapStatus("Getting selected location address...");

    // Start route calculation as soon as both markers exist.
    if (pickupMarker && dropoffMarker) {
        calculateRoute();
    }

    try {

        const address =
            await getAddressFromCoordinates(
                latitude,
                longitude
            );

        if (targetInput) {
            targetInput.value = address;
            targetInput.style.color = "#ffffff";
        }

        const marker =
            locationType === "pickup"
                ? pickupMarker
                : dropoffMarker;

        marker.bindPopup(
            `<strong>${locationType === "pickup" ? "Pickup" : "Drop-off"}</strong><br>${address}`
        );

        if (!pickupMarker || !dropoffMarker) {
            setMapStatus(
                `${locationType === "pickup" ? "Pickup" : "Drop-off"} location selected. Now select the other location.`
            );
        }

    } catch (error) {

        console.warn("Address lookup error:", error);

        const coordinateText =
            `${latitude.toFixed(6)}, ${longitude.toFixed(6)}`;

        if (targetInput) {
            targetInput.value = coordinateText;
        }

        if (!pickupMarker || !dropoffMarker) {
            setMapStatus(
                "Location selected. Address lookup unavailable; coordinates added."
            );
        }
    }
}


/* ---------- PICKUP / DROP-OFF BUTTONS ---------- */

function setActiveLocationType(type) {

    activeLocationType = type;

    if (selectPickupBtn) {
        selectPickupBtn.classList.toggle(
            "active",
            type === "pickup"
        );
    }

    if (selectDropoffBtn) {
        selectDropoffBtn.classList.toggle(
            "active",
            type === "dropoff"
        );
    }

    setMapStatus(
        type === "pickup"
            ? "Tap the map to select your pickup location."
            : "Tap the map to select your drop-off location."
    );
}

if (selectPickupBtn) {
    selectPickupBtn.addEventListener("click", () => {
        setActiveLocationType("pickup");
    });
}

if (selectDropoffBtn) {
    selectDropoffBtn.addEventListener("click", () => {
        setActiveLocationType("dropoff");
    });
}


/* ---------- INITIALIZE MAP ---------- */

function initializeSafeRideMap() {

    if (!mapElement) return;

    if (!window.L) {
        setMapStatus("Map library unavailable. Please refresh the page.");
        console.error("Leaflet was not loaded.");
        return;
    }

    safeRideMap = L.map(mapElement).setView(
        cityCoordinates.Bengaluru,
        12
    );

    L.tileLayer(
        "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
        {
            maxZoom: 19,
            attribution:
                '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }
    ).addTo(safeRideMap);

    safeRideMap.on("click", event => {

        setSelectedLocation(
            event.latlng.lat,
            event.latlng.lng,
            activeLocationType
        );

    });

    createRouteSummary();

    setActiveLocationType("pickup");

    setTimeout(() => {
        safeRideMap.invalidateSize();
    }, 300);

    console.log("Safe Ride map initialized.");
}

if (mapElement) {
    initializeSafeRideMap();
}


/* ---------- CURRENT GPS LOCATION ---------- */

if (locateMeBtn) {

    locateMeBtn.addEventListener("click", () => {

        if (!navigator.geolocation) {
            setMapStatus("Your browser does not support location access.");
            return;
        }

        const originalText = locateMeBtn.textContent;

        locateMeBtn.disabled = true;
        locateMeBtn.textContent = "Finding location...";

        setMapStatus("Getting your current location...");

        navigator.geolocation.getCurrentPosition(

            position => {

                const latitude = position.coords.latitude;
                const longitude = position.coords.longitude;

                safeRideMap.setView(
                    [latitude, longitude],
                    16
                );

                setSelectedLocation(
                    latitude,
                    longitude,
                    "pickup"
                );

                locateMeBtn.disabled = false;
                locateMeBtn.textContent = originalText;
            },

            error => {

                console.error("GPS error:", error);

                setMapStatus(
                    "Unable to get location. Check browser permissions."
                );

                locateMeBtn.disabled = false;
                locateMeBtn.textContent = originalText;
            },

            {
                enableHighAccuracy: true,
                timeout: 15000,
                maximumAge: 60000
            }
        );
    });
}


/* ---------- CHANGE CITY ---------- */

if (changeCityBtn && selectedCity) {

    changeCityBtn.addEventListener("click", () => {

        const cityOptions = availableCities
            .map((city, index) => `${index + 1}. ${city}`)
            .join("\n");

        const choice = prompt(
            "Choose your city:\n\n" + cityOptions
        );

        if (!choice || choice.trim() === "") return;

        const selectedIndex = Number(choice) - 1;

        if (
            Number.isInteger(selectedIndex) &&
            selectedIndex >= 0 &&
            selectedIndex < availableCities.length
        ) {

            const city = availableCities[selectedIndex];

            selectedCity.textContent = city;

            if (safeRideMap) {
                safeRideMap.setView(
                    cityCoordinates[city],
                    12
                );
            }

            console.log("City changed:", city);

        } else {
            alert("Please enter a valid city number.");
        }
    });
}


/* ---------- SEE PRICES ---------- */

if (seePricesBtn && pickupInput && dropoffInput) {

    seePricesBtn.addEventListener("click", () => {

        const pickup = pickupInput.value.trim();
        const dropoff = dropoffInput.value.trim();

        if (!pickup) {
            pickupInput.focus();
            alert("Please enter your pickup location.");
            return;
        }

        if (!dropoff) {
            dropoffInput.focus();
            alert("Please enter your destination.");
            return;
        }

        const buttonText =
            seePricesBtn.querySelector(".price-btn-text");

        const originalText = buttonText
            ? buttonText.textContent
            : seePricesBtn.textContent;

        if (buttonText) {
            buttonText.textContent = "Checking...";
        } else {
            seePricesBtn.textContent = "Checking...";
        }

        seePricesBtn.disabled = true;

        console.log("Booking request:", {
            service: currentService,
            pickup: pickup,
            dropoff: dropoff,
            city: selectedCity
                ? selectedCity.textContent.trim()
                : "",
            distance_km: routeDistanceKm,
            estimated_duration_minutes: routeDurationMinutes
        });

        setTimeout(() => {

            if (buttonText) {
                buttonText.textContent = originalText;
            } else {
                seePricesBtn.textContent = originalText;
            }

            seePricesBtn.disabled = false;

            alert(
                "Your details are ready!\n\n" +
                "Service: " + currentService +
                "\nPickup: " + pickup +
                "\nDestination: " + dropoff +
                "\nDistance: " +
                (routeDistanceKm !== null
                    ? routeDistanceKm.toFixed(2) + " km"
                    : "Not calculated") +
                "\nEstimated time: " +
                (routeDurationMinutes !== null
                    ? Math.round(routeDurationMinutes) + " min"
                    : "Not calculated") +
                "\n\nFare calculation API is still pending."
            );

        }, 1000);
    });
}


/* ---------- MOBILE NAVIGATION ---------- */

if (menuToggle && navLinks) {

    menuToggle.addEventListener("click", () => {

        const isOpen = navLinks.classList.toggle("show");

        menuToggle.setAttribute(
            "aria-expanded",
            String(isOpen)
        );

        menuToggle.textContent = isOpen ? "✕" : "☰";
    });
}


/* ---------- CLOSE MOBILE MENU ---------- */

document.querySelectorAll(".nav-link").forEach(link => {

    link.addEventListener("click", () => {

        if (navLinks) {
            navLinks.classList.remove("show");
        }

        if (menuToggle) {
            menuToggle.setAttribute("aria-expanded", "false");
            menuToggle.textContent = "☰";
        }
    });
});


/* ---------- ACTIVE NAVIGATION ---------- */

const sections = document.querySelectorAll("main section[id]");
const navigationLinks = document.querySelectorAll(".nav-link");

if ("IntersectionObserver" in window) {

    const sectionObserver = new IntersectionObserver(
        entries => {

            entries.forEach(entry => {

                if (entry.isIntersecting) {

                    navigationLinks.forEach(link => {

                        link.classList.remove("active");

                        if (
                            link.getAttribute("href") ===
                            "#" + entry.target.id
                        ) {
                            link.classList.add("active");
                        }
                    });
                }
            });

        },
        { threshold: 0.35 }
    );

    sections.forEach(section => {
        sectionObserver.observe(section);
    });
}


/* ---------- SCROLL REVEAL ---------- */

const revealElements = document.querySelectorAll(
    ".service-card, .partner-content, .section-heading"
);

if ("IntersectionObserver" in window) {

    revealElements.forEach(element => {

        element.style.opacity = "0";
        element.style.transform = "translateY(30px)";
        element.style.transition =
            "opacity 0.8s ease, transform 0.8s ease";
    });

    const revealObserver = new IntersectionObserver(
        (entries, observer) => {

            entries.forEach(entry => {

                if (entry.isIntersecting) {

                    entry.target.style.opacity = "1";
                    entry.target.style.transform = "translateY(0)";

                    observer.unobserve(entry.target);
                }
            });

        },
        { threshold: 0.15 }
    );

    revealElements.forEach(element => {
        revealObserver.observe(element);
    });
}


/* ---------- INPUT RESET ---------- */

[pickupInput, dropoffInput].forEach(input => {

    if (!input) return;

    input.addEventListener("input", () => {
        input.style.color = "#ffffff";
    });
});


/* ---------- INITIALIZATION ---------- */

console.log(
    "%c SAFE RIDE ",
    "background: #7650ff; color: white; font-size: 20px; padding: 10px;"
);

console.log("Safe Ride homepage initialized successfully.");
