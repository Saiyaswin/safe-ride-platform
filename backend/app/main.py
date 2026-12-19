from fastapi import FastAPI
from app.routers import user, auth, partner, vehicle, service, availability, admin, booking, assignment, partner_bookings, payment, rating, partner_dashboard, partner_wallet, customer_wallet
app = FastAPI(
    title="Ride Delivery Platform API",
    description="Backend API for Ride, Parcel and Food Delivery",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to Ride Delivery Platform!",
        "status": "Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "MySQL connected"
    }


app.include_router(user.router)
app.include_router(auth.router)
app.include_router(partner.router)
app.include_router(vehicle.router)
app.include_router(service.router)
app.include_router(availability.router)
app.include_router(admin.router)
app.include_router(booking.router)
app.include_router(assignment.router)
app.include_router(partner_bookings.router)
app.include_router(payment.router)
app.include_router(rating.router)
app.include_router(partner_dashboard.router)
app.include_router(partner_wallet.router)
app.include_router(customer_wallet.router)