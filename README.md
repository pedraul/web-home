# Services portal

A Django site for a single company: visitors find a service and open it; staff manage services, pages and site content from a dashboard and the admin. It also runs **Muzira Courses**, an online learning service at `/courses/`.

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
| `/courses/` | Muzira Courses: the student dashboard (sign up / sign in at `/courses/signup/` and `/courses/login/`) |
| `/courses/teach/` | Instructor dashboard: build courses, grade, follow learners, results, announcements and Q&A |
| `/courses/verify/<ID>/` | Public check that a certificate is genuine |
| `/sitemap.xml`, `/robots.txt` | For search engines; generated automatically |

Sign in to the dashboard with a staff account's email (or username) and password.

## Adding and removing pages

- **Add a page:** Dashboard → *Website pages* → **+ Add page** (or Admin → *Website pages*). Give it a title, an optional introduction and header picture, then add sections. Each section can have a heading, text, a picture (left, right or full width), a button and a background colour.
- **Text formatting:** leave an empty line between paragraphs; start lines with `- ` for a bulleted list; web addresses become links. No HTML is needed (or allowed).
- **Where it shows:** *Top menu and footer*, *Footer only*, or *No menu* (reachable by its link only). *Display order* sets the menu order.
- **Drafts:** untick *Published* to hide a page from visitors. Signed-in staff can still open it to preview it.
- **Remove a page:** Dashboard → *Website pages* → **Delete** (asks for confirmation), or untick *Published* to hide it but keep it.
- **Built-in pages:** About, Contact and Support can be switched off in *Site settings* (each page's section). Links to a switched-off page disappear from the whole site.

A page address can't reuse a built-in address such as `about`, `contact`, `dashboard` or `admin`.

## Muzira Courses (online courses)

Students create an account at `/courses/signup/`, enroll in courses and learn in the student dashboard: lessons unlock in order, quizzes must be passed (70% by default), assignments are uploaded for grading, and finishing every lesson issues a certificate that anyone can verify. The dashboard also tracks study time, streaks, deadlines and notifications.

The catalogue starts with 10 courses in digital skills and programming (loaded by migration `academy/0002`).

### Instructor dashboard (`/courses/teach/`)

Staff accounts manage every course there. To give an instructor their own dashboard with only their courses, link their user account to their profile in **Admin → Online courses → Instructors** (*User* field); they don't need to be staff.

| Task | Where |
| --- | --- |
| Create or edit a course | *Create Course* / *My Courses → Edit*: basics, curriculum (sections and lessons), pricing and settings |
| Add a lesson video, text, quiz questions, brief or downloads | Course builder → *Curriculum* → **Content** on the lesson (YouTube or Vimeo links; until then learners see a placeholder) |
| Certificate, Q&A, weekly release, private course | Course builder → *Pricing & settings*. A private course shows an invite link to share. |
| Grade an assignment or ask for a resubmission | *Grading*: score with the rubric and send feedback |
| Follow learners, message them, send reminders, export CSV | *Learners* |
| See drop-off, quiz results and completion rates | *Results & Analytics* |
| Send an announcement, answer questions | *Messages & Q&A* |
| Confirm a Mobile Money payment | Dashboard → *Needs your attention* → payments, or **Admin → Online courses → Enrollments** → select → **Confirm payment and open the course** |

Students get a dashboard notification for each of these (and an email for messages and, if ticked, announcements). Paid courses show the Mobile Money number from **Site settings → Online courses** (it falls back to the contact phone); the same section sets the instructor share used for *You receive* and instructor earnings. The contact email receives a message for each payment to confirm when SMTP is configured (see *Email* below). Everything can also be edited in **Admin → Online courses**.

## Email

Emails (contact form, course messages, payment notices) are printed in the `runserver` terminal. To send real emails, set these environment variables before starting the server: `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER`, `DJANGO_EMAIL_PASSWORD` and `DJANGO_DEFAULT_FROM_EMAIL`. Contact messages are always saved in the admin as well.

## Notes

- The project is set up for local development only (`DEBUG` on, `localhost` and `127.0.0.1` only).
- Services, company details and FAQs start as sample content: replace them from the dashboard and `/admin/`.
- `python manage.py check_courses` lists every course and explains why any course is hidden from learners.
- Uploaded pictures are converted to resized WebP images. Run `python manage.py optimize_images` once to convert older uploads.

Run the tests with `python manage.py test`.
