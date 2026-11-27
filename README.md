# 🤖 AI Code Analyzer

An AI-powered web application for automated Python code analysis, security scanning, and intelligent code review with automated refactoring.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Flask](https://img.shields.io/badge/Flask-3.1-green)
![MySQL](https://img.shields.io/badge/MySQL-8.0-orange)
![AI](https://img.shields.io/badge/AI-Gemini%20%7C%20OpenAI-purple)

## 🚀 Features

| Module | Description |
|--------|-------------|
| **Code Quality Analysis** | AST parsing + Radon — cyclomatic complexity & maintainability index |
| **Security Scanning** | Bandit integration — detects eval(), hardcoded passwords, injection risks |
| **Duplicate Detection** | AST normalization — finds copy-pasted functions even with renamed variables |
| **Technical Debt Score** | Composite 0–100 score with quality rating (Excellent/Good/Moderate/Poor) |
| **AI Code Review** | 3-level fallback: Google Gemini → OpenAI GPT-4o → Local AST Engine |
| **Automated Refactoring** | AI-generated refactored code with PEP 8 compliance |
| **Dependency CVE Scanner** | Google OSV API + embedded CVE catalog for vulnerability detection |
| **GitHub Repo Scanner** | Clone & scan entire repositories with unified reports |
| **Dashboard & History** | Per-user analysis tracking with JWT authentication |

## 🛠️ Tech Stack

- **Backend:** Flask (Python)
- **Database:** MySQL + SQLAlchemy ORM
- **Authentication:** JWT (JSON Web Token)
- **Frontend:** Jinja2 Templates + CSS
- **AI Engines:** Google Gemini 1.5 Flash, OpenAI GPT-4o-mini, Local AST Engine
- **Security:** Bandit
- **Code Metrics:** Radon
- **Vulnerability DB:** Google OSV API

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/Reena-Kowsar-Shaik/AI-Code-Analyzer.git
cd AI-Code-Analyzer

# Create virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
# Create a .env file with:
# SECRET_KEY=your-secret-key
# DB_USER=root
# DB_PASSWORD=your-password
# DB_HOST=localhost
# DB_PORT=3306
# DB_NAME=ai_code_analyzer
# JWT_SECRET_KEY=your-jwt-secret

# Run database migrations
flask --app run db upgrade

# Start the application
python run.py
```

Open **http://127.0.0.1:5000** in your browser.

## 📁 Project Structure

```
AI-Code-Analyzer/
├── run.py                     # Application entry point
├── config.py                  # Database & JWT configuration
├── requirements.txt           # Python dependencies
├── app/
│   ├── __init__.py            # Flask app factory
│   ├── models/                # Database models (User, Repository, Analysis, RepositoryScan)
│   ├── routes/                # API endpoints (auth, analysis, repository, dashboard, admin)
│   ├── services/              # Core analysis engine
│   │   ├── code_analyzer.py           # Code quality (AST + Radon)
│   │   ├── security_scanner.py        # Security scanning (Bandit)
│   │   ├── duplicate_detector.py      # Duplicate detection (AST normalization)
│   │   ├── technical_debt.py          # Technical debt scoring
│   │   ├── ai_reviewer.py            # AI review (Gemini/OpenAI/Local)
│   │   ├── dependency_scanner.py      # CVE scanning (OSV API)
│   │   ├── github_scanner.py          # GitHub repository scanner
│   │   ├── repository_report.py       # Repository summary generator
│   │   └── repository_duplicate_detector.py  # Cross-file duplicate detection
│   ├── templates/             # HTML pages
│   └── static/                # CSS files
└── migrations/                # Database migration scripts
```

## 🔑 Key Highlights

- **3-Level AI Fallback:** Gemini API → OpenAI API → Local AST Engine (works offline)
- **AST-Based Duplicate Detection:** Catches copy-pasted code even with renamed variables
- **Dependency Vulnerability Scanning:** Real-time CVE checking via Google OSV API
- **Full Repository Analysis:** Clone and scan entire GitHub repositories
- **Technical Debt Quantification:** Single 0-100 health score for any codebase

## 👩‍💻 Author

**Reena Kowsar Shaik**
