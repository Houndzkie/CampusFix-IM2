# CampusFix

CampusFix is a Django-based campus facility repair management system for reporting, assigning, tracking, and updating maintenance requests.

## Features

- School ID and password authentication
- Student, faculty, maintenance staff, and administrator roles
- Repair request submission with room and building details
- Request photos and comments
- Request priorities and status tracking
- Maintenance staff assignment and ticket workflow
- Notifications for request updates
- User profiles and account settings
- Django administration interface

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
  home/             Custom user and core repair models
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

- Python 3.10 or newer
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
