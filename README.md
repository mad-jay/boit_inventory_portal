# BOIT Inventory Portal

A web-based Inventory Management System developed for BOIT to manage company equipment, track asset assignments, monitor warranty information, and generate inventory reports.

## Project Overview

The BOIT Inventory Portal provides a centralized platform for managing company assets and equipment. It allows authorized users to register equipment, maintain employee records, manage equipment assignments and returns, monitor asset conditions, and generate reports.

The system is developed using Python Django with MySQL as its database.

## Key Features

### 1. Dashboard
- Overview of total registered assets.
- Summary of available, assigned, maintenance, and retired equipment.
- Warranty expiration monitoring.
- Asset category statistics.
- Recent equipment assignment activities.

### 2. Inventory Management
- Register new equipment.
- View and update equipment information.
- Manage asset categories.
- Track asset tags, brand, model, serial numbers, and locations.
- Record purchase and warranty information.
- Search and filter equipment.
- Manage asset statuses:
  - Available
  - Assigned
  - Maintenance
  - Lost
  - Retired
- Record reasons for asset status changes.

### 3. Employee Management
- Register and manage employee information.
- View employee details.
- Track equipment assigned to employees.
- View assignment history.
- Activate or deactivate employee records.

### 4. Equipment Assignment & Return
- Assign available equipment to employees.
- Track assignment dates.
- Record equipment returns.
- Prevent duplicate active assignments.
- Automatically update equipment status when assigned or returned.

### 5. Reports & Analytics
- View inventory summaries.
- Monitor equipment by status and category.
- Track employee equipment assignments.
- Monitor active, expiring, and expired warranties.
- Export inventory reports to Microsoft Excel.

### 6. User Authentication & Access Control

The system supports role-based access control with three user roles:

| Role | Description |
|---|---|
| ADMIN | Manage inventory, employees, assignments, reports, and administrative functions. |
| IT_STAFF | Manage equipment, employees, and equipment assignments. |
| VIEWER | Access information without management permissions. |

Django Administration is also available to authorized staff accounts.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Django 5.2 | Web application framework |
| MySQL | Relational database |
| HTML5 | Web page structure |
| CSS3 | Styling |
| Bootstrap 5.3.3 | Responsive user interface |
| Bootstrap Icons | Interface icons |
| JavaScript | Frontend interactions |
| OpenPyXL | Excel report generation |

## Project Structure

```text
boit_inventory_portal/
│
├── apps/
│   ├── accounts/       # Authentication and user roles
│   ├── assignments/    # Equipment assignment and return
│   ├── dashboard/      # Dashboard overview
│   ├── employees/      # Employee management
│   ├── inventory/      # Asset and category management
│   └── reports/        # Reports and Excel exports
│
├── config/             # Django project configuration
│
├── templates/
│   ├── accounts/
│   ├── assignments/
│   ├── dashboard/
│   ├── employees/
│   ├── inventory/
│   └── reports/
│
├── manage.py
└── README.md
```

## Installation & Setup

### Prerequisites

Ensure the following software is installed:

- Python 3.13 or compatible version
- MySQL Server
- MySQL client or MySQL Workbench
- Git (optional)

### 1. Clone the Repository

```bash
git clone <repository-url>
cd boit_inventory_portal
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install django mysqlclient openpyxl
```

Install any additional dependencies required by the project.

### 4. Configure MySQL Database

Create a MySQL database for the project.

Example:

```sql
CREATE DATABASE boit_inventory;
```

Update the database configuration in `config/settings.py` with your MySQL credentials.

### 5. Apply Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a Superuser

```bash
python manage.py createsuperuser
```

### 7. Run the Development Server

```bash
python manage.py runserver
```

Access the application:

- **Inventory Portal:** http://127.0.0.1:8000/
- **Django Administration:** http://127.0.0.1:8000/admin/

## Asset Status Workflow

| Status | Description |
|---|---|
| AVAILABLE | Equipment is available for assignment. |
| ASSIGNED | Equipment is currently assigned to an employee. |
| MAINTENANCE | Equipment requires maintenance or repair. |
| LOST | Equipment has been reported missing. |
| RETIRED | Equipment is no longer in service. |

Equipment status is updated according to the inventory and assignment management workflows.

## Security & Data Management

- User authentication and role-based access control.
- Restricted access to administrative functions.
- Form validation for equipment and employee information.
- Database transactions for critical assignment operations.
- Protection against duplicate active equipment assignments.
- Audit information recorded for asset status changes.

## Project Purpose

This project was developed to improve BOIT's equipment tracking and inventory management processes by providing a centralized, structured, and accessible system for managing company assets.

---

**BOIT Inventory Portal**  
*Inventory Management System*  
Developed using Python Django and MySQL.