# Intelligent Meeting Management and Action-Item Tracking Platform

A beginner-friendly Flask + MySQL OOAD project with three modules:
1. Smart Meeting Intelligence: create meetings and save minutes.
2. Intelligent Action-Item Mining: create tasks and extract action sentences from notes using transparent keyword rules.
3. Predictive Task Follow-up: classify risk from deadline and status.

## Requirements
- Windows 10/11
- Python 3.10+
- MySQL Server 8+
- VS Code
- Chrome (for Selenium)

## Setup
1. Open this folder in VS Code.
2. In MySQL Workbench, run `schema.sql`.
3. Copy `.env.example` to `.env`.
4. Edit `.env` and replace `YOUR_MYSQL_PASSWORD` with your MySQL password. Change SECRET_KEY.
5. Open VS Code terminal (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

If you want to activate the environment:
```powershell
.\.venv\Scripts\Activate.ps1
```
If PowerShell blocks activation, do not change system policy; use `.venv\Scripts\python.exe` as shown above.

6. Open `http://127.0.0.1:5000`.
7. Register a user, log in, create a meeting, add meeting notes, create tasks, and open Predictive Follow-up.

## Test with Pytest
Stop the development server only if necessary, then run in another terminal:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Tests use an isolated in-memory SQLite database, so your MySQL data is not changed.

## Test with Selenium
1. Start the app using `.venv\Scripts\python.exe app.py`.
2. In a second terminal:
```powershell
$env:RUN_SELENIUM="1"
.\.venv\Scripts\python.exe -m pytest tests/test_selenium.py -v
```
Selenium 4 can manage ChromeDriver automatically when a compatible Chrome installation is available. Internet access may be needed on first driver setup.

## Postman
Import `postman/MeetFlow.postman_collection.json`. Keep requests in the same collection run or use Postman's cookie jar so the login session cookie is retained. Run Register once, then Login, then authenticated meeting/task requests. Use `{{baseUrl}}` = `http://127.0.0.1:5000`.

## Important implementation notes
- Passwords are stored as Werkzeug password hashes, never as plain text.
- The browser UI uses Flask session login. API login sets the same session cookie; Postman must retain cookies.
- The extraction engine is rule-based NLP, not a trained AI model. It detects sentences containing action cues such as should, must, need to, or will.
- Risk prediction is an explainable deadline rule, not a machine-learning forecast.
- This starter is suitable for local academic demonstration. Before public deployment, add CSRF protection, stronger role/ownership controls, migrations, rate limiting, HTTPS, and production configuration.
