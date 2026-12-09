# Smart Agriculture and Crop Market Intelligence System (Group 6)

A modular Python & Flask web + CLI application that helps farmers maintain crop details, monitor agricultural activities, analyze seasonal production and weather/soil data using **NumPy** & **Pandas**, manage inventory using core data structures, extract public agri/market data with **BeautifulSoup**, validate inputs with **Regular Expressions**, generate **Matplotlib** reports, and store records simultaneously in **CSV, JSON, Text, and Binary (Pickle + Struct)** formats.

---

## System Architecture

```text
+-------------------------------------------------------------------+
|  Presentation Layer: Flask Web App (app.py) + CLI Menu (main.py)  |
|  Jinja2 Templates, CSS/JS, REST Summary (/api/summary), Downloads |
+---------------------------------▲---------------------------------+
                                  |
+---------------------------------┴---------------------------------+
|  Report Layer (reports/): Crop-wise, Season-wise, Market-wise     |
|  Reports & Matplotlib PNG Charts                                  |
+---------------------------------▲---------------------------------+
                                  |
+---------------------------------┴---------------------------------+
|  Analysis Layer (analysis/): NumPy & Pandas                       |
|  Yield/ha, GroupBy, Soil NPK/pH, Climate Correlation, Price Spread|
+---------------------------------▲---------------------------------+
                                  |
+---------------------------------┴---------------------------------+
|  Core Models & Data Structures (models/):                         |
|  Farmer, LandParcel, Crop, CultivationRecord, WeatherSoil, Market |
|  CropInventoryManager -> dict, set, list (LIFO Stack), deque(FIFO)|
+---------------------------------▲---------------------------------+
                                  |
+---------------------------------┴---------------------------------+
|  Validation Layer (validators/): Compiled Regex Patterns          |
|  Farmer ID, Phone, Email, Crop Code, Dates, Prices, Soil pH       |
+---------------------------------▲---------------------------------+
                                  |
+---------------------------------┴---------------------------------+
|  Data Acquisition (scraper/) & Storage Layer (storage/)           |
|  robots.txt + Open-Meteo + BS4 | CSV, JSON, TXT, Pickle & Struct  |
+-------------------------------------------------------------------+
```

---

## Team Work Division (5 Members)

| Member | Role | Owned Modules | Suggested Feature Branches |
| :--- | :--- | :--- | :--- |
| **Member 1** | Team Lead & Core Models | `models/`, `app.py`, `main.py`, `config.py` | `feature/models`, `feature/app-routes` |
| **Member 2** | Validation & Storage | `validators/`, `storage/` | `feature/validators`, `feature/storage` |
| **Member 3** | Analytics Engine | `analysis/` | `feature/analysis` |
| **Member 4** | Web Extraction | `scraper/` | `feature/scraper` |
| **Member 5** | Reports, UI & Render Deploy | `reports/`, `templates/`, `static/`, `render.yaml`, `tests/` | `feature/reports`, `feature/render-deploy` |

See [`CONTRIBUTORS.md`](CONTRIBUTORS.md) for the exact Git branch & Pull Request workflow so every member's commits and reviews show up on GitHub Insights.

---

## Setup in VS Code (For All Team Members)

1. **Clone the repository**
   ```bash
   git clone https://github.com/vishnurvchettiar/Phyton_Mini_Project.git
   cd Phyton_Mini_Project
   ```
2. **Open in VS Code**
   ```bash
   code .
   ```
   Install the recommended extensions prompted by `.vscode/extensions.json` (Python, Pylance, Debugpy, Ruff).
3. **Create a virtual environment & install dependencies**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     pip install -r requirements.txt
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
4. **Run the Project**
   - **Web App (Flask):** Press `F5` and choose **Run Flask Web App (app.py)**, or run:
     ```bash
     python app.py
     ```
     Open `http://127.0.0.1:5000` in your browser.
   - **CLI Menu:** Run `python main.py` in the VS Code terminal.
   - **Unit & Integration Tests:** Run `pytest -v` (or use the VS Code Testing sidebar).

---

## Deploying to Render

This repository is pre-configured with [`render.yaml`](render.yaml), [`Procfile`](Procfile), and `gunicorn`:

1. Push the repository to GitHub.
2. On [Render](https://render.com), click **New + -> Blueprint** (or **New + -> Web Service**) and connect `vishnurvchettiar/Phyton_Mini_Project`.
3. Render automatically detects `render.yaml`, or use:
   - **Build Command:** `pip install --upgrade pip && pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`
   - **Health Check Path:** `/api/summary`
   - **Environment Variables:** `PYTHON_VERSION=3.11.9`, `FLASK_DEBUG=0`, `MPLCONFIGDIR=/tmp/matplotlib`, plus auto-generated `SECRET_KEY` and `ADMIN_PASSWORD`. Render generates a private admin password on first deploy; retrieve it from the service's environment settings to sign in as `admin`.
4. **Private workspaces and dispatch:** Public visitors see the showcase site; client accounts only receive their linked farm records; admin pages and review APIs require an admin session. Client dispatch requests reserve that client’s own unshipped harvest, persist across restarts, and must be approved by an admin before the FIFO shipment can be processed.
   - New client accounts cannot claim an existing farmer ID during self-registration. An admin should verify the client and link an existing profile in **Client-Side Activity → Farm access**; clients can also create a new farm profile from their workspace. Shared crop, weather-observation, and market-rate writes are admin-only. Client CSV/JSON exports are generated from the client-scoped snapshot; full ledger and binary exports are admin-only. Report charts are stored outside the public static directory and served only to the signed-in account that owns them.
   - Market scraping is admin-only and limited to HTTPS on approved hosts (`agmarknet.gov.in`, `data.gov.in`, and `enam.gov.in`, including their `www` hosts). Add another reviewed hostname through the `MARKET_SCRAPER_ALLOWED_HOSTS` Render environment variable as a comma-separated exact-host list. Scraper redirects are disabled. An empty source uses demonstration data, which is labeled in the UI.
5. **Persistent production storage:** Set `MONGODB_URI` to a MongoDB Atlas connection string and `MONGODB_DATABASE=kisankinetic` in Render. On its first connection, the app imports the existing CSV/JSON and user, activity, and dispatch records into MongoDB; subsequent changes are stored there and restored on restart. Render deployment refuses to start without `MONGODB_URI` so it cannot silently return to ephemeral storage. Local development continues to use the files in `data/` when no URI is set.
6. **Password security:** New passwords use Argon2id. Existing Werkzeug scrypt/PBKDF2 hashes remain valid and are upgraded to Argon2id after a successful sign-in. Passwords are never stored recoverably. To enable password reset emails, configure `PUBLIC_BASE_URL`, `SMTP_HOST`, `SMTP_PORT` (usually `587`), `SMTP_FROM`, and (when required) `SMTP_USERNAME` and `SMTP_PASSWORD`. Reset tokens are one-use, expire after 30 minutes, and only their SHA-256 digests are persisted.
7. **Free Plan Notes:**
   - Render's free tier sleeps after ~15 minutes of inactivity (first load takes 30–60s).
   - Free-tier filesystem storage is ephemeral: seed datasets in `data/` load on boot and runtime additions persist until the next redeploy/restart.

---

## Multi-Format Storage Verification

Every create operation automatically synchronizes all 4 formats in `data/`:
- **CSV:** `data/farmers.csv`, `data/lands.csv`, `data/crops.csv`, `data/cultivations.csv`, `data/weather_soil.csv`, `data/market_prices.csv`
- **JSON:** `data/agri_records.json`
- **Plain Text:** `data/agri_summary.txt`
- **Binary:** `data/agri_records.pkl` (Python Pickle) and `data/market_records.bin` (68-byte fixed-width `struct` binary records)
