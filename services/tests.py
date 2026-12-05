import io
import tempfile

from django.contrib.auth import get_user_model
from django.contrib import admin
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .models import ContactMessage, FaqItem, HeroSlide, Page, PageSection, Service, SiteSettings


class PublicPagesTests(TestCase):
    def test_site_settings_admin_exposes_page_content_fields(self):
        model_admin = admin.site._registry[SiteSettings]
        fieldsets = {name: options for name, options in model_admin.fieldsets}
        self.assertIn("about_intro", fieldsets["About page"]["fields"])
        self.assertIn("show_about_page", fieldsets["About page"]["fields"])
        self.assertIn("contact_intro", fieldsets["Contact page"]["fields"])
        self.assertIn("contact_email", fieldsets["Contact details"]["fields"])
        self.assertIn("support_intro", fieldsets["Support page"]["fields"])

    def test_about_contact_and_support_intro_are_editable(self):
        SiteSettings.objects.filter(pk=1).update(
            about_intro="Custom about introduction",
            contact_intro="Custom contact introduction",
            support_intro="Custom support introduction",
        )
        self.assertContains(self.client.get("/about/"), "Custom about introduction")
        self.assertContains(self.client.get("/contact/"), "Custom contact introduction")
        self.assertContains(self.client.get("/support/"), "Custom support introduction")

    def test_migration_seeds_sample_services_and_faqs(self):
        self.assertEqual(Service.objects.count(), 8)  # 7 samples + Muzira Courses (/courses/)
        self.assertEqual(Service.objects.filter(is_published=False).get().name, "Analytics")
        self.assertEqual(FaqItem.objects.count(), 4)

    def test_home_lists_only_published_services_with_open_links(self):
        response = self.client.get("/")
        self.assertContains(response, "Nexora Billing")
        self.assertContains(response, 'href="https://billing.example.com"')
        self.assertContains(response, 'rel="noopener noreferrer"')
        self.assertNotContains(response, "Analytics")
        self.assertNotContains(response, "Search services")

    def test_home_shows_slides_with_builtin_art_and_moving_text(self):
        response = self.client.get("/")
        self.assertContains(response, "Every service, one front door")
        self.assertContains(response, "img/slide-1.svg")
        self.assertContains(response, "img/slide-3.svg")
        self.assertContains(response, 'class="marquee"')
        self.assertContains(response, "Open any service in one tap")

    def test_uploaded_slide_photo_replaces_builtin_art(self):
        HeroSlide.objects.filter(display_order=1).update(image="slides/team.jpg")
        response = self.client.get("/")
        self.assertContains(response, "/media/slides/team.jpg")
        self.assertNotContains(response, "img/slide-1.svg")

    def test_unpublished_slide_hidden(self):
        HeroSlide.objects.filter(display_order=2).update(is_published=False)
        self.assertNotContains(self.client.get("/"), "Built for the way you work")

    def test_ticker_and_company_are_editable(self):
        SiteSettings.objects.filter(pk=1).update(company_name="Acme Works", ticker_text="Fast\n\nFriendly")
        response = self.client.get("/")
        self.assertContains(response, "Acme Works")
        self.assertContains(response, "<span>Friendly</span>", html=False)
        self.assertNotContains(response, "Open any service in one tap")

    def test_footer_social_links_only_show_when_set(self):
        response = self.client.get("/")
        self.assertNotContains(response, 'class="socials"')
        self.assertContains(response, "All rights reserved.")
        self.assertContains(response, 'href="https://billing.example.com"')  # services column

        SiteSettings.objects.filter(pk=1).update(
            instagram_url="https://instagram.com/muzira", whatsapp_url="https://wa.me/250788000000",
        )
        response = self.client.get("/")
        self.assertContains(response, 'class="socials"')
        self.assertContains(response, 'href="https://instagram.com/muzira"')
        self.assertContains(response, 'aria-label="WhatsApp (opens in a new tab)"')
        self.assertNotContains(response, 'class="social facebook"')

    def test_builtin_logo_and_uploaded_logo(self):
        response = self.client.get("/")
        self.assertContains(response, 'class="logo-mark"')
        self.assertContains(response, "muzira")
        SiteSettings.objects.filter(pk=1).update(logo="site/brand.png")
        response = self.client.get("/")
        self.assertContains(response, 'src="/media/site/brand.png"')
        self.assertNotContains(response, 'class="logo-mark"')

    def test_about_shows_live_stats(self):
        response = self.client.get("/about/")
        self.assertEqual(response.context["live_count"], 7)
        self.assertEqual(response.context["area_count"], 5)  # + Education

    def test_about_lists_published_services(self):
        response = self.client.get("/about/")
        self.assertContains(response, "What we offer")
        self.assertContains(response, 'id="svc-hr-hub"')
        self.assertContains(response, "Leave requests, payslips and staff records")
        self.assertNotContains(response, "Analytics")

    def test_support_shows_status_and_faqs(self):
        Service.objects.filter(name="Bookings").update(status="maintenance")
        response = self.client.get("/support/")
        self.assertContains(response, "Maintenance")
        self.assertContains(response, "Do I need a separate login for each service?")
        self.assertNotContains(response, "Analytics")

    def test_contact_form_saves_and_emails_message(self):
        response = self.client.post("/contact/", {
            "name": "Ada", "email": "ada@example.org", "service": "Bookings", "message": "Hello there",
        }, follow=True)
        self.assertContains(response, "Thanks, Ada.")
        msg = ContactMessage.objects.get()
        self.assertEqual(msg.service, "Bookings")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, ["ada@example.org"])

    def test_contact_form_rejects_unpublished_service_and_missing_fields(self):
        response = self.client.post("/contact/", {"name": "", "email": "x", "service": "Analytics", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        self.assertEqual(set(response.context["form"].errors), {"name", "email", "service", "message"})


class DashboardTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            "admin", "admin@example.org", "pass-12345", is_staff=True,
        )

    def login(self):
        self.client.force_login(self.staff)

    def test_dashboard_requires_staff_login(self):
        response = self.client.get("/dashboard/")
        self.assertRedirects(response, "/dashboard/login/?next=/dashboard/")

    def test_login_with_email(self):
        response = self.client.post("/dashboard/login/", {"username": "ADMIN@example.org", "password": "pass-12345"})
        self.assertRedirects(response, "/dashboard/")

    def test_students_who_log_in_go_to_their_courses(self):
        get_user_model().objects.create_user("bob", "bob@example.org", "pass-12345")
        response = self.client.post("/dashboard/login/", {"username": "bob@example.org", "password": "pass-12345"})
        self.assertRedirects(response, "/courses/")
        # The staff dashboard stays closed to them
        self.assertRedirects(self.client.get("/dashboard/"), "/dashboard/login/?next=/dashboard/", target_status_code=302)

    def test_login_link_and_page(self):
        home = self.client.get("/")
        self.assertContains(home, "<span>Login</span></a>")
        self.assertNotContains(home, "Admin login")
        self.assertNotContains(home, "Staff login")
        page = self.client.get("/dashboard/login/")
        self.assertContains(page, "<h1>Login</h1>", html=True)
        self.assertNotContains(page, "createsuperuser")

    def test_add_service(self):
        self.login()
        response = self.client.post("/dashboard/", {
            "name": "Payroll", "category": "Finance", "description": "Run payroll.",
            "url": "https://pay.example.com", "color": "#ffd66b", "status": "online", "is_published": "on",
        }, follow=True)
        self.assertContains(response, "Added Payroll to the portal")
        service = Service.objects.get(name="Payroll")
        self.assertEqual(service.slug, "payroll")
        self.assertEqual(service.display_order, 9)
        entry = LogEntry.objects.get(object_id=str(service.pk))
        self.assertEqual(entry.action_flag, ADDITION)
        self.staff.is_superuser = True
        self.staff.save(update_fields=["is_superuser"])
        self.assertContains(
            self.client.get(reverse("admin:services_service_history", args=[service.pk])),
            "Added from the service dashboard.",
        )

    def test_add_service_with_image(self):
        self.login()
        with tempfile.TemporaryDirectory() as media, self.settings(MEDIA_ROOT=media):
            buf = io.BytesIO()
            Image.new("RGB", (32, 18), "#b8f5d0").save(buf, "PNG")
            upload = SimpleUploadedFile("tile.png", buf.getvalue(), content_type="image/png")
            response = self.client.post("/dashboard/", {
                "name": "Gallery", "category": "Media", "description": "Photos.",
                "url": "https://gallery.example.com", "color": "#ffd66b", "status": "online",
                "is_published": "on", "image": upload,
            }, follow=True)
            service = Service.objects.get(name="Gallery")
            self.assertTrue(service.image.name.startswith("services/tile"))
            self.assertTrue(service.image.url.startswith("/media/"))
            self.assertContains(self.client.get("/"), service.image.url)
            self.assertContains(response, f'src="{service.image.url}"')

    def test_add_service_rejects_non_http_url(self):
        self.login()
        response = self.client.post("/dashboard/", {
            "name": "Bad", "category": "X", "description": "d", "url": "ftp://files.example.com",
            "color": "#ffd66b", "status": "online",
        })
        self.assertContains(response, "Use a full web address starting with https://")
        self.assertFalse(Service.objects.filter(name="Bad").exists())

    def test_add_service_on_this_site(self):
        self.login()
        self.client.post("/dashboard/", {
            "name": "Courses", "category": "Education", "description": "d", "url": "/courses/",
            "color": "#9fd0ff", "status": "online", "is_published": "on",
        })
        self.assertEqual(Service.objects.get(name="Courses").url, "/courses/")
        for bad in ("//evil.example", "courses"):
            response = self.client.post("/dashboard/", {
                "name": "Bad", "category": "X", "description": "d", "url": bad, "color": "#ffd66b", "status": "online",
            })
            self.assertFalse(Service.objects.filter(name="Bad").exists(), bad)

    def test_edit_service(self):
        self.login()
        s = Service.objects.get(name="Bookings")
        self.client.post(f"/dashboard/?edit={s.pk}", {
            "name": "Bookings Pro", "category": "Customers", "description": s.description,
            "url": s.url, "color": s.color, "status": "online", "is_published": "on",
        })
        s.refresh_from_db()
        self.assertEqual(s.name, "Bookings Pro")
        entry = LogEntry.objects.filter(object_id=str(s.pk)).latest("action_time")
        self.assertEqual(entry.action_flag, CHANGE)

    def test_toggle_publish(self):
        self.login()
        s = Service.objects.get(name="Analytics")
        self.client.post(reverse("service_toggle", args=[s.pk]))
        s.refresh_from_db()
        self.assertTrue(s.is_published)

    def test_delete_and_undo(self):
        self.login()
        s = Service.objects.get(name="HR Hub")
        response = self.client.post(reverse("service_delete", args=[s.pk]), follow=True)
        self.assertContains(response, "Deleted HR Hub")
        self.assertContains(response, reverse("service_undo"))
        self.assertFalse(Service.objects.filter(name="HR Hub").exists())

        self.client.post(reverse("service_undo"))
        restored = Service.objects.get(name="HR Hub")
        self.assertEqual(restored.slug, "hr-hub")

    def test_reset_sample_data_is_gone(self):
        self.login()
        self.assertNotContains(self.client.get("/dashboard/"), "Reset sample data")
        count = Service.objects.count()
        self.assertEqual(self.client.post("/dashboard/services/reset/").status_code, 404)
        self.assertEqual(Service.objects.count(), count)

    def test_actions_require_post_and_staff(self):
        s = Service.objects.first()
        self.assertEqual(self.client.post(reverse("service_delete", args=[s.pk])).status_code, 302)
        self.assertTrue(Service.objects.filter(pk=s.pk).exists())
        self.login()
        self.assertEqual(self.client.get(reverse("service_delete", args=[s.pk])).status_code, 405)


class WebImageTests(TestCase):
    def setUp(self):
        import tempfile
        self.media = tempfile.mkdtemp()
        self.override = self.settings(MEDIA_ROOT=self.media)
        self.override.enable()

    def tearDown(self):
        import shutil
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def _png(self, size=(3000, 1500)):
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.new("RGB", size, "red").save(buf, "PNG")
        return buf.getvalue()

    def test_new_upload_is_stored_as_resized_webp(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from PIL import Image
        s = Service.objects.create(
            name="Pics", description="d", url="https://x.example",
            image=SimpleUploadedFile("big.png", self._png(), content_type="image/png"),
        )
        self.assertTrue(s.image.name.endswith(".webp"))
        with Image.open(s.image.path) as img:
            self.assertEqual(img.format, "WEBP")
            self.assertEqual(max(img.size), 1000)

    def test_optimize_images_command_converts_existing_files(self):
        from django.core.files.base import ContentFile
        from django.core.management import call_command
        from io import StringIO
        s = Service.objects.create(name="Old", description="d", url="https://x.example")
        s.image.storage.save("services/old.png", ContentFile(self._png()))
        Service.objects.filter(pk=s.pk).update(image="services/old.png")
        out = StringIO()
        call_command("optimize_images", stdout=out)
        s.refresh_from_db()
        self.assertEqual(s.image.name, "services/old.webp")
        self.assertFalse(s.image.storage.exists("services/old.png"))
        self.assertIn("1 converted", out.getvalue())


class WebsitePageTests(TestCase):
    """Pages staff add and remove in the admin, plus switches for the built-in pages."""

    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            "editor", "editor@example.org", "pass-12345", is_staff=True, is_superuser=True,
        )
        self.page = Page.objects.create(title="Our Team", intro="The people behind the services.")
        PageSection.objects.create(
            page=self.page, heading="Leadership",
            body="We started in 2019.\n\n- Planning\n- Delivery <b>fast</b>\n\nVisit https://example.com",
            button_label="Talk to us", button_url="/contact/",
        )

    def test_published_page_is_shown_with_sections(self):
        response = self.client.get("/our-team/")
        self.assertContains(response, "<h1>Our Team</h1>", html=True)
        self.assertContains(response, "Leadership")
        self.assertContains(response, "<li>Planning</li>", html=True)
        self.assertContains(response, "Delivery &lt;b&gt;fast&lt;/b&gt;")
        self.assertContains(response, 'href="https://example.com" rel="nofollow"')
        self.assertContains(response, 'href="/contact/"')
        self.assertContains(response, '<meta name="description" content="The people behind the services.">')
        self.assertNotContains(response, "Edit this page")

    def test_page_appears_in_menus_by_placement(self):
        Page.objects.create(title="Pricing", menu="footer")
        Page.objects.create(title="Secret offer", menu="hidden")
        response = self.client.get("/")
        nav = response.content.decode().split("<main", 1)[0]
        footer = response.content.decode().split('class="site-footer"', 1)[1]
        self.assertIn('href="/our-team/"', nav)
        self.assertNotIn("Pricing", nav)
        self.assertIn('href="/pricing/"', footer)
        self.assertIn('href="/our-team/"', footer)
        self.assertNotIn("Secret offer", response.content.decode())
        self.assertEqual(self.client.get("/secret-offer/").status_code, 200)

    def test_menu_label_and_current_page_marker(self):
        Page.objects.filter(pk=self.page.pk).update(menu_label="Team")
        response = self.client.get("/our-team/")
        self.assertContains(response, '<a href="/our-team/" aria-current="page">Team</a>', html=True)

    def test_draft_page_hidden_from_visitors_but_previewable_by_staff(self):
        Page.objects.filter(pk=self.page.pk).update(is_published=False)
        self.assertEqual(self.client.get("/our-team/").status_code, 404)
        self.assertNotContains(self.client.get("/"), 'href="/our-team/"')
        self.client.force_login(self.staff)
        response = self.client.get("/our-team/")
        self.assertContains(response, "Draft preview.")
        self.assertContains(response, '<meta name="robots" content="noindex">')
        self.assertContains(response, "Edit this page")

    def test_deleted_page_is_gone(self):
        self.page.delete()
        self.assertEqual(self.client.get("/our-team/").status_code, 404)
        self.assertEqual(PageSection.objects.count(), 0)
        self.assertNotContains(self.client.get("/"), "Our Team")

    def test_custom_404_page(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "We can’t find that page.", status_code=404)
        self.assertContains(response, 'href="/contact/"', status_code=404)

    def test_builtin_addresses_cannot_be_used_as_page_slugs(self):
        for slug in ("about", "contact", "support", "dashboard", "admin", "static", "media"):
            with self.subTest(slug=slug):
                page = Page(title="Clash", slug=slug)
                with self.assertRaises(ValidationError):
                    page.full_clean()
        Page(title="News", slug="news").full_clean()

    def test_automatic_slug_avoids_builtin_and_taken_addresses(self):
        self.assertEqual(Page.objects.create(title="About").slug, "about-2")
        self.assertEqual(Page.objects.create(title="Our team").slug, "our-team-2")

    def test_section_link_and_button_validation(self):
        for bad in ("javascript:alert(1)", "//evil.example", "www.example.com"):
            with self.subTest(link=bad):
                with self.assertRaises(ValidationError):
                    PageSection(page=self.page, heading="x", button_label="Go", button_url=bad).full_clean()
        with self.assertRaises(ValidationError):
            PageSection(page=self.page, heading="x", button_label="Go").full_clean()
        with self.assertRaises(ValidationError):
            PageSection(page=self.page).full_clean()
        for good in ("https://example.com", "/contact/", "#team", "mailto:a@b.co", "tel:+250788000000"):
            PageSection(page=self.page, heading="x", button_label="Go", button_url=good).full_clean()

    def test_admin_page_screens_load(self):
        self.client.force_login(self.staff)
        SiteSettings.objects.get_or_create(pk=1)
        for url in (
            "/admin/services/page/", "/admin/services/page/add/",
            f"/admin/services/page/{self.page.pk}/change/", f"/admin/services/page/{self.page.pk}/delete/",
            "/admin/services/sitesettings/1/change/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.assertContains(self.client.get("/admin/services/sitesettings/1/change/"), "show_about_page")

    def test_staff_can_add_a_page_with_sections_in_the_admin(self):
        self.client.force_login(self.staff)
        response = self.client.post("/admin/services/page/add/", {
            "title": "Careers", "intro": "Join us", "menu": "header", "menu_label": "", "slug": "careers",
            "display_order": "3", "is_published": "on", "meta_description": "",
            "sections-TOTAL_FORMS": "1", "sections-INITIAL_FORMS": "0",
            "sections-MIN_NUM_FORMS": "0", "sections-MAX_NUM_FORMS": "1000",
            "sections-0-heading": "Open roles", "sections-0-body": "- Designer\n- Developer",
            "sections-0-image_position": "right", "sections-0-button_label": "",
            "sections-0-button_url": "", "sections-0-background": "soft", "sections-0-display_order": "0",
        })
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context.get("errors"))
        page = Page.objects.get(slug="careers")
        self.assertEqual(page.sections.get().heading, "Open roles")
        response = self.client.get("/careers/")
        self.assertContains(response, "<li>Developer</li>", html=True)
        self.assertContains(response, "bg-soft")

    def test_dashboard_lists_pages(self):
        self.client.force_login(self.staff)
        response = self.client.get("/dashboard/")
        self.assertContains(response, "Website pages")
        self.assertContains(response, "/our-team/")
        self.assertContains(response, "/admin/services/page/add/")
        self.assertContains(response, f"/admin/services/page/{self.page.pk}/delete/")

    def test_builtin_pages_can_be_switched_off(self):
        SiteSettings.objects.filter(pk=1).update(show_about_page=False, show_support_page=False)
        self.assertEqual(self.client.get("/about/").status_code, 404)
        self.assertEqual(self.client.get("/support/").status_code, 404)
        self.assertEqual(self.client.get("/contact/").status_code, 200)
        response = self.client.get("/")
        self.assertNotContains(response, 'href="/about/"')
        self.assertNotContains(response, 'href="/support/"')
        self.assertContains(response, 'href="/contact/"')

    def test_switching_off_contact_removes_links_to_it(self):
        SiteSettings.objects.filter(pk=1).update(show_contact_page=False)
        self.assertEqual(self.client.get("/contact/").status_code, 404)
        for url in ("/", "/about/", "/support/"):
            with self.subTest(url=url):
                self.assertNotContains(self.client.get(url), 'href="/contact/"')


class StandardWebsiteTests(TestCase):
    def test_seo_tags_on_pages(self):
        response = self.client.get("/about/")
        self.assertContains(response, '<link rel="canonical" href="http://testserver/about/">')
        self.assertContains(response, '<meta property="og:title" content="About — ')
        self.assertContains(response, '<meta property="og:image" content="http://testserver/static/img/muzira-logo.png">')
        self.assertContains(response, 'class="skip-link" href="#main"')
        self.assertContains(response, '<main id="main"')

    def test_private_pages_are_not_indexed(self):
        self.assertContains(self.client.get("/dashboard/login/"), '<meta name="robots" content="noindex, nofollow">')
        self.assertNotContains(self.client.get("/"), 'name="robots"')

    def test_robots_txt(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response["Content-Type"], "text/plain")
        self.assertContains(response, "Disallow: /admin/")
        self.assertContains(response, "Sitemap: http://testserver/sitemap.xml")

    def test_sitemap_lists_published_pages_only(self):
        Page.objects.create(title="News")
        Page.objects.create(title="Draft", is_published=False)
        SiteSettings.objects.update_or_create(pk=1, defaults={"show_support_page": False})
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<loc>http://testserver/</loc>")
        self.assertContains(response, "<loc>http://testserver/about/</loc>")
        self.assertContains(response, "<loc>http://testserver/news/</loc>")
        self.assertNotContains(response, "/draft/")
        self.assertNotContains(response, "/support/")

    def test_contact_email_failure_is_logged_not_shown(self):
        from unittest import mock
        with mock.patch("services.views.EmailMessage.send", side_effect=OSError("smtp down")), \
                self.assertLogs("services.views", level="ERROR"):
            response = self.client.post("/contact/", {
                "name": "Ada", "email": "ada@example.org", "service": "General enquiry", "message": "Hi",
            }, follow=True)
        self.assertContains(response, "Thanks, Ada.")
        self.assertEqual(ContactMessage.objects.count(), 1)


class SiteSettingsAdminTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            "owner", "owner@example.org", "pass-12345", is_staff=True, is_superuser=True,
        )
        self.client.force_login(self.staff)
        self.url = "/admin/services/sitesettings/1/change/"

    def _form_data(self, **changes):
        response = self.client.get(self.url)
        form = response.context["adminform"].form
        data = {}
        for name, field in form.fields.items():
            value = form.initial.get(name, field.initial)
            if name == "logo":
                continue
            if isinstance(value, bool):
                if value:
                    data[name] = "on"
            else:
                data[name] = value or ""
        data.update(changes)
        return data

    def test_list_page_opens_the_settings_form(self):
        self.assertRedirects(self.client.get("/admin/services/sitesettings/"), self.url)

    def test_form_is_simple(self):
        response = self.client.get(self.url)
        self.assertContains(response, "<h1>Site settings</h1>", html=True)
        self.assertContains(response, 'name="_save"')
        self.assertNotContains(response, 'name="_continue"')
        self.assertNotContains(response, "historylink")
        self.assertNotContains(response, "deletelink")
        self.assertContains(response, "Search engine description")

    def test_save_stays_on_the_page(self):
        response = self.client.post(
            self.url, self._form_data(company_name="Muzira Consultancy", _save="Save"), follow=True,
        )
        self.assertRedirects(response, self.url)
        self.assertContains(response, "Settings saved.")
        self.assertEqual(SiteSettings.objects.get().company_name, "Muzira Consultancy")

    def test_logo_preview_is_shown(self):
        SiteSettings.objects.update_or_create(pk=1, defaults={"logo": "site/brand.webp"})
        self.assertContains(self.client.get(self.url), 'class="image-preview" src="/media/site/brand.webp"')

    def test_dashboard_links_to_settings_and_admin(self):
        response = self.client.get("/dashboard/")
        self.assertContains(response, 'href="/admin/services/sitesettings/">Site settings')
        self.assertContains(response, 'href="/admin/">Admin panel')

    def test_no_theme_toggle_or_dark_mode_anywhere_in_admin(self):
        pages = ["/admin/", self.url, "/admin/services/page/add/", "/admin/password_change/"]
        for url in pages:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "theme-toggle")
                self.assertNotContains(response, "Toggle theme")
                self.assertNotContains(response, "dark_mode.css")
                self.assertNotContains(response, "admin/js/theme.js")
        self.client.logout()
        self.assertNotContains(self.client.get("/admin/login/"), "theme-toggle")


class CoursesServiceTests(TestCase):
    def test_courses_service_is_listed(self):
        service = Service.objects.get(url="/courses/")
        self.assertEqual(service.name, "Muzira Courses")
        response = self.client.get("/")
        self.assertContains(response, 'href="/courses/"')
        self.assertContains(response, "testserver/courses/")  # full address on the tile
