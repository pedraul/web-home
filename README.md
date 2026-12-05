# Services portal

A Django site for a single company: visitors find a service and open its external website; staff manage services, pages and site content from a dashboard and the admin.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

| URL | What it is |
| --- | --- |
| `/` | Image slideshow, scrolling text bands, and the service tiles |
| `/about/`, `/contact/`, `/support/` | Built-in pages: about (live stats), contact form, service status + FAQs |
| `/<web-address>/` | Pages staff create in the admin (for example `/our-team/`) |
| `/dashboard/` | Staff dashboard: services (add, edit, publish/draft, delete with undo) and the list of website pages |
| `/admin/` | Django admin: website pages, logo, moving text, slides, contact details, FAQs, contact messages |
| `/sitemap.xml`, `/robots.txt` | For search engines; generated automatically |

Sign in to the dashboard with a staff account's email (or username) and password.

## Adding and removing pages

- **Add a page:** Dashboard → *Website pages* → **+ Add page** (or Admin → *Website pages*). Give it a title, an optional introduction and header picture, then add sections. Each section can have a heading, text, a picture (left, right or full width), a button and a background colour.
- **Text formatting:** leave an empty line between paragraphs; start lines with `- ` for a bulleted list; web addresses become links. No HTML is needed (or allowed).
- **Where it shows:** *Top menu and footer*, *Footer only*, or *No menu* (reachable by its link only). *Display order* sets the menu order.
- **Drafts:** untick *Published* to hide a page from visitors. Signed-in staff can still open it to preview it.
- **Remove a page:** Dashboard → *Website pages* → **Delete** (asks for confirmation), or untick *Published* to hide it but keep it.
- **Built-in pages:** About, Contact and Support can be switched off under Admin → *Website content* → *Built-in pages*. Links to a switched-off page disappear from the whole site.

A page address can't reuse a built-in address such as `about`, `contact`, `dashboard` or `admin`.

## Deploying to PythonAnywhere

The live site runs from a Git clone of this repository on PythonAnywhere. After pushing changes to GitHub, open a **Bash console** on PythonAnywhere and run:

```bash
workon <your-virtualenv>
bash ~/<project-folder>/deploy.sh
```

`deploy.sh` pulls the latest code, installs requirements, backs up `db.sqlite3` to `backups/` (keeping the ten newest), applies database migrations, collects static files, checks the project and reloads the website.

### One-time setup on the Web tab

- **Static files:** URL `/static/` → `<project-folder>/staticfiles`, and URL `/media/` → `<project-folder>/media`. Keep `media/` on persistent storage; uploaded files are not in Git.
- **Security:** switch on **Force HTTPS**. In production the session and CSRF cookies are HTTPS-only, so signing in over plain `http://` would fail.
- **Environment variables** (in the WSGI file and the virtualenv's `postactivate`):

| Variable | Purpose |
| --- | --- |
| `DJANGO_SECRET_KEY` | Required. Setting it also switches `DEBUG` off. |
| `DJANGO_ALLOWED_HOSTS` | Optional extra hosts, comma-separated, for a custom domain. `*.pythonanywhere.com` is always allowed. |
| `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD`, `DJANGO_DEFAULT_FROM_EMAIL` | Optional SMTP server for contact-form emails. Without them, messages are still saved in the admin. Free PythonAnywhere accounts can only reach allow-listed SMTP hosts such as `smtp.gmail.com`. |

Server errors are written to the web app's **error log** on the Web tab.

## Notes

- Services, company details and FAQs start as sample content: replace them from the dashboard and `/admin/`.
- Uploaded pictures are converted to resized WebP images. Run `python manage.py optimize_images` once to convert older uploads.

Run the tests with `python manage.py test services`.
