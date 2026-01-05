# Achareh Service Backend API

This project is a Django-based REST API for a service marketplace platform (similar to Achareh). It facilitates interactions between **Customers** (who post ads for work) and **Contractors** (who perform the work), supported by **Admins** and **Support Agents**.

## 🚀 Project Overview

The system is built to handle complex state workflows, role-based access control (RBAC), and data aggregation for filtering.

### Key Features
* **Role-Based Authentication:** Distinct roles for Customer, Contractor, Support, and Admin.
* **Ad Lifecycle Management:** Complete state machine implementation: `Open` → `Assigned` → `Waiting Confirmation` → `Done` (or `Cancelled`).
* **Bidding System:** Contractors apply for jobs, and Customers select the winner.
* **Review System:** Customers can rate Contractors (1-5 stars) only after a job is verified as complete.
* **Advanced Filtering:** Filter Contractors by *Minimum Average Rating* or *Strict Minimum Score*, sorted by popularity.
* **Support Ticketing:** Internal ticketing system for user issues.
* **Swagger Documentation:** Fully interactive API documentation using `drf-spectacular`.

### 🛠 Tech Stack
* **Framework:** Django 5.x / 6.x
* **API:** Django REST Framework (DRF)
* **Authentication:** JWT (JSON Web Tokens) via `rest_framework_simplejwt`
* **Database:** SQLite (Development default)
* **Documentation:** Swagger / OpenAPI 3.0

---

## 🏗 Implementation Details

### 1. Database Modeling
* **Users:** A Custom User model replaces the default Django user to include `phone_number` and a `role` field.
* **Ads:** Uses a status field to track the job lifecycle.
* **AdApplication:** A specific model to handle the Many-to-One relationship of multiple contractors applying for a single ad.
* **Comments:** Linked to the Contractor (receiver), Author (writer), and the specific Ad to ensure verified reviews.

### 2. Permissions & Security
* **Registration:** All users register as `Customer` by default to prevent privilege escalation attacks.
* **Role Promotion:** Only Admins can promote users to Staff roles. Support agents can promote users to Contractors.
* **Row-Level Security:**
    * Contractors only see "Open" ads or ads assigned to them.
    * Customers only see their own ads.
    * Support/Admins have global visibility.

### 3. Logic & Aggregation
* **Filtering:** We use Django's `annotate`, `Avg`, `Count`, and `Min` to calculate contractor statistics on the fly within the database query, allowing for high-performance filtering without looping through Python objects.

---

## ⚡ Setup & Installation

1.  **Clone the repository & enter directory.**
2.  **Install dependencies:**
    ```bash
    pip install django djangorestframework drf-spectacular djangorestframework-simplejwt
    ```
3.  **Run Migrations:**
    ```bash
    python manage.py makemigrations
    python manage.py migrate
    ```
4.  **Create Superuser (Admin):**
    * *Note: This user will have ID = 1.*
    ```bash
    python manage.py createsuperuser
    # Set username: admin, email: admin@test.com, password: password123
    ```
    * **Important:** Login to the Django Admin panel (`/admin`) and change this user's Role to **Admin** manually if needed (depending on your manager logic).
5.  **Run Server:**
    ```bash
    python manage.py runserver
    ```
6.  **Access Swagger UI:**
    Open your browser to: `http://127.0.0.1:8000/api/schema/swagger-ui/`

---

## 🧪 Testing Playbook (Swagger Guide)

Follow these steps strictly to verify all functionality.

**Assumed User IDs:**
* **ID 1:** Superuser (Admin)
* **ID 2:** Alice (Customer)
* **ID 3:** Bob (Contractor)
* **ID 4:** Sarah (Support)

### Step 1: Initialize Actors (Auth & Roles)

1.  **Register Alice (Customer):**
    * `POST /api/register/`
    * Body: `{"username": "alice", "password": "123", "email": "alice@test.com", "phone_number": "09120000002"}`
2.  **Register Bob (Future Contractor):**
    * `POST /api/register/`
    * Body: `{"username": "bob", "password": "123", "email": "bob@test.com", "phone_number": "09120000003"}`
3.  **Register Sarah (Future Support):**
    * `POST /api/register/`
    * Body: `{"username": "sarah", "password": "123", "email": "sarah@test.com", "phone_number": "09120000004"}`
4.  **Promote Roles (As Admin):**
    * **Login as Admin:** `POST /api/login/` (User: admin, Pass: password123). Copy the `access` token.
    * **Authorize:** Click the green button, type `Bearer <YOUR_TOKEN>`, click Authorize.
    * **Promote Bob:** `POST /api/users/3/promote/` -> Body: `{"new_role": "contractor"}`
    * **Promote Sarah:** `POST /api/users/4/promote/` -> Body: `{"new_role": "support"}`

### Step 2: The Ad Lifecycle (Alice & Bob)

1.  **Alice Creates an Ad:**
    * **Login as Alice:** `POST /api/login/` (User: alice, Pass: 123). **Update Authorize Token.**
    * `POST /api/ads/`
    * Body: `{"title": "Fix my Sink", "description": "Leaking pipe", "category": "Plumbing"}`
    * *Result:* Ad created with `ID 1` and `status: "open"`.
2.  **Bob Applies for the Job:**
    * **Login as Bob:** `POST /api/login/` (User: bob, Pass: 123). **Update Authorize Token.**
    * `POST /api/ads/1/apply/`
    * *Result:* Application successful.
3.  **Alice Selects Bob:**
    * **Login as Alice.** Update Token.
    * `POST /api/ads/1/select/`
    * Body: `{"contractor_id": 3}`
    * *Result:* Ad status changes to `"assigned"`.
4.  **Bob Finishes the Job:**
    * **Login as Bob.** Update Token.
    * `POST /api/ads/1/complete/`
    * *Result:* Ad status changes to `"waiting_confirmation"`.
5.  **Alice Verifies the Job:**
    * **Login as Alice.** Update Token.
    * `POST /api/ads/1/verify/`
    * *Result:* Ad status changes to `"done"`.

### Step 3: Reviews & Ratings

1.  **Alice Reviews Bob:**
    * **Still logged in as Alice.**
    * `POST /api/ads/1/review/`
    * Body: `{"score": 5, "text": "Bob was super fast and clean!"}`
    * *Result:* Review saved.

### Step 4: Profiles & Filtering

1.  **Check Bob's Profile:**
    * `GET /api/users/3/profile/`
    * *Result:* You should see `stats: { "total_jobs_done": 1, "average_rating": 5.0 }` and Alice's review.
2.  **Filter Contractors:**
    * `GET /api/contractors/`
    * Click "Try it out".
    * `min_avg`: 4
    * *Result:* Bob appears in the list.
    * `min_avg`: 6
    * *Result:* Bob disappears (Empty list).

### Step 5: Support System (Bob & Sarah)

1.  **Bob Complains:**
    * **Login as Bob.** Update Token.
    * `POST /api/tickets/`
    * Body: `{"title": "Payment delay", "message": "When do I get paid?"}`
    * *Result:* Ticket created (ID 1).
2.  **Sarah Responds:**
    * **Login as Sarah.** Update Token.
    * `GET /api/tickets/` (She sees the ticket).
    * `POST /api/tickets/1/reply/`
    * Body: `{"response": "Payment is processed on Fridays."}`
    * *Result:* Ticket updated with response.
