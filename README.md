# AI Fraud Detection in Banking Transactions

AI FraudShield is a production-quality financial security audit portal designed as a Final Year Project. It includes a decoupled REST API backend built in Python Flask, an AI Random Forest classification model, a relational database layer (supporting MySQL and local SQLite), and a responsive Bootstrap 5 glassmorphism dashboard frontend.

---

## 📂 Project Structure

```
/fraud
  ├── backend/
  │    ├── ai/
  │    │    ├── train_model.py        # Generates synthetic data, trains RF, saves models
  │    │    ├── fraud_model.pkl       # Serialized Random Forest Classifier (auto-generated)
  │    │    └── scaler.pkl            # Serialized Standard Scaler (auto-generated)
  │    ├── models.py                  # SQLAlchemy Database Models (Users, Transactions, Alerts)
  │    ├── auth.py                    # JWT stateless authorization middleware & decorators
  │    ├── email_alert.py             # Brevo SMTP wrapper for security warning alerts
  │    ├── app.py                     # Main Flask REST API & dynamic endpoints
  │    ├── config.py                  # Configurations (DB connection URI, JWT secrets, SMTP)
  │    ├── requirements.txt           # Backend python dependencies list
  │    ├── schema.sql                 # MySQL schema script
  │    ├── test_app.py                # Isolated unittest suite
  │    └── Procfile                   # Process config for Render cloud deployment
  ├── frontend/
  │    ├── css/
  │    │    └── style.css             # Glassmorphic UI styling (dark/light theme support)
  │    ├── js/
  │    │    ├── auth.js               # Global auth checker, localStorage JWT, theme toggle
  │    │    ├── user.js               # Client transaction submission & alerts handlers
  │    │    └── admin.js              # Administrative statistics summaries & Chart.js drivers
  │    ├── index.html                 # Core marketing / presentation landing page
  │    ├── login.html                 # Auth login screen
  │    ├── register.html              # User registration panel
  │    ├── user_dashboard.html        # Client wallet & transactions panel
  │    ├── admin_dashboard.html       # Auditor statistics & review control room
  │    └── vercel.json                # Vercel static routing configuration
  └── README.md                       # Setup and documentation (This file)
```

---

## ⚡ Quick Start (Local Setup)

The application features a **zero-config local SQLite fallback**. If no MySQL server is running, starting the Flask backend will automatically generate an active local file database (`instance/fraud_detection.db` or `backend/fraud_detection.db`) and seed default admin/client accounts, making the system run out-of-the-box.

### 1. Pre-requisites
Ensure Python 3.9+ is installed.

### 2. Install Dependencies
Open a terminal in the root directory and install requirements:
```bash
pip install -r backend/requirements.txt
```

### 3. Train the AI Model
Train the Random Forest Classifier on synthetic transaction histories to create the serialized model binaries:
```bash
python backend/ai/train_model.py
```
*Note: This will output performance reports including Precision, Recall, and ROC-AUC scores.*

### 4. Launch the Backend Server
Start the Flask application on port 5000:
```bash
python backend/app.py
```
*The terminal will confirm if it is running in development mode and initialized the database.*

### 5. Launch the Frontend
Because the frontend consists of static files (HTML, CSS, JS), you can:
- Open `frontend/index.html` directly in any browser, or
- Serve it using a lightweight local server (e.g. `npx serve frontend` or VS Code Live Server).

---

## 🔐 Seed Credentials

The database automatically seeds standard test profiles on initial creation:

| Account Role | Username | Email | Password | Initial Balance |
| :--- | :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin@fraudshield.com` | `adminpassword` | $1,000,000.00 |
| **Demo Client 1** | `johndoe` | `john.doe@gmail.com` | `password123` | $5,000.00 |
| **Demo Client 2** | `janedoe` | `jane.doe@gmail.com` | `password123` | $2,500.00 |

---

## 🛢️ MySQL Production Database Configuration

To transition from SQLite to MySQL:
1. Create a MySQL database named `fraud_detection`.
2. Execute/Import `backend/schema.sql` into the database.
3. Configure the environment variable:
   ```bash
   # Windows PowerShell
   $env:DATABASE_URL="mysql://username:password@localhost:3306/fraud_detection"
   
   # Linux/macOS
   export DATABASE_URL="mysql://username:password@localhost:3306/fraud_detection"
   ```
4. Restart the Flask app. It will detect the connection string and load data from MySQL.

---

## 📡 API Endpoints Log

All API routes receive and return `application/json` data payloads. JWT-protected routes require authorization headers in format `Authorization: Bearer <JWT_TOKEN>`.

### Authentication
- `POST /api/auth/register` : Add new customer profile.
- `POST /api/auth/login` : Authenticate credentials. Returns access token, user metadata.

### Client Dashboard
- `GET /api/user/profile` : Fetch profile configurations (Full name, phone, billing address).
- `POST /api/user/profile` : Update configuration values.
- `GET /api/user/dashboard` : Fetch account balances, transaction records, and security alerts.
- `POST /api/user/transaction` : Post a transfer/deposit/withdrawal. Evaluates transaction parameters against the AI model and triggers alerts.

### Auditor Dashboard (Admin Roles Only)
- `GET /api/admin/dashboard` : Fetch aggregations (volume, fraud rates) and chart payloads.
- `GET /api/admin/transactions` : Fetch transaction log with optional `filter=fraud` filter.
- `PUT /api/admin/users/<id>/status` : Toggle user access (`status: "blocked"` or `"active"`).
- `DELETE /api/admin/users/<id>` : Delete user profile and clear associated ledgers.
- `PUT /api/admin/alerts/<id>/status` : Update security alerts state (`status: "resolved"` or `"dismissed"`).

---

## 🧪 Verification & Unit Testing

To verify structural integrity and run Flask backend unit tests, execute:
```bash
python -m unittest backend/test_app.py
```
This isolates tests using an in-memory SQLite database, checking login behaviors and ensuring AI classifications trigger alerts correctly.

---

## 🚀 Cloud Deployment Instructions

### Backend (Render)
1. Register on [Render](https://render.com).
2. Create a new **Web Service** and link your Git repository.
3. Configure settings:
   - **Environment**: `Python`
   - **Build Command**: `pip install -r backend/requirements.txt && python backend/ai/train_model.py`
   - **Start Command**: `gunicorn backend.app:app` (ensure `gunicorn` is added to requirements.txt, or use `python backend/app.py`).
4. Under Environment Variables, add:
   - `DATABASE_URL` (your cloud MySQL/PostgreSQL URL).
   - `JWT_SECRET_KEY` (a random secure key).
   - `SMTP_USER` and `SMTP_PASSWORD` (Brevo login to send real security alert emails).

### Frontend (Vercel)
1. Register on [Vercel](https://vercel.com).
2. Create a new project and import your repository.
3. Configure the root directory target to `frontend/`.
4. Deploy. Vercel automatically reads `frontend/vercel.json` and hosts static assets.
5. In `frontend/js/auth.js`, update `API_URL` to point to your Render Web Service URL.
