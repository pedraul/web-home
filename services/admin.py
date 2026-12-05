from django.contrib import admin, messages
from django.utils.html import format_html

from .models import ContactMessage, FaqItem, HeroSlide, Page, PageSection, Service, SiteSettings


admin.site.site_header = "Muzira Administration"
admin.site.site_title = "Muzira Admin"
admin.site.index_title = "Administration"


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Company", {"fields": ("company_name", "logo", "meta_description")}),
        ("Home page", {"fields": ("ticker_text",)}),
        ("About page content", {
            "description": "Edit the heading, introduction and main story shown on the About page.",
            "fields": ("about_intro", "about_heading", "about_body"),
        }),
        ("Contact page content", {
            "description": "Edit the Contact page introduction, email, phone, address and opening hours.",
            "fields": ("contact_intro", "contact_email", "contact_phone", "office_address", "office_hours"),
        }),
        ("Support page content", {
            "description": "Edit the introduction shown at the top of the Support page.",
            "fields": ("support_intro",),
        }),
        ("Built-in pages", {
            "description": "Switch the built-in pages on or off. Add your own pages under “Website pages”.",
            "fields": ("show_about_page", "show_contact_page", "show_support_page"),
        }),
        ("Social media", {
            "description": "Paste the full link to each profile. Empty ones are hidden in the footer.",
            "fields": ("facebook_url", "instagram_url", "x_url", "linkedin_url", "youtube_url", "tiktok_url", "whatsapp_url"),
        }),
    ]

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "status", "is_published", "display_order")
    list_editable = ("status", "is_published", "display_order")
    list_filter = ("is_published", "status", "category")
    search_fields = ("name", "description", "category")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ("title", "has_photo", "is_published", "display_order")
    list_editable = ("is_published", "display_order")

    @admin.display(boolean=True, description="photo")
    def has_photo(self, obj):
        return bool(obj.image)


class PageSectionInline(admin.StackedInline):
    model = PageSection
    extra = 1
    fields = (
        "heading", "body", ("image", "image_position"),
        ("button_label", "button_url"), ("background", "display_order"),
    )


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "web_address", "menu", "is_published", "display_order", "updated_at")
    list_editable = ("menu", "is_published", "display_order")
    list_filter = ("is_published", "menu")
    search_fields = ("title", "intro", "sections__heading", "sections__body")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PageSectionInline]
    actions = ["publish_pages", "unpublish_pages"]
    fieldsets = [
        (None, {"fields": ("title", "intro", "hero_image")}),
        ("Menu and address", {
            "fields": ("menu", "menu_label", "slug", "display_order", "is_published"),
        }),
        ("Search engines", {"fields": ("meta_description",), "classes": ("collapse",)}),
    ]

    @admin.display(description="address", ordering="slug")
    def web_address(self, obj):
        url = obj.get_absolute_url()
        return format_html('<a href="{}" target="_blank" rel="noopener">{}</a>', url, url)

    @admin.action(description="Publish selected pages")
    def publish_pages(self, request, queryset):
        count = queryset.update(is_published=True)
        self.message_user(request, f"Published {count} page(s).", messages.SUCCESS)

    @admin.action(description="Hide selected pages (move to drafts)")
    def unpublish_pages(self, request, queryset):
        count = queryset.update(is_published=False)
        self.message_user(request, f"Moved {count} page(s) to drafts.", messages.SUCCESS)


@admin.register(FaqItem)
class FaqItemAdmin(admin.ModelAdmin):
    list_display = ("question", "is_published", "display_order")
    list_editable = ("is_published", "display_order")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "service", "created_at", "is_handled")
    list_editable = ("is_handled",)
    list_filter = ("is_handled", "service")
    search_fields = ("name", "email", "message")
    readonly_fields = ("name", "email", "service", "message", "created_at")

    def has_add_permission(self, request):
        return False
