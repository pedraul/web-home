from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .context_processors import get_site_settings
from .models import Page


class BuiltinPagesSitemap(Sitemap):
    changefreq = "monthly"

    def items(self):
        site = get_site_settings()
        names = ["home"]
        names += [name for name in ("about", "contact", "support") if getattr(site, f"show_{name}_page")]
        return names

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "home" else 0.6


class WebsitePagesSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.6

    def items(self):
        return Page.objects.filter(is_published=True)

    def lastmod(self, page):
        return page.updated_at


SITEMAPS = {"builtin": BuiltinPagesSitemap, "pages": WebsitePagesSitemap}
