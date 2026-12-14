# Quiz Platform

A simple web app for taking multiple-choice quizzes, built with Django.

Users sign up, pick a category, answer questions, and get their score right away. Good scores earn a certificate.

## Features

- Sign up and log in with email
- Quizzes grouped by category
- Choose how many questions you want
- Instant results with correct answers shown
- Certificates for passing scores
- Profile page with past results and a CSV download
- Admin panel to manage categories and questions

## Requirements

- Python 3.10 or newer
- pip

## Getting started

1. **Get the code**

   ```bash
   git clone <your-repo-url>
   cd QUIZ_MCA1
   ```

2. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install the dependencies**

   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the database**

   ```bash
   python manage.py migrate
   ```

5. **Add sample quizzes** (optional, but recommended)

   ```bash
   python manage.py seed_quizzes
   ```

6. **Create an admin account** (optional)

   ```bash
   python manage.py createsuperuser
   ```

7. **Run the app**

   ```bash
   python manage.py runserver
   ```

   Open http://127.0.0.1:8000 in your browser.

## How to use

1. Sign up for an account.
2. Go to **Quizzes** and pick a category.
3. Answer the questions and submit.
4. See your score and, if you pass, view your certificate.
5. Check your history on the **Profile** page.

To add or edit questions, log in at http://127.0.0.1:8000/admin with your admin account.

## Project structure

```
accounts/        Sign up, login, and user profile
quizzes/         Categories, questions, attempts, results, certificates
quiz_platform/   Project settings and main URLs
templates/       HTML pages
static/          CSS, JavaScript, and images
manage.py        Django's command-line tool
```

## Settings (optional)

The app works out of the box with SQLite. You can change behaviour with environment variables:

| Variable               | What it does                         | Default                   |
| ---------------------- | ------------------------------------ | ------------------------- |
| `DJANGO_SECRET_KEY`    | Secret key (set this in production)  | a development key         |
| `DJANGO_DEBUG`         | Turn debug mode on or off            | `True`                    |
| `DJANGO_ALLOWED_HOSTS` | Allowed host names, comma-separated  | `127.0.0.1,localhost`     |
| `DJANGO_TIME_ZONE`     | Time zone                            | `Asia/Kolkata`            |
| `DB_ENGINE`            | Database backend                     | SQLite                    |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Database connection details | — |

## Running tests

```bash
python manage.py test
```
