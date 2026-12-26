# SIBAS: Student Attendance Management System

A web app for recording and reporting university attendance, built with Python, Streamlit and PostgreSQL.
Developed as a group project for DTS304 Data Management I (2025/2026).

## Features

| Role          | What they can do                                                                                                           |
| ------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Administrator | Manage users and students, bulk-import students from CSV, set the eligibility threshold, view and export reports (CSV/PDF) |
| Lecturer      | Create sessions, upload attendance from CSV, edit records                                                                  |
| Student       | View profile, enrolled courses, attendance percentage and eligibility                                                      |

- Passwords hashed with bcrypt; role-based page access
- Temporary passwords for new accounts, with a forced change at first login
- Relational schema with foreign keys, unique and check constraints

## Run it

You need Python 3.10+ and PostgreSQL.

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

createdb -U postgres sibas_db
psql -U postgres -d sibas_db -f database/schema.sql
psql -U postgres -d sibas_db -f database/seed_data.sql

cp .env.example .env            # Windows: copy .env.example .env
# edit .env and set your PostgreSQL password
streamlit run app.py
```

`schema.sql` drops and recreates the tables, so only run it on a database you can wipe.

## Demo accounts

All data is fictional. Every demo account uses the password `Demo@1234`.

| Role          | Email                |
| ------------- | -------------------- |
| Administrator | admin@example.edu    |
| Lecturer      | ssmith@example.edu   |
| Student       | astudent@example.edu |

`database/sample_students.csv` can be used to try the bulk import.

## Limitations

This is a coursework project, not production software: default temporary passwords are fixed in the code, there is no login rate limiting, and there are no automated tests.
