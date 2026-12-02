# SecureVisit — Visitor Management System

SecureVisit uses the existing Django `UserProfile` relation for application roles. Its only application roles are `ADMIN` and `RECEPTIONIST`. Django superusers retain Admin access even if their profile role is inconsistent; the role migration also normalizes existing superuser profiles to `ADMIN`.

## Run locally on Windows PowerShell

From this project directory, use the Python environment already created in the parent workspace:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/. To create a new Admin superuser if needed:

```powershell
..\.venv\Scripts\python.exe manage.py createsuperuser
```

## Role dashboards and routes

- `/admin-dashboard/` — dynamic Admin metrics, recent visitor registrations, inside visitors, seven-day registration chart, and recent receptionist activity.
- `/receptionist-dashboard/` — today's visitors, active visitors, visits completed today, recent shared records, and quick actions.
- `/dashboard/` — redirects to the signed-in role's dashboard.
- `/visitors/` — shared operational visitor directory.
- `/visitors/add/` — visitor registration; Receptionists enter “Person to meet” manually.
- `/reports/` and `/visitors/export/<csv|json>/` — Admin only.
- `/accounts/manage/receptionists/` — Admin-only receptionist creation and activation management.
- `/accounts/profile/` and `/accounts/profile/password/` — the signed-in user's own profile and password pages.
- `/activity-logs/` — Admin-wide activity; `/my-activity/` — the signed-in Receptionist's activity.
- `/admin/` — Django admin, blocked for Receptionist profiles.

Admins can view all records, manage Receptionist accounts, export reports, and delete visitors. Receptionists share the visitor directory, can register and edit visitors, and can check visitors in and out. Receptionists cannot delete records, manage accounts, access Admin reports, or access Admin URLs. Only Admin can change the password for Receptionist.

Public signup remains available as an account request. New accounts are inactive Receptionists until an Admin activates them. Admin-created Receptionist accounts are active when created. Existing Employee profiles are migrated to Receptionist without deleting users or other records; this deliberately moves those accounts to the shared Receptionist workflow. Existing superuser profiles are migrated to Admin, and superuser access remains privileged independently of the profile role.

Visitor records now retain an optional `created_by` relationship. Existing visitor rows are preserved with `created_by` left empty because their historical creator is unknown. Visitor activity records attribute registrations, edits, check-ins, and check-outs to the account that performed them. Activity links use `SET_NULL`, so deleting an account or visitor does not erase historical activity.

## Database backup and migrations

Before the RBAC schema and data migrations, the existing database was copied to `db.sqlite3.pre-rbac-20261123.bak`. The migrations add `Visitor.created_by`, add `VisitorActivity`, update visitor status labels, convert legacy Employee profile values to Receptionist, and normalize superuser profiles to Admin. No database records are deleted.

Login sessions persist when the development server restarts and do not expire just because the browser is closed.
