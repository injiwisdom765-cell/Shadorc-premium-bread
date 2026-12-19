# Shadorc Premium Bread — Django / PythonAnywhere

Business website for Shadorc Premium Bread.

This deployment uses the existing Django application for both the customer
storefront and backend. Django serves the HTML templates and static assets,
provides JSON API endpoints, and keeps Django Admin available.

Checkout is WhatsApp-first: customers submit the order on the site, then choose
to send the prepared order to the selected branch in WhatsApp. Paystack and
Resend are optional and are not needed to deploy or accept WhatsApp orders.

```text
repository-root/
└── backend/
    ├── manage.py
    ├── shadorc/       # Django settings and URL configuration
    ├── shop/          # Models, views, REST API, admin, migrations
    ├── templates/     # Django storefront and account pages
    ├── static/        # CSS, JavaScript, and PWA assets
    ├── media/         # Local development media
    └── requirements.txt
```

The separate React/Vite and Node/Vercel alternatives have been removed to
avoid confusion. This folder keeps the original Django-powered frontend and
the Django API/admin together as one PythonAnywhere deployment.

## Run locally

From the repository root in PowerShell. If your original local database is
present at the repository root, copy it into `backend/` first; this preserves
the original while giving Django a local copy with your existing products:

```powershell
Copy-Item .\db.sqlite3 .\backend\db.sqlite3
cd backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

If you do not have an existing `db.sqlite3`, skip the copy command. The
migrations create a new empty local database; add branches and products in
Django Admin.

If your virtual environment is elsewhere, activate it and use `python` instead
of the explicit interpreter path.

## Deploy on PythonAnywhere

1. Push the repository to GitHub. Create a PythonAnywhere account and a
   **Web** app using a Python version supported by the installed Django
   version.

   A free PythonAnywhere site uses
   `https://<your-PythonAnywhere-username>.pythonanywhere.com`. If the username
   `shadorcpremiumbread` is available when you sign up, your site URL will be
   `https://shadorcpremiumbread.pythonanywhere.com`. A custom domain such as
   `shadorcpremiumbread.com` requires a paid PythonAnywhere account. Check
   PythonAnywhere's [free-account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/)
   before deployment. Free accounts have limited resources and expire after
   one month, so use one for a trial only, not as the permanent host for a
   business storefront. New free accounts may not include MySQL, so use the
   SQLite option below unless MySQL is available on your account.
2. Open a PythonAnywhere Bash console:

   ```bash
   cd ~
   git clone https://github.com/injiwisdom765-cell/Shadorc-premium-bread.git
   cd Shadorc-premium-bread/backend
   mkvirtualenv --python=/usr/bin/python3.12 shadorc-venv
   pip install -r requirements.txt
   ```

   If Python 3.12 is not offered for your Web app, use another Python version
   offered by PythonAnywhere that is compatible with the Django requirement.
3. In the **Web** tab, choose the same Python version and set the virtualenv
   path to `/home/yourusername/.virtualenvs/shadorc-venv`.
4. Create `backend/.env` on PythonAnywhere with your database configuration.
   For a new free account, use SQLite unless MySQL is available to you. Choose
   one database:
   - PythonAnywhere MySQL: `DB_ENGINE=mysql`,
     `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_HOST`
     (plus `MYSQL_PORT` if your database details provide it).
   - SQLite: `DB_ENGINE=sqlite` and
     `DJANGO_SQLITE_PATH=/home/yourusername/db.sqlite3`.
   - A supported database URL: set `DATABASE_URL`; it takes precedence over
     the MySQL/SQLite settings.
5. Add the production configuration to the same `backend/.env` file:

   ```bash
   cd ~/Shadorc-premium-bread/backend
   nano .env
   ```

   Add the following values along with the database choice, then save the
   file. `.env` is ignored by Git.

   ```dotenv
   DJANGO_DEBUG=False
   DJANGO_SECRET_KEY=<a-long-random-secret>
   DJANGO_ALLOWED_HOSTS=yourusername.pythonanywhere.com
   DJANGO_CSRF_TRUSTED_ORIGINS=https://yourusername.pythonanywhere.com
   DJANGO_MEDIA_ROOT=/home/yourusername/media
   ```

   Create the media directory with `mkdir -p /home/yourusername/media`.
   Cloudinary is optional; without its credentials, Django stores uploaded
   product and store images in this media directory.
6. Edit the WSGI configuration file linked from the Web tab. Replace its
   Django section with the following, changing `yourusername`:

   ```python
   import os
   import sys

   project = "/home/yourusername/Shadorc-premium-bread/backend"
   if project not in sys.path:
       sys.path.insert(0, project)

   os.environ.setdefault("DJANGO_SETTINGS_MODULE", "shadorc.settings")
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

7. Run migrations, collect static files, and create the administrator:

   ```bash
   cd ~/Shadorc-premium-bread/backend
   workon shadorc-venv
   python manage.py migrate
   python manage.py collectstatic --noinput
   python manage.py createsuperuser
   ```

8. In the **Web** tab, add a static files mapping:
   - URL: `/media/`
   - Directory: `/home/yourusername/media`

   WhiteNoise serves the collected `/static/` files. Set both **Source code**
   and **Working directory** in PythonAnywhere to
   `/home/yourusername/Shadorc-premium-bread/backend`, then click **Reload**.
   Open `https://yourusername.pythonanywhere.com/` for the storefront and
   `https://yourusername.pythonanywhere.com/admin/` for Django Admin.
9. In Django Admin, create active branches, add a valid WhatsApp number for
   each branch, and add categories and products. Place a test order, open the
   generated WhatsApp link, and press **Send** to deliver it to the branch.
   Django records the order before opening WhatsApp; the customer must send the
   prefilled message. No API credentials are required for this flow.

Customers select Jos or Abuja and then a branch. Signed-in customers' most
recently ordered branch is saved on their profile and preselected on their next
visit; they can choose another city or branch whenever they want. Footer shortcuts
select Plateau State (Jos) or Abuja (FCT) and jump to branch selection. Retail / bulk
checkout offers store pickup (with a pickup date and time) or shipping (with a
street address). Shipping fees are not calculated or included in Paystack totals;
the branch confirms and collects that fee separately.

The local `db.sqlite3` is intentionally ignored by Git and is not included in
a deployment. Migrations create the schema on PythonAnywhere; add products
and branches in Django Admin, or separately export/import your existing
records if you need to transfer local data.

Paystack is disabled until a superuser configures its public and secret keys in
Django Admin and each branch is configured to receive payments. Resend is
needed for password-reset and email notifications; those email features will
not work until its API key and a verified sender are configured. Neither service
is required for WhatsApp orders, customer registration, or login.

## JSON API

Django REST Framework endpoints are available alongside the Django pages:

- `GET /api/catalog/` (also available at `/api/products/`)
- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `POST /api/orders/` with `Authorization: Bearer <token>`

The API uses the same Django database, product models, stock checks, and
ordering validation as the existing storefront. CORS is only needed if a
separate frontend is hosted on another domain.
