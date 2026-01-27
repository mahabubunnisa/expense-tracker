# Expense Tracker

This repository contains a simple expense-tracker with a Flask backend and static frontend.

Quick local run

1. Create a virtual environment and install dependencies:

```powershell
cd 'C:\Users\Admin\OneDrive\Desktop\expense-tracker'
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Set required environment variables (do NOT commit secrets):

```powershell
$env:EMAIL_ADDRESS = 'you@example.com'
$env:EMAIL_PASSWORD = 'your-gmail-app-password-or-app-password'
```

3. Start backend and frontend in separate terminals:

Backend:
```powershell
cd 'C:\Users\Admin\OneDrive\Desktop\expense-tracker'
python .\backend\app.py
```

Frontend:
```powershell
cd 'C:\Users\Admin\OneDrive\Desktop\expense-tracker\expense-tracker'
python -m http.server 8000
```

Deploy to Render (quick guide)

1. Push this repo to GitHub (do not include secrets).
2. Create a new Web Service on Render and connect your GitHub repo.
3. Set the build command to: `pip install -r requirements.txt`
4. Set the start command (Render) to: `gunicorn backend.app:app --bind 0.0.0.0:$PORT`
5. Add Environment Variables on Render: `EMAIL_ADDRESS`, `EMAIL_PASSWORD` (set to your App Password).
6. Deploy.

Notes
- For production, replace email/SMS with appropriate transactional services and secure auth (password hashing, sessions or JWT).
