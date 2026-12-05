from .models import Page, Service, SiteSettings


def get_site_settings():
    settings, _ = SiteSettings.objects.get_or_create(pk=1)
    return settings


def site_content(request):
    # Querysets are lazy: pages that don't show menus (e.g. the admin) never query them.
    menu_pages = Page.objects.filter(is_published=True).only("title", "slug", "menu_label", "menu")
    return {
        "site_settings": get_site_settings(),
        "footer_services": Service.objects.filter(is_published=True).only("name", "url", "color", "description"),
        "header_pages": menu_pages.filter(menu="header"),
        "footer_pages": menu_pages.exclude(menu="hidden"),
    }
