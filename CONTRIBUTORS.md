# Group 6 Collaboration & GitHub Contribution Guide

To ensure **all 5 members' contributions are visible on GitHub** (`Insights -> Contributors`, Pull Requests, and commit history), follow this workflow.

## 1. Repository Setup (Team Lead)
1. Add all 5 teammates under **GitHub Repo -> Settings -> Collaborators**.
2. Enable branch protection on `main`: **Settings -> Branches -> Add rule -> Require a pull request before merging (1 approval)**.

## 2. One-Time Git Identity Setup (Every Member)
Run this on your own laptop using the **exact email linked to your GitHub account**:

```bash
git config --global user.name "Your Full Name"
git config --global user.email "your-github-email@example.com"
```

## 3. Daily Feature Branch Workflow
Never push directly to `main`. Each member works on their assigned module branch:

```bash
git checkout main
git pull origin main
git checkout -b feature/<your-module>

# Make small, focused commits as you enhance or test your module
git add <files>
git commit -m "Describe your change clearly"
git push -u origin feature/<your-module>
```

Open a **Pull Request** on GitHub, assign a teammate to review and approve, then click **Merge pull request**.

## 4. Module Ownership Checklist

- **Member 1 (`models/`, `app.py`, `main.py`):**
  - Extend OOP classes (`Farmer`, `LandParcel`, `Crop`, `CultivationRecord`, `WeatherSoilRecord`, `MarketPriceRecord`).
  - Maintain `CropInventoryManager` (`dict`, `set`, LIFO `stack`, FIFO `deque`).
- **Member 2 (`validators/`, `storage/`):**
  - Maintain regex validation rules in `validators/regex_validators.py`.
  - Maintain CSV, JSON, Text, Pickle, and `struct` binary stores in `storage/`.
- **Member 3 (`analysis/`):**
  - Enhance NumPy vectorized KPIs, Pandas `groupby` aggregations, soil NPK/pH stats, and climate-yield correlations.
- **Member 4 (`scraper/`):**
  - Maintain `robots.txt` verification, Open-Meteo live weather feed, BeautifulSoup market/advisory parsers, and cache fallbacks.
- **Member 5 (`reports/`, `templates/`, `static/`, `tests/`):**
  - Maintain crop-wise, season-wise, and market-wise reports, Matplotlib charts, Flask UI templates, Render config, and pytest tests.
