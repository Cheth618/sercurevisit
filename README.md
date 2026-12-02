
# SecureVisit – Visitor Management System

SecureVisit is a Django-based visitor management system designed to simplify and centralize visitor operations within organizations. It provides a structured platform for managing visitor registrations, monitoring entry and exit activities, maintaining visitor records, and managing access through role-based authentication.

The application is designed around two primary roles: Admin and Receptionist, each with access to specific functionalities based on their responsibilities.

---

## Live Demo

You can explore the deployed SecureVisit application using the following demo credentials.

**Admin Account**

| Field | Credentials |
|---|---|
| Username | `admin` |
| Email | `admin32@gmail.com` |
| Password | `Visit@2026` |

**Live Application:** https://sercurevisit.onrender.com

**Note:** These credentials are provided for demonstration purposes. Please avoid changing account settings, user permissions, or the password while exploring the application.

---

## Features

### 1. Role-Based Authentication
- Secure user authentication and login.
- Separate Admin and Receptionist access.
- Role-based access control and permissions.
- Profile management with profile picture support.
- Password management.

### 2. Visitor Management
- Register and maintain visitor information.
- Create, view, update, and delete visitor records.
- Manage visitor details through a centralized interface.
- Track visitor entry and exit activities.
- Maintain visitor status throughout the visit lifecycle.

### 3. Admin Dashboard
- Dedicated administrative dashboard.
- Visitor analytics and activity insights.
- Access to visitor management and administrative functionalities.
- Activity log monitoring.
- Visitor reports.

### 4. Receptionist Dashboard
- Dedicated receptionist interface.
- Register new visitors.
- Manage visitor records.
- Monitor visitor check-in and check-out activities.
- Access relevant visitor information.

### 5. Data Management
- Database-driven visitor record management.
- Bulk visitor data import through CSV and JSON.
- Structured data storage using Django ORM.
- Database schema management through Django migrations.

### 6. User Interface
- Responsive web interface.
- Interactive navigation and dashboard components.
- Organized visitor management pages.
- Dedicated interfaces for different user roles.

---

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML5, CSS3, JavaScript |
| Database | SQLite (Local), PostgreSQL (Production) |
| ORM | Django ORM |
| Authentication | Django Authentication |
| Version Control | Git, GitHub |
| Deployment | Render |
| Database Hosting | Neon PostgreSQL |

---

## Project Structure

```text
SecureVisit/
│
├── accounts/
│   ├── migrations/
│   ├── management/
│   ├── templates/
│   ├── access.py
│   ├── decorators.py
│   ├── forms.py
│   ├── middleware.py
│   ├── models.py
│   ├── signals.py
│   ├── urls.py
│   └── views.py
│
├── config/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── visitors/
│   ├── migrations/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
│
├── static/
│   ├── css/
│   └── js/
│
├── templates/
│   ├── accounts/
│   ├── visitors/
│   ├── partials/
│   ├── base.html
│   └── home.html
│
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

---

## Installation and Setup

Follow these steps to run SecureVisit locally.

### Prerequisites

- Python 3.10 or above
- Git
- pip (Python package manager)

### 1. Clone the Repository

```bash
git clone https://github.com/Cheth618/sercurevisit.git
```

Navigate to the project directory:

```bash
cd sercurevisit
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

### 3. Activate the Virtual Environment

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

For Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply Database Migrations

```bash
python manage.py migrate
```

### 6. Create an Administrator Account

```bash
python manage.py createsuperuser
```

Follow the prompts to create your administrator credentials.

### 7. Start the Development Server

```bash
python manage.py runserver
```

Open your browser and visit:

http://127.0.0.1:8000/

---

## Database

SecureVisit uses SQLite as its local development database and PostgreSQL for production deployment.

Django ORM is used for database operations and application data management.

Database migrations are maintained within the respective Django applications to manage schema changes and maintain database consistency.

The database stores application data related to user profiles, visitor information, and visitor management operations.

---

## Application Roles

| Role | Responsibilities |
|---|---|
| Admin | Administrative access, visitor analytics, reports, user management and activity monitoring |
| Receptionist | Visitor registration, visitor record management and check-in/check-out operations |

---

## Deployment

SecureVisit is deployed using Render, with Neon PostgreSQL as its production database.

The production environment uses environment variables to manage sensitive configuration values, including database credentials and administrator account details.

The application is configured to deploy automatically when changes are pushed to the connected GitHub repository.

---

## Project Information

**Project Name:** SecureVisit

**Project Type:** Full-Stack Web Application

**Domain:** Visitor Management System

**Developed By:** Chethan N.

**Institution:** Christ University, Bengaluru

**Program:** M.Sc. Data Science

---

## Repository

GitHub: https://github.com/Cheth618/sercurevisit

---

Developed as an academic project to demonstrate full-stack web development, database management, authentication, role-based access control, and CRUD operations using Django.
