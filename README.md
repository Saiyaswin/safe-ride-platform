
<div align="center">

# 🚖 Safe Ride Platform

### Unified Ride, Parcel & Food Delivery Platform

![Status](https://img.shields.io/badge/Status-In_Development-orange?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-D71F00?style=for-the-badge)
![JWT](https://img.shields.io/badge/JWT-181717?style=for-the-badge)

*Building an integrated platform for everyday
transportation and delivery services.*

</div>

---

## 📌 Project Overview

Safe Ride is an ongoing full-stack software
development project focused on integrating
ride booking, parcel delivery and food delivery
within a unified platform.

The application uses FastAPI and MySQL for
backend development, with a customer-facing
interface built using HTML, CSS and JavaScript.

The project follows a modular architecture
covering customer accounts, service partners,
authentication, bookings, payments, wallets,
notifications and location-based services.

> **Project Status:** In Development.
> Current features are subject to further implementation,
> integration, security review and testing.

---

## 🎯 Project Objectives

- Build a unified multi-service platform.
- Develop customer and service partner workflows.
- Implement modular REST APIs.
- Integrate authentication and email verification.
- Manage bookings and service assignments.
- Develop payment and wallet management modules.
- Integrate location-based services.
- Create responsive user interfaces.
- Establish a maintainable database architecture.

---

## 🚀 Service Categories

| Service | Description |
|---|---|
| Ride Booking | Transportation booking workflows |
| Parcel Delivery | Pickup and delivery of parcels |
| Food Delivery | Restaurant and food-order workflows |

Backend booking endpoints exist for all three
service categories. Complete service integration
remains under development.

---

## 📊 Current Development Highlights

| Component | Current State |
|---|---|
| Backend Framework | FastAPI |
| API Router Modules | 18 registered modules |
| Database | MySQL |
| ORM | SQLAlchemy |
| Frontend | HTML, CSS and JavaScript |
| Authentication | JWT-based components |
| Email Verification | OTP components and interface |
| Location Services | Google Maps integration code |
| Customer Dashboard | Frontend available |
| Deployment | Not independently verified |

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python, JavaScript |
| Frontend | HTML5, CSS3, JavaScript |
| Backend | FastAPI, REST APIs |
| Database | MySQL |
| ORM | SQLAlchemy |
| Data Validation | Pydantic |
| Authentication | JWT, Python-Jose |
| Password Hashing Dependencies | Pwdlib, Argon2 |
| Location Services | Google Maps |
| Database Driver | PyMySQL |
| Configuration | Python-dotenv |
| Server | Uvicorn |
| Version Control | Git, GitHub |
| Development Environment | PyCharm |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Customer Web Interface] --> B[FastAPI REST API]
    C[Partner and Admin Clients - Planned] --> B
    B --> D[Authentication and Verification]
    B --> E[Booking and Assignment Modules]
    B --> F[User and Partner Management]
    B --> G[Payments and Wallets]
    B --> H[Notifications and Location Services]
    D --> I[Application Services]
    E --> I
    F --> I
    G --> I
    H --> I
    I --> J[SQLAlchemy ORM]
    J --> K[MySQL Database]
    H --> L[Google Maps Integration]
```

This diagram represents the high-level architecture
and intended client integration. Full end-to-end
functionality remains under development.

---

## ⚙️ Backend Modules

| Module | Responsibility |
|---|---|
| User | Customer account management |
| Auth | Authentication and access tokens |
| Partner | Service partner management |
| Vehicle | Vehicle information |
| Service | Service management |
| Availability | Partner availability |
| Admin | Administrative operations |
| Booking | Ride, parcel and food bookings |
| Assignment | Booking assignment |
| Partner Bookings | Partner booking operations |
| Payment | Payment-related operations |
| Rating | Customer and service ratings |
| Partner Dashboard | Partner activity |
| Partner Wallet | Partner wallet operations |
| Customer Wallet | Customer wallet operations |
| Notification | Notification management |
| Email Verification | Email OTP verification |
| Maps | Location-related API operations |

All 18 router modules are registered in
the FastAPI application.

The presence of these modules does not
establish that every workflow is complete
or production-ready.

---

## 🖥️ Customer Frontend

The current frontend includes three main pages.

### Landing Page

- Introduction to Safe Ride.
- Service categories.
- Customer navigation.

### Customer Authentication

- Customer registration interface.
- Email verification screen.
- OTP resend controls.
- Customer sign-in interface.

### Customer Dashboard

- Customer account overview.
- Ride booking interface.
- Parcel delivery interface.
- Food delivery interface.
- Recent bookings section.
- Wallet balance display.
- Profile information.
- Notification controls.

The frontend is being developed alongside
the backend API. Complete functionality
and integration require further testing.

---

## 🔐 Authentication & Security

The project includes code and models supporting:

- JWT-based authentication.
- Email OTP verification.
- Refresh token management.
- Authorization dependencies.
- Environment-based configuration.

Security requirements before deployment include:

- Keeping credentials outside source code.
- Validating access permissions.
- Reviewing token expiration and revocation.
- Protecting customer information.
- Validating API inputs.
- Reviewing payment-related security.
- Conducting comprehensive security testing.

These are development components and requirements,
not a claim of completed security certification.

---

## 🗄️ Database Architecture

The backend uses MySQL and SQLAlchemy ORM
to organize application data.

### Core Data Entities

- Users
- Service partners
- Vehicles
- Services
- Bookings
- Booking requests
- Rides
- Parcels
- Restaurants
- Menu items
- Food orders
- Payments
- Ratings
- Wallets
- Customer wallets
- Email OTPs
- Refresh tokens
- Notifications

Database relationships are represented through
SQLAlchemy application models.

Database structure and migration procedures
remain subject to ongoing development.

---

## 📁 Project Structure

```text
safe-ride-platform/
│
├── backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── database.py
│   │   └── main.py
│   ├── check_database.py
│   ├── check_relationships.py
│   └── requirements.txt
│
├── frontend/
│   ├── css/
│   │   ├── auth.css
│   │   ├── dashboard.css
│   │   └── style.css
│   ├── js/
│   │   ├── app.js
│   │   ├── auth.js
│   │   └── dashboard.js
│   ├── pages/
│   │   ├── customer-auth.html
│   │   └── customer-dashboard.html
│   └── index.html
│
├── .gitignore
└── README.md
```

---

## 🚧 Local Development

Clone the repository:

```bash
git clone https://github.com/Saiyaswin/safe-ride-platform.git
cd safe-ride-platform/backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate on Windows:

```bash
venv\Scripts\activate
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the required MySQL database and
environment variables locally before launching.

Email and Google Maps integrations require
appropriate private configuration.

Start the FastAPI backend:

```bash
uvicorn app.main:app --reload
```

### API Development Resources

| Resource | Local URL |
|---|---|
| Backend | http://127.0.0.1:8000 |
| Swagger UI | http://127.0.0.1:8000/docs |
| OpenAPI | http://127.0.0.1:8000/openapi.json |
| Health Endpoint | http://127.0.0.1:8000/health |

These are expected development endpoints.
A fresh installation, database initialization
and full runtime behavior have not been
independently verified.

The frontend requires compatible backend API
and local serving configuration.

---

## 📅 Development Roadmap

| Feature | Status |
|---|---|
| Initial backend architecture | Available |
| Database models | Available |
| REST API router modules | Available |
| Ride, parcel and food booking endpoints | Available |
| Customer authentication components | Available |
| Email verification components | Available |
| Customer frontend | Available |
| Customer dashboard | Available |
| Google Maps integration code | Available |
| Notification modules | Available |
| Payment and wallet functionality validation | Pending |
| Partner frontend | Planned |
| Administrator frontend | Planned |
| Complete frontend-backend integration | In Progress |
| End-to-end testing | Pending |
| Comprehensive security review | Pending |
| Production deployment | Pending |

---

## 📸 Application Screenshots

Application screenshots will be added after
the relevant user interfaces and workflows
have been validated.

---

## 📚 Skills Demonstrated

- Full-Stack Application Development
- REST API Design
- Python Programming
- JavaScript Development
- Relational Database Design
- Object-Relational Mapping
- JWT Authentication
- Email Verification Workflows
- Modular Software Architecture
- Frontend Development
- Third-Party API Integration
- Git Version Control

---

## 🔮 Future Development

- Complete customer workflows.
- Develop partner and administrator interfaces.
- Improve booking lifecycle management.
- Validate location-based functionality.
- Complete payment and wallet testing.
- Add automated application tests.
- Improve security and privacy controls.
- Prepare deployment documentation.
- Conduct performance and integration testing.

---

## 👨‍💻 Author

<div align="center">

### Vechham Sai Yaswin

**Data Science Consultant Intern | AI & ML Graduate**

[![GitHub](https://img.shields.io/badge/GitHub-Saiyaswin-181717?style=for-the-badge&logo=github)](https://github.com/Saiyaswin)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=for-the-badge&logo=linkedin)](https://www.linkedin.com/in/vechhamsaiyaswin/)

*Building practical solutions for real-world challenges.*

© 2026 Vechham Sai Yaswin

</div>
