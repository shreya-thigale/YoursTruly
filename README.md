# YoursTruly

A scrapbook-inspired personal productivity and goal-tracking web app built with Python, Flask, and SQLite.

## Features in this starter build

- Public landing page and account registration/login/logout
- Password hashing and per-user data ownership checks
- Dashboard with today's tasks, habit check-ins, yearly goals, and focus timer shortcut
- Yearly, monthly, weekly, and daily goals with measurable progress and parent-goal linking
- Daily task list with completion and missed-task reasons
- Habit tracker with done/missed records and required reasons for missed habits
- Focus timer with start, pause, resume, and finish; sessions persist in SQLite
- Interactive monthly calendar with task, habit, and study indicators
- Daily reflections and history
- Basic analytics
- Four color themes

## Requirements

- Python 3.10+
- pip

## Run locally

1. Unzip the project.
2. Open a terminal in the `YoursTruly` folder.
3. Create and activate a virtual environment:

   macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   Windows:
   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

4. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

5. Create your local environment file:

   macOS/Linux:
   ```bash
   cp .env.example .env
   ```

   Windows:
   ```powershell
   copy .env.example .env
   ```

6. Edit `.env` and set a long random `SECRET_KEY`.
7. Start the app:

   ```bash
   python app.py
   ```

8. Visit http://127.0.0.1:5000 and create an account.

The SQLite database is created automatically on first run.

## Important before public deployment

This is a functional starter/MVP, not yet a production-hardened SaaS release.

Before opening it to the public:
- Set `FLASK_DEBUG=0` and use a strong secret key.
- Use HTTPS and a production WSGI server such as Gunicorn.
- Move from SQLite to managed PostgreSQL for multi-user hosting.
- Add email verification and password-reset email delivery.
- Add rate limiting, security headers, account deletion, and automated backups.
- Add database migrations (Flask-Migrate/Alembic) before changing production models.
- Review authorization and privacy tests.
- Configure secure cookie settings and trusted proxy settings for your hosting provider.

## Current limitations

- Email verification and password-reset email delivery are not wired up yet; they require an SMTP or transactional email provider.
- The “remember me” login uses Flask-Login's persistent session.
- Profile photo upload, data export, push notifications, and dashboard drag-and-drop are not included yet.
- Goal parent links are stored, but higher-level progress is not automatically recalculated from child goals yet.
- The calendar currently shows task dots, habit-completion flames, and saved study time; clicking a date opens that date's task list.

## Project structure

```text
YoursTruly/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── static/
│   ├── app.js
│   └── style.css
└── templates/
    ├── base.html
    ├── landing.html
    ├── auth.html
    ├── dashboard.html
    ├── goals.html
    ├── habits.html
    ├── tasks.html
    ├── study.html
    ├── calendar.html
    ├── reflections.html
    ├── analytics.html
    ├── settings.html
    └── 404.html
```
