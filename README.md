# UniMart — Christ University Student Marketplace

UniMart is a full-stack campus marketplace built exclusively for students and faculty at Christ (Deemed to be University). It enables students to buy, rent, and exchange textbooks, calculators, lab coats, and other college essentials directly on campus.

---

## 🌟 Core Features

* **🛍️ Buy Hub**: Direct peer-to-peer purchasing of pre-owned books, electronics, and study essentials.
* **⏱️ Rental Hub**: Short-term rentals for lab coats, calculators, and equipment priced per hour, day, week, or semester.
* **🔄 Exchange Hub**: Cashless barter platform to trade last term's resources for current semester needs.
* **⚡ Instant Live Search**: Asynchronous auto-suggestions powered by the native JavaScript Fetch API without page reloads.
* **🛡️ Campus Safety**: Designed for safe, verified handovers at recognized campus spots (Central Block, Library foyer).
* **👥 Role-Based Access**: Dedicated student dashboards alongside a staff administrative moderation portal.

---

## 🛠️ Tech Stack

* **Frontend**: HTML5, CSS3 (Custom Responsive Lavender Design System), JavaScript (ES6+ Fetch API)
* **Backend**: Python 3.13, Django 5.x
* **Database**: SQLite 3 (`db.sqlite3` with 6 custom application tables)
* **Version Control**: Git & GitHub

---

## 🚀 Quickstart & Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/<your-username>/UniMart_v2.git
cd UniMart_v2
```

### 2. Set up virtual environment (optional)
```bash
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 3. Install requirements
```bash
pip install django pillow
```

### 4. Run database migrations
```bash
python manage.py migrate
```

### 5. Launch the development server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## 🔑 Default Roles & Accounts

* **Student Account**: Register via the signup form using any valid registration number and student email.
* **Staff Admin Portal**: Accessible at `/staff-admin/` for staff/superuser accounts to moderate listings and view transaction metrics.
