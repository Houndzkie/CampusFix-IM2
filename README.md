# CampusFix

CampusFix is a Django-based campus facility repair management system for reporting, assigning, tracking, and updating maintenance requests.

## Features

- School ID and password authentication
- Student, faculty, maintenance staff, and administrator roles
- Repair request submission with room and building details
- Request photos and comments
- Request priorities and status tracking
- Ticket lists sort urgent requests first, then oldest-first within each priority
- Maintenance staff assignment and ticket workflow
- Notifications for request updates
- User profiles and account settings
- Self-service password changes with current-password verification and confirmation
- Django's built-in Admin dashboard for managing registered application data, themed to match CampusFix

## Project Context for Presentation

### Problem Statement

Campus facilities often receive repair reports through disconnected messages or manual records, making it difficult to identify the issue location, assign responsibility, monitor progress, and preserve an audit trail. CampusFix provides one role-based web system for submitting, assigning, tracking, and completing campus repair requests.

### Project Objectives

- Centralize repair requests in a searchable and trackable database
- Reduce reporting ambiguity by linking each ticket to a building, room, reporter, and supporting photo
- Separate responsibilities for students, faculty, maintenance staff, and administrators
- Record ticket status changes, comments, completion proof, and notifications
- Demonstrate practical Django ORM queries, including table JOINs and a SUBQUERY

### Intended Users and Roles

| Role | Main permissions |
|---|---|
| Student / Faculty | Register and log in, submit repair requests, upload issue photos, view and edit pending requests, comment, and receive status notifications |
| Maintenance Staff | View available requests, take a request, change it to in progress, upload completion photos, finish it, and view assigned task statistics |
| Administrator | View all tickets and reports, manage application data through Django Admin, and access staff workflows |

### Repair Request Workflow

1. A student or faculty reporter registers and logs in.
2. The reporter creates a ticket by selecting a building and room, entering a title and description, choosing a priority, and uploading at least one issue photo.
3. The ticket begins with a `pending` status.
4. Maintenance staff take an available ticket, which changes it to `in_progress` and assigns the staff member.
5. The staff member uploads one to five completion proof photos and finishes the ticket.
6. The system records the status history and sends an in-app notification to the reporter.
7. Finished tickets become read-only, while comments, photos, status history, and notifications remain available for review.

### Core Database Entities

| Table | Purpose | Important relationships |
|---|---|---|
| `user` | Custom Django user account | Has roles, profiles, reported requests, assigned requests, comments, and notifications |
| `user_profile` | Contact and account profile details | One-to-one with `user` |
| `building` | Campus building record | Contains many rooms |
| `room` | Specific campus room | Belongs to a building and contains many repair requests |
| `repair_request` | Main maintenance ticket | Belongs to a reporter and room; may be assigned to maintenance staff |
| `request_photo` | Issue or completion proof image | Belongs to a repair request |
| `request_comment` | Discussion entry | Belongs to a ticket and was authored by a user |
| `status_history` | Ticket audit trail | Records old status, new status, staff member, remarks, and time |
| `notification` | In-app status update | Belongs to a user and repair request |

### JOIN and SUBQUERY Demonstration

The project demonstrates a Django ORM JOIN in the ticket list:

- `RepairRequest` is combined with `reporter`, `assigned_staff`, `room`, and `room__building`
- `select_related()` generates SQL JOIN operations
- The result lets the interface display the reporter, assignee, room, and building without separate queries for each related record

The project demonstrates a SUBQUERY in the Active Reporters report:

- The inner query selects `reporter_id` values from repair requests whose status is `pending` or `in_progress`
- `Subquery(...)` supplies those IDs to an outer `User` query
- `IN (SELECT ...)` limits the report to users with active repair requests
- `Count()` with a status filter calculates the number of active tickets reported by each user
- The report is restricted to Django staff or superuser accounts

### Main Technical Features

- Django 6 with vertical feature apps and a custom `User` model
- Supabase PostgreSQL in hosted mode and SQLite for local development
- Server-rendered HTML templates with CSS and JavaScript
- Authentication and role-based authorization
- File upload validation for JPEG, PNG, and WEBP images
- Cascading building-to-room selection
- In-app notifications and status audit history
- Django ORM `select_related()`, filtering, aggregation, and subqueries

### Suggested Presentation Slide Outline

1. Title and student information
2. Project title and problem statement
3. Objectives and intended users
4. System architecture: Django, templates, SQLite/Supabase PostgreSQL
5. Role-based features
6. Database entity relationships
7. Demonstration: registration and ticket submission
8. Demonstration: staff assignment and completion
9. JOIN implementation and generated SQL
10. SUBQUERY implementation and generated SQL
11. Notifications, status history, and Django Admin
12. Challenges, limitations, and conclusion

For a spoken demonstration, use `progress/VIDEO_DEMO_SCRIPT.md`. The source screenshots are in `DANO_FINAL_PROJECT/APPLICATION_SCREENSHOTS/`.

## Technology Stack

- Python
- Django
- SQLite for local development
- Supabase/PostgreSQL for optional hosted database use
- HTML, CSS, and JavaScript
- Pillow for image handling

## Project Structure

```text
apps/
  home/             Custom user and core repair models; dashboard
  login/            Authentication
  register/         Account registration
  profile/          User profiles
  tickets/          Repair request and notification workflow
  user_settings/    Account settings
config/             Django project settings and URLs
templates/          Project templates
static/             CSS, JavaScript, and image assets
media/              Uploaded profile and request photos
DANO_FINAL_PROJECT/ Submitted project screenshots and evidence
```

## Requirements

- Python 3.12 or newer
- pip

## Local Setup

### 1. Clone the repository

```powershell
git clone https://github.com/Houndzkie/CampusFix-IM2.git
cd CampusFix-IM2
```

### 2. Create and activate a virtual environment

```powershell
py -m venv venv
venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, allow scripts for the current session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Apply database migrations

```powershell
python manage.py migrate
```

### 5. Create an administrator account

```powershell
python manage.py createsuperuser
```

Enter a school ID, email, full name, and password when prompted.

### 6. Run the development server

```powershell
python manage.py runserver
```

Open:

- Application: http://127.0.0.1:8000/
- Login: http://127.0.0.1:8000/login/
- Django admin: http://127.0.0.1:8000/admin/

Sign in through the regular CampusFix login page. Active staff accounts with the administrator role and superusers see an **Admin Dashboard** shortcut beside **New Ticket**. If an unauthenticated user opens `/admin/`, they are sent to the regular login page first.

The submission ZIP uses the included migrations to create a fresh local SQLite
database on first setup; it does not depend on a pre-populated database or a
local `.env` file. Uploaded profile and ticket photos are stored in `media/`
after the app is run.

## Database Configuration

By default, CampusFix uses the local `campusfix.sqlite3` database.

To use Supabase or another PostgreSQL database, create a `.env` file in the project root:

```env
USE_SUPABASE_DB=true
DATABASE_URL=postgresql://username:password@host:5432/database
DEBUG=true
SECRET_KEY=replace-with-a-secure-random-value
ALLOWED_HOSTS=localhost,127.0.0.1
```

Then apply migrations:

```powershell
python manage.py migrate
```

Environment variables:

| Variable | Purpose | Default |
|---|---|---|
| `USE_SUPABASE_DB` | Enables the PostgreSQL database URL | Disabled |
| `DATABASE_URL` | PostgreSQL connection URL | None |
| `SQLITE_DATABASE_PATH` | Local SQLite database path | `campusfix.sqlite3` |
| `SECRET_KEY` | Django signing secret | Ephemeral in debug mode |
| `DEBUG` | Enables Django debug mode | `true` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1,[::1]` |

The `.env` file is local configuration and must not be committed.

## Screenshots

Application screenshots are available in:

- `DANO_FINAL_PROJECT/APPLICATION_SCREENSHOTS/`
- `progress/APPLICATION_SCREENSHOTS/`


## Running Tests

```powershell
python manage.py test
```

## Utility Scripts

- `reset_migrations.py` - resets Django migration state
- `nuke_and_rebuild.py` - drops the Supabase public schema and rebuilds migrations

`nuke_and_rebuild.py` permanently deletes database data. Use it only for a disposable development database.

## Author

Helge Justine O. Dano
