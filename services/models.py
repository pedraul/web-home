from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models
from django.urls import Resolver404, resolve, reverse
from django.utils.text import slugify

from .images import to_webp


TILE_COLORS = [
    ("#b8f5d0", "Mint"),
    ("#ffd66b", "Sun"),
    ("#9fd0ff", "Sky"),
    ("#ffb3c7", "Rose"),
    ("#d6c2ff", "Lilac"),
    ("#ffc89e", "Peach"),
    ("#c9f0ff", "Ice"),
]


def optimize_new_upload(field, kind):
    """Convert a freshly uploaded picture to a resized WebP before it is stored."""
    if field and not field._committed:
        try:
            to_webp(field, kind)
        except ValueError:
            pass  # keep the original file if Pillow cannot convert it


class SiteSettings(models.Model):
    company_name = models.CharField(max_length=100, default="Nexora")
    meta_description = models.CharField(
        max_length=200,
        default="Find the service you need and open it directly.",
    )
    logo = models.ImageField(
        upload_to="site/",
        blank=True,
        help_text="Optional. Leave empty to use the built-in muzira logo.",
    )
    ticker_text = models.TextField(
        "moving text",
        max_length=1000,
        default=(
            "One front door to every service\n"
            "Open any service in one tap\n"
            "Real help when you need it\n"
            "Built to keep your work moving"
        ),
        help_text="One phrase per line. These scroll across the home page.",
    )
    about_intro = models.CharField(
        max_length=240,
        default=(
            "One company, several focused services. Each service has its own team "
            "and its own website; the portal keeps them easy to find."
        ),
    )
    about_heading = models.CharField(max_length=80, default="What we do")
    about_body = models.TextField(
        max_length=1500,
        default=(
            "We provide business software and support services to small and "
            "mid-sized organisations. We built separate tools for separate jobs, "
            "so each one stays simple.\n\n"
            "This portal is the single address customers and staff need to remember."
        ),
    )
    contact_intro = models.CharField(
        max_length=240,
        default="Questions about a service, pricing or partnerships. We reply within one working day.",
    )
    contact_email = models.EmailField(
        default="hello@nexora.example",
        help_text="Shown on the site and receives contact form messages.",
    )
    contact_phone = models.CharField(max_length=40, blank=True, default="+27 21 555 0142")
    office_address = models.CharField(max_length=200, blank=True, default="12 Loop Street, Cape Town, 8001")
    office_hours = models.CharField(max_length=80, blank=True, default="Mon–Fri, 08:00–17:00")
    facebook_url = models.URLField("Facebook", blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    x_url = models.URLField("X (Twitter)", blank=True)
    linkedin_url = models.URLField("LinkedIn", blank=True)
    youtube_url = models.URLField("YouTube", blank=True)
    tiktok_url = models.URLField("TikTok", blank=True)
    whatsapp_url = models.URLField(
        "WhatsApp",
        blank=True,
        help_text="Use the wa.me format, e.g. https://wa.me/250788000000",
    )
    support_intro = models.CharField(
        max_length=240,
        default=(
            "Most answers are here. For an account problem inside a service, use "
            "that service’s own help page."
        ),
    )
    payment_number = models.CharField(
        "Mobile Money number", max_length=40, blank=True,
        help_text="Students send paid course fees here. Leave empty to use the contact phone.",
    )
    payment_name = models.CharField(
        "Mobile Money account name", max_length=100, blank=True,
        help_text="Name registered on the Mobile Money account. Defaults to the company name.",
    )
    instructor_share = models.PositiveSmallIntegerField(
        "instructor share (%)", default=80,
        help_text="Part of each paid course sale shown to instructors as their earnings.",
    )
    show_about_page = models.BooleanField(
        "show the About page", default=True,
        help_text="Untick to remove the About page from the website and its menus.",
    )
    show_contact_page = models.BooleanField(
        "show the Contact page", default=True,
        help_text="Untick to remove the Contact page (and its form) from the website and its menus.",
    )
    show_support_page = models.BooleanField(
        "show the Support page", default=True,
        help_text="Untick to remove the Support page from the website and its menus.",
    )

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        optimize_new_upload(self.logo, "logo")
        super().save(*args, **kwargs)

    @property
    def initials(self):
        return initials(self.company_name)

    SOCIAL_NETWORKS = [
        ("facebook", "Facebook"),
        ("instagram", "Instagram"),
        ("x", "X"),
        ("linkedin", "LinkedIn"),
        ("youtube", "YouTube"),
        ("tiktok", "TikTok"),
        ("whatsapp", "WhatsApp"),
    ]

    @property
    def social_links(self):
        return [
            {"key": key, "label": label, "url": getattr(self, f"{key}_url")}
            for key, label in self.SOCIAL_NETWORKS
            if getattr(self, f"{key}_url")
        ]

    @property
    def ticker_lines(self):
        return [line.strip() for line in self.ticker_text.splitlines() if line.strip()]


class HeroSlide(models.Model):
    title = models.CharField(max_length=80)
    caption = models.CharField(max_length=160, blank=True)
    image = models.ImageField(
        upload_to="slides/",
        blank=True,
        help_text="Wide photo, at least 1600×700. Leave empty to use a built-in illustration.",
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "home page slide"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        optimize_new_upload(self.image, "slide")
        super().save(*args, **kwargs)


def validate_service_url(value):
    """A service opens either another website (http/https) or a page of this site (/path/)."""
    if value.startswith("/") and not value.startswith("//"):
        return
    URLValidator(schemes=["http", "https"])(value)


def initials(name):
    return "".join(word[0] for word in name.split())[:2].upper()


class Service(models.Model):
    STATUS_CHOICES = [
        ("online", "Online"),
        ("maintenance", "Maintenance"),
        ("offline", "Offline"),
    ]

    name = models.CharField(max_length=80)
    slug = models.SlugField(unique=True, blank=True)
    category = models.CharField(max_length=40, default="General")
    description = models.TextField(max_length=200)
    url = models.CharField(
        "service URL",
        max_length=200,
        validators=[validate_service_url],
        help_text="A full web address (https://…) or a page on this site, such as /courses/.",
    )
    image = models.ImageField(upload_to="services/", blank=True, help_text="Optional picture shown on the service tile.")
    color = models.CharField("tile colour", max_length=7, choices=TILE_COLORS, default=TILE_COLORS[0][0])
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="online")
    is_published = models.BooleanField("publish on the portal", default=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "name"]

    def __str__(self):
        return self.name

    @property
    def initials(self):
        return initials(self.name)

    @property
    def is_internal(self):
        return self.url.startswith("/")

    @property
    def display_url(self):
        return self.url.split("://", 1)[-1]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:40] or "service"
            slug, n = base, 2
            while Service.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        optimize_new_upload(self.image, "service")
        super().save(*args, **kwargs)


class FaqItem(models.Model):
    question = models.CharField(max_length=200)
    answer = models.TextField(max_length=1000)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "support question"

    def __str__(self):
        return self.question


# Addresses Django does not route but the web server does (PythonAnywhere maps /static/).
RESERVED_PAGE_SLUGS = {"static", "media", "admin", "dashboard"}


def validate_page_slug(value):
    """A page address must not clash with a built-in address such as /about/ or /admin/."""
    if value in RESERVED_PAGE_SLUGS:
        raise ValidationError(f"“/{value}/” is used by the website itself. Choose another address.")
    try:
        match = resolve(f"/{value}/")
    except Resolver404:
        return
    if match.url_name != "page":
        raise ValidationError(f"“/{value}/” is used by the website itself. Choose another address.")


def validate_link(value):
    """Accept web links, site paths, anchors, email and phone links; reject anything else."""
    allowed = ("http://", "https://", "/", "#", "mailto:", "tel:")
    if not value.strip().lower().startswith(allowed):
        raise ValidationError("Use a full web address (https://…), a site path (/contact/), mailto: or tel:.")
    if value.startswith("//"):
        raise ValidationError("Use a full web address starting with https://")


class Page(models.Model):
    MENU_CHOICES = [
        ("header", "Top menu and footer"),
        ("footer", "Footer only"),
        ("hidden", "No menu (reach it by its link)"),
    ]

    title = models.CharField(max_length=80)
    slug = models.SlugField(
        "web address",
        max_length=60,
        unique=True,
        blank=True,
        validators=[validate_page_slug],
        help_text="The page opens at /web-address/. Leave empty to make it from the title.",
    )
    menu_label = models.CharField(
        max_length=30, blank=True,
        help_text="Optional shorter name for menus. Defaults to the title.",
    )
    intro = models.CharField(
        "introduction", max_length=240, blank=True,
        help_text="One or two sentences shown under the title.",
    )
    hero_image = models.ImageField(
        "header picture", upload_to="pages/", blank=True,
        help_text="Optional wide picture shown at the top of the page.",
    )
    meta_description = models.CharField(
        "search engine description", max_length=160, blank=True,
        help_text="Shown in Google results and link previews. Defaults to the introduction.",
    )
    menu = models.CharField("show in", max_length=10, choices=MENU_CHOICES, default="header")
    display_order = models.PositiveSmallIntegerField(
        default=0, help_text="Lower numbers come first in the menus.",
    )
    is_published = models.BooleanField(
        "published", default=True,
        help_text="Untick to hide the page from visitors. Staff can still preview it.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]
        verbose_name = "website page"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("page", args=[self.slug])

    @property
    def nav_label(self):
        return self.menu_label or self.title

    @property
    def description(self):
        return self.meta_description or self.intro

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:50] or "page"
            slug, n = base, 2
            while (
                Page.objects.filter(slug=slug).exclude(pk=self.pk).exists()
                or _slug_is_reserved(slug)
            ):
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        optimize_new_upload(self.hero_image, "slide")
        super().save(*args, **kwargs)


def _slug_is_reserved(slug):
    try:
        validate_page_slug(slug)
    except ValidationError:
        return True
    return False


class PageSection(models.Model):
    IMAGE_POSITIONS = [
        ("right", "Right of the text"),
        ("left", "Left of the text"),
        ("full", "Full width, under the text"),
    ]
    BACKGROUNDS = [
        ("plain", "Plain"),
        ("soft", "Light grey"),
        ("brand", "Brand colour"),
    ]

    page = models.ForeignKey(Page, related_name="sections", on_delete=models.CASCADE)
    heading = models.CharField(max_length=120, blank=True)
    body = models.TextField(
        "text", max_length=5000, blank=True,
        help_text=(
            "Leave an empty line between paragraphs. Start lines with “- ” to make a "
            "bulleted list. Web addresses become links automatically."
        ),
    )
    image = models.ImageField("picture", upload_to="pages/", blank=True)
    image_position = models.CharField(
        "picture position", max_length=5, choices=IMAGE_POSITIONS, default="right",
    )
    button_label = models.CharField(max_length=40, blank=True)
    button_url = models.CharField(
        "button link", max_length=300, blank=True, validators=[validate_link],
        help_text="For example https://example.com, /contact/ or mailto:hello@example.com",
    )
    background = models.CharField(max_length=5, choices=BACKGROUNDS, default="plain")
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = "section"

    def __str__(self):
        return self.heading or f"Section {self.display_order}"

    def clean(self):
        if bool(self.button_label) != bool(self.button_url):
            raise ValidationError("Fill in both the button label and the button link, or neither.")
        if not (self.heading or self.body or self.image):
            raise ValidationError("A section needs a heading, some text or a picture.")

    @property
    def is_external_link(self):
        return self.button_url.startswith(("http://", "https://"))

    def save(self, *args, **kwargs):
        optimize_new_upload(self.image, "page")
        super().save(*args, **kwargs)


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    service = models.CharField(max_length=80, default="General enquiry")
    message = models.TextField(max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    is_handled = models.BooleanField("handled", default=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.service}"
