# 🛡️ Skin Scope API

> 🔌 REST backend for AI-assisted skin image analysis, user accounts, and diagnosis history.

---

## 💡 Project idea and aim

This project is a **Django REST API** that powers a mobile skin-health companion. It lets users **register and authenticate**, **upload skin photos** for **automated analysis** using computer-vision models, and **store and retrieve** diagnosis reports with optional ratings. The aim is to provide a **structured, language-aware** pipeline (Arabic / English reporting) while keeping **clinical decisions** with qualified professionals—see [Disclaimer](#disclaimer).

---

## ✨ Features

| Area | What you get |
|------|----------------|
| 🔐 **Auth & profile** | Registration, login (token-based), profile edits, profile image upload |
| 🔬 **Image diagnosis** | Uploads, ML inference, status, localized report text, detections (labels, confidence, boxes), processed image URLs |
| 📜 **History & ratings** | List past uploads, delete entries, rate reports |
| 🖼️ **Admin & media** | Django admin; media for uploads & processed output (dev/prod configurable) |
| 📦 **API responses** | Consistent JSON envelopes (`success` / error codes via shared utilities) |

---

## 🧰 Tech stack

| Layer | Technology |
|--------|------------|
| 🐍 Framework | **Django 4.2**, **Django REST Framework 3.15** |
| 🗄️ Database | **MySQL** (`mysqlclient`) |
| 🖼️ Images | **Pillow** |
| 🤖 ML / CV | **Ultralytics YOLO** (segmentation), **OpenCV**, **NumPy**; **TensorFlow** (in dependencies; see model notes) |
| 📝 Text (RTL) | `arabic-reshaper`, `python-bidi` (report rendering) |
| 🌐 Server (prod) | **WSGI** (e.g. Gunicorn/uWSGI) + reverse proxy (e.g. **Nginx**) |

---

## 🏗️ Architecture

- 🧩 **Modular Django apps:** `users` (auth & profile), `diagnose` (inference & images), `diagnose_reports` (reports & history), `core` (settings & URLs), `utils` (serializers, responses, constants).
- 🔗 **Request flow:** Clients send **JSON + multipart** to `/auth/` and `/diagnose/`. Protected routes use **Bearer** tokens (`BearerTokenAuthentication`).
- 🧠 **Inference:** `diagnose.processing` loads **two YOLO-seg checkpoints**, merges with class-aware **NMS**, outputs annotated images + bilingual report text.
- 📁 **Media:** Files under `MEDIA_ROOT`; public URLs built from the current request host where appropriate.

---

## 📂 Project structure

```
skin_check_django/
└── skin_check/
    ├── manage.py
    ├── core/                 # ⚙️ Settings, root URLs, WSGI
    ├── users/                # 👤 Auth, profile, token auth
    ├── diagnose/             # 🔬 ML pipeline, process_image, processing.py
    ├── diagnose_reports/     # 📋 Report models & serializers
    ├── utils/                # 🛠️ Request/response helpers, media URL helpers
    ├── aiModel/              # 🤖 YOLO weights (e.g. best_Y11.pt, best_Y8.pt)
    ├── ai_models/            # 📎 Extra ML assets / notes
    └── media/                # 📷 Runtime uploads (configure in production)
```

> 💡 *Weight paths follow `aiModel/` as in `diagnose/processing.py`; keep large `.pt` files out of Git if needed.*

---

## ⚙️ Installation, setup, and deployment

### 📋 Prerequisites

- 🐍 Python **3.10+**
- 🗄️ **MySQL** server
- 🔧 **Git** (optional)
- For production: a process manager or **systemd**, **Nginx** (or similar), **TLS** certificates

---

### 💻 Local development — first-time checklist

Follow these steps **in order** the first time you run the project on a machine.

| Step | What to do |
|------|------------|
| 1 | **Clone** the repo and go to the Django project directory: `cd skin_check_django/skin_check` |
| 2 | **Create and activate a virtual environment**, then install dependencies: `pip install -r ../requirements.txt` |
| 3 | **Create an empty MySQL database** (e.g. `skin_check_db`) and a dedicated DB user with privileges on it |
| 4 | **Configure the database** in `core/settings.py` (`DATABASES` → `NAME`, `USER`, `PASSWORD`, `HOST`, `PORT`) |
| 5 | **Custom user model:** ensure `AUTH_USER_MODEL = 'users.CustomUser'` is set in `core/settings.py` (required for migrations and admin to use `CustomUser`) |
| 6 | **Hosts for local dev:** add your machine’s LAN IP or hostname to `ALLOWED_HOSTS` in `core/settings.py` if you access the API from a phone or another PC |
| 7 | **Environment variables (local):** set `DEBUG=True` so Django runs in development mode (`DEBUG` defaults to off if unset—see `core/settings.py`). Optionally set `SECRET_KEY` for a non-default secret |
| 8 | **Apply migrations:** `python manage.py migrate` |
| 9 | **Django admin user (see next section):** only if you will use `/admin/` |
| 10 | **ML weights:** place checkpoints under `aiModel/` as expected by `diagnose/processing.py` |
| 11 | **Run:** `python manage.py runserver 0.0.0.0:8000` |

Optional sanity checks:

```bash
python manage.py check
```

---

### 👑 Django admin and `createsuperuser`

- **REST API clients** (e.g. the mobile app) use **registration and token login** — you do **not** need an admin user to try the API.
- You **do** need a **superuser** if you want to open **`/admin/`** and manage data in the Django admin **before** that is useful.

**When to run it:** after **`migrate`** succeeds, and **before** you rely on logging into `/admin/` (any time before first admin login is fine; it does not have to run before `runserver` if you only test the API).

**Command:**

```bash
cd skin_check_django/skin_check
python manage.py createsuperuser
```

**What you will be asked for (custom user `users.CustomUser`):**

- **Email** — used as the username (`USERNAME_FIELD`).
- **Name** — required by `REQUIRED_FIELDS`.
- **Password** (twice).

The model also has a required **`age`** field. If the interactive command **fails** because `age` is missing, create an admin user in a Django shell (adjust values):

```bash
python manage.py shell
```

```python
from users.models import CustomUser
u = CustomUser.objects.create(
    email="admin@example.com",
    name="Admin",
    age=25,
    is_staff=True,
    is_superuser=True,
)
u.set_password("your-secure-password")
u.save()
```

Then log in at `http://127.0.0.1:8000/admin/` (or your dev host).

---

### 🔐 Environment variables (`core/settings.py`)

These are read from the environment where supported:

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | Cryptographic secret; **set a strong value in production** (never commit real secrets). |
| `DEBUG` | `true` / `1` / `yes` → development mode; omit or `false` for production. |
| `LOG_LEVEL` | e.g. `DEBUG`, `INFO`, `WARNING` (default `INFO`). |
| `LOG_FILE` | If set, logs are also appended to this file path. |

Database credentials are currently defined in **`DATABASES`** inside `core/settings.py`. For production, prefer moving them to environment variables or a secrets manager and loading them in settings (not implemented in the repo by default).

---

### 🌍 Production deployment — detailed steps

Use this as a runbook; adapt hostnames, paths, and ports to your server.

#### 1. Server preparation

- Install **Python 3.10+**, **MySQL**, and (recommended) **Nginx**.
- Open firewall ports only as needed (e.g. **80**, **443**; not **8000** to the public if Gunicorn is bound to localhost).

#### 2. Application user and directories

- Deploy under a dedicated user (e.g. `/srv/skin_check/` or `/home/deploy/skin_check_django/`).
- Ensure the process can **read** the code and **write** to **`MEDIA_ROOT`** (e.g. `skin_check/media/`) for uploads.

#### 3. Code and virtual environment

```bash
cd /path/to/skin_check_django/skin_check
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows
pip install -r ../requirements.txt
```

Install a production WSGI server, e.g.:

```bash
pip install gunicorn
```

#### 4. Configuration before going live

- Set **`DEBUG=False`** (or unset `DEBUG`) in the environment.
- Set a strong **`SECRET_KEY`** in the environment.
- Edit **`ALLOWED_HOSTS`** in `core/settings.py` to include your **public domain** (and internal host if needed). Do not rely on wildcard IPs for production.
- Set **MySQL** `NAME`, `USER`, `PASSWORD`, `HOST` in `DATABASES` in `core/settings.py` (or extend settings to load from env).
- Ensure **`AUTH_USER_MODEL = 'users.CustomUser'`** if not already set.

#### 5. Database and static files

```bash
python manage.py migrate
```

If you serve the Django admin or collect static assets in production, set **`STATIC_ROOT`** in `settings.py` (e.g. `BASE_DIR / 'staticfiles'`), then:

```bash
python manage.py collectstatic --noinput
```

Configure Nginx (or your CDN) to serve **`STATIC_ROOT`** at `STATIC_URL` if you use collected static files.

#### 6. Create an admin user (optional)

Same workflow as in **Django admin and `createsuperuser`** above: run **`createsuperuser`** or the shell snippet **on the server** after migrations.

#### 7. Run Django checks (recommended)

```bash
python manage.py check --deploy
```

Fix any issues reported (security, HTTPS, etc.).

#### 8. Gunicorn (example)

From `skin_check/` (with venv activated), binding to localhost behind Nginx:

```bash
gunicorn core.wsgi:application --bind 127.0.0.1:8000 --workers 3
```

Use **systemd**, **supervisor**, or similar to restart Gunicorn on boot and on failure.

#### 9. Nginx (example outline)

- **`proxy_pass`** HTTP(S) to `http://127.0.0.1:8000`.
- Terminate **TLS** at Nginx (Let’s Encrypt or your certificates).
- Set **`client_max_body_size`** high enough for image uploads (e.g. **10m** or more).
- Optionally serve **`/media/`** directly with `alias` to your `MEDIA_ROOT` for better performance; otherwise `core/urls.py` serves media via Django when `DEBUG` is **False** (ensure `MEDIA_ROOT` exists and permissions are correct).

#### 10. Media and security

- **`MEDIA_ROOT`** must exist and be writable by the Gunicorn user.
- Restrict **CORS** and network access if the API is not fully public.
- Prefer **HTTPS** only in production.

#### 11. Logging

- Tune **`LOG_LEVEL`** and optional **`LOG_FILE`** via environment variables.

---

## 🤖 AI model details

- 🎯 **Primary path:** Two **Ultralytics YOLO segmentation** checkpoints:
  - `best_Y11.pt`
  - `best_Y8.pt`  
  📁 Under `skin_check/aiModel/` (see `diagnose/processing.py`).
- 📐 **Behavior:** Input **`imgsz = 640`**, merged **NMS**, optional **single best** detection. Outputs: **labels**, **confidence**, **boxes**, optional **masks**; annotated files in processed uploads.
- 🌐 **Classes:** Many skin conditions with **EN** labels + **AR** strings when `language_id` is Arabic.
- 📌 **TensorFlow** in `requirements.txt` may be legacy vs. current YOLO path—trim deps in production if unused.

---

## 📡 API documentation

🔗 **Base:** `http(s)://<host>:<port>/`

### 🔐 Auth (`/auth/`)

| Method | Path | 🔑 Auth | Description |
|--------|------|---------|-------------|
| POST | `/auth/register` | ❌ | Register |
| POST | `/auth/checkLogin` | ❌ | Login → token |
| POST | `/auth/editUserData` | ✅ | Update profile |
| POST | `/auth/uploadProfileImage` | ✅ | Profile image |

### 🔬 Diagnose (`/diagnose/`)

| Method | Path | 🔑 Auth | Description |
|--------|------|---------|-------------|
| POST | `/diagnose/processImage` | ✅ | Image + `languageID` → diagnosis |
| POST | `/diagnose/getUploadsHistoryList` | ✅ | History list |
| POST | `/diagnose/deleteHistoryItem` | ✅ | Delete by id |
| POST | `/diagnose/setReportRating` | ✅ | Rate a report |

🔑 **Auth header:** `Authorization: Bearer <token>` (see `users.authentication.BearerTokenAuthentication`).

📎 **Bodies:** JSON + multipart where needed (`processImage`: field `image`, e.g. `languageID`). See `diagnose.views` for exact fields.

🖼️ **Media:** Images under **`/media/`** (`MEDIA_URL` / `MEDIA_ROOT`).

---

## Disclaimer

⚠️ This software is for **informational and educational purposes** only. It does **not** provide medical advice, diagnosis, or treatment. Automated results may be **inaccurate or incomplete**. Always consult a **qualified dermatologist or healthcare provider** for concerns about your skin. The authors and contributors are **not liable** for decisions made based on API or model output.

---

*📄 README for the Skin Scope API — adjust hosts, paths, and commands to match your environment.*
