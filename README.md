# ⚖️ Smart Legal Document Manager

A production-quality backend system built with **Django + Django REST Framework** that helps lawyers manage legal documents with full version history, change tracking, diff comparison, and smart async notifications.

---

## ✨ Features

| Feature | Description |
|---|---|
| 📄 **Document Creation** | Create documents with title + content. First version auto-saved. |
| 🔒 **Version Control** | Old content is NEVER overwritten. Every edit creates a new immutable version. |
| 🔍 **Diff Comparison** | Compare any two versions — see exactly what was added, removed, or modified. |
| 🔔 **Smart Notifications** | Notifications only fire when content changes by more than 5%. Runs in background. |
| ✏️ **Metadata Update** | Update document title without creating a new version. |
| 🗑️ **Flexible Delete** | Delete a single version OR the entire document history. |

---

## 🛠️ Tech Stack

- **Backend** — Django 4.2 + Django REST Framework
- **Database** — SQLite (default, zero config)
- **Diff Engine** — Python built-in `difflib`
- **Async Notifications** — Python `threading` (Celery-ready)
- **Language** — Python 3.10+

---

## 📁 Project Structure

```
smart_legal_manager/
├── config/                  # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── documents/               # Core app
│   ├── models.py            # Document & DocumentVersion models
│   ├── serializers.py       # DRF serializers
│   ├── views.py             # API views
│   ├── admin.py             # Admin panel config
│   ├── permissions.py       # Access control
│   ├── tests.py             # 30+ test cases
│   ├── api/
│   │   └── urls.py          # API URL routes
│   ├── services/
│   │   └── version_service.py  # Business logic
│   └── utils/
│       └── diff_utils.py    # Comparison logic
├── notifications/
│   └── tasks.py             # Async notification system
├── common/
│   ├── constants.py         # Shared constants
│   └── exceptions.py        # Custom exceptions
├── templates/
│   └── dashboard.html       # Professional UI Dashboard
├── manage.py
└── requirements.txt
```

---

## ⚙️ Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/Vishal01z/smart-legal-manager.git
cd smart-legal-manager
```

### 2. Create virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run migrations

```bash
python manage.py makemigrations documents
python manage.py migrate
```

### 5. Create admin user

```bash
python manage.py createsuperuser
```

### 6. Start the server

```bash
python manage.py runserver
```

---

## 🌐 Access Points

| URL | Description |
|---|---|
| `http://127.0.0.1:8000/` | Professional Dashboard UI |
| `http://127.0.0.1:8000/api/documents/` | REST API |
| `http://127.0.0.1:8000/admin/` | Django Admin Panel |

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/documents/` | List all documents |
| `POST` | `/api/documents/` | Create document + first version |
| `GET` | `/api/documents/{id}/` | Get document detail |
| `PUT` | `/api/documents/{id}/` | Add new version |
| `GET` | `/api/documents/{id}/versions/` | List all versions |
| `GET` | `/api/documents/{id}/compare/?v1=1&v2=2` | Compare two versions |
| `PATCH` | `/api/documents/{id}/title/` | Update title only |
| `DELETE` | `/api/documents/{id}/` | Delete entire document |
| `DELETE` | `/api/versions/{id}/` | Delete single version |

---

## 🧪 Testing Each Feature

### ✅ Feature 1 — Create a Document

```bash
POST http://127.0.0.1:8000/api/documents/
Content-Type: application/json

{
  "title": "NDA Agreement - Client A",
  "content": "Clause 1: Confidentiality\nClause 2: Term of Agreement\nClause 3: Obligations",
  "created_by": 1
}
```

**Expected:** `HTTP 201 Created` with `version_count: 1`

---

### ✅ Feature 2 — Add a New Version

```bash
PUT http://127.0.0.1:8000/api/documents/1/
Content-Type: application/json

{
  "content": "Clause 1: Confidentiality\nClause 2: Term of Agreement\nClause 3: Obligations\nClause 4: Penalty for Breach — NEW",
  "created_by": 1
}
```

**Expected:** `HTTP 201 Created` with `version_number: 2`. Old version preserved.

---

### ✅ Feature 3 — Compare Two Versions

```bash
GET http://127.0.0.1:8000/api/documents/1/compare/?v1=1&v2=2
```

**Expected Response:**
```json
{
  "diff": {
    "added": ["Clause 4: Penalty for Breach — NEW"],
    "removed": [],
    "modified": [],
    "summary": {
      "added_count": 1,
      "removed_count": 0,
      "similarity_percent": 88.5
    }
  }
}
```

---

### ✅ Feature 4 — Smart Notification

When content similarity is **below 95%**, a background notification fires automatically:

```
NOTIFICATION: Document 'NDA Agreement' (ID: 1) was updated to version 2 by admin at 10:23 AM.
```

Visible in server terminal logs. User does **not wait** for this — response is instant.

---

### ✅ Feature 5 — Update Title Only

```bash
PATCH http://127.0.0.1:8000/api/documents/1/title/
Content-Type: application/json

{
  "title": "NDA Agreement - Client A (Revised)"
}
```

**Expected:** Title updated. Version count unchanged.

---

### ✅ Feature 6 — Delete Single Version

```bash
DELETE http://127.0.0.1:8000/api/versions/2/
```

---

### ✅ Feature 7 — Delete Entire Document

```bash
DELETE http://127.0.0.1:8000/api/documents/1/
```

---

## 🔬 How the Comparison Logic Works

The comparison engine uses Python's built-in `difflib` — no external dependencies.

**Step 1 — Line Split**
Both versions are split into individual lines using `splitlines()`.

**Step 2 — Differ**
`difflib.Differ().compare()` tags each line:
- `+ ` → Added (only in new version)
- `- ` → Removed (only in old version)
- `  ` → Unchanged (in both)

**Step 3 — Modified Detection**
If a removed line is followed by an added line, `SequenceMatcher.ratio()` checks similarity. If > 30% similar → classified as **Modified** (Before/After pair).

**Step 4 — Smart Notification Threshold**
`SequenceMatcher(None, old, new).ratio()` returns 0.0–1.0. If score < 0.95, background thread fires notification. If >= 0.95, silently skipped.

**Step 5 — Crash Safety**
All DB writes use `transaction.atomic()` + `select_for_update()`. If anything fails mid-write, everything rolls back. No partial data ever saved.

---

## 🧱 Key Design Decisions

| Decision | Reason |
|---|---|
| Content in `DocumentVersion`, not `Document` | Enforces immutability at model level |
| `select_for_update()` on version creation | Prevents duplicate version numbers under concurrent requests |
| Notification in background thread | API response is instant — user never waits |
| Service layer (`version_service.py`) | Keeps views thin, business logic testable |
| Custom exceptions (`common/exceptions.py`) | Typed errors, consistent API responses |

---

## 🧪 Run Tests

```bash
python manage.py test documents -v 2
```

30+ test cases covering models, services, diff utils, and all API endpoints.

---

## 👤 Author

**Vishal Kumar**
Built for Smart Legal Document Manager — Company Shortlist Assignment
