from django import forms
from django.contrib import admin, messages
from django.contrib.admin.widgets import AdminFileWidget
from django.db import models
from django.shortcuts import redirect
from django.utils.html import format_html

from .context_processors import get_site_settings
from .models import ContactMessage, FaqItem, HeroSlide, Page, PageSection, Service, SiteSettings


admin.site.site_header = "Muzira Administration"
admin.site.site_title = "Muzira Admin"
admin.site.index_title = "Administration"


class ImagePreviewWidget(AdminFileWidget):
    """The standard admin file input, with a thumbnail of the current picture above it."""

    def render(self, name, value, attrs=None, renderer=None):
        html = super().render(name, value, attrs, renderer)
        if value and getattr(value, "url", None):
            return format_html('<img class="image-preview" src="{}" alt="">{}', value.url, html)
        return html


class ImagePreviewMixin:
    formfield_overrides = {models.ImageField: {"widget": ImagePreviewWidget}}


class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = "__all__"
        labels = {
            "meta_description": "Search engine description",
            "contact_email": "Email",
            "contact_phone": "Phone",
            "office_address": "Address",
            "office_hours": "Opening hours",
            "about_intro": "Introduction",
            "about_heading": "Story heading",
            "about_body": "Story",
            "contact_intro": "Introduction",
            "support_intro": "Introduction",
            "show_about_page": "Show the About page",
            "show_contact_page": "Show the Contact page",
            "show_support_page": "Show the Support page",
        }
        help_texts = {
            "logo": "Leave empty to use the built-in Muzira logo.",
            "meta_description": "Shown in Google results and link previews.",
            "contact_email": "Contact form messages are sent here.",
            "ticker_text": "Scrolls across the home page. One phrase per line.",
            "about_intro": "Also shown in the footer.",
            "about_body": "Leave an empty line between paragraphs.",
            "show_about_page": "",
            "show_contact_page": "",
            "show_support_page": "",
        }
        widgets = {
            "meta_description": forms.Textarea(attrs={"rows": 2}),
            "ticker_text": forms.Textarea(attrs={"rows": 4}),
            "about_intro": forms.Textarea(attrs={"rows": 2}),
            "about_body": forms.Textarea(attrs={"rows": 8}),
            "contact_intro": forms.Textarea(attrs={"rows": 2}),
            "support_intro": forms.Textarea(attrs={"rows": 2}),
        }


@admin.register(SiteSettings)
class SiteSettingsAdmin(ImagePreviewMixin, admin.ModelAdmin):
    """One settings record: the list view opens it directly and Save stays on the page."""

    form = SiteSettingsForm
    fieldsets = [
        ("General", {"fields": ("company_name", "logo", "meta_description")}),
        ("Contact details", {
            "description": "Shown in the footer and on the Contact page.",
            "fields": ("contact_email", "contact_phone", "office_address", "office_hours"),
        }),
        ("Social media", {
            "description": "Paste the full link to each profile. Empty ones are hidden.",
            "fields": (
                ("facebook_url", "instagram_url"), ("x_url", "linkedin_url"),
                ("youtube_url", "tiktok_url"), "whatsapp_url",
            ),
        }),
        ("Home page", {"fields": ("ticker_text",)}),
        ("About page", {"fields": ("show_about_page", "about_intro", "about_heading", "about_body")}),
        ("Contact page", {"fields": ("show_contact_page", "contact_intro")}),
        ("Support page", {"fields": ("show_support_page", "support_intro")}),
        ("Online courses", {
            "description": "Where students pay for paid courses. Confirm payments under Online courses → Enrollments.",
            "fields": ("payment_number", "payment_name", "instructor_share"),
        }),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        return redirect("admin:services_sitesettings_change", get_site_settings().pk)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = {
            **(extra_context or {}),
            "title": "Site settings",
            "subtitle": None,
            "show_save_and_continue": False,
        }
        return super().change_view(request, object_id, form_url, extra_context)

    def response_change(self, request, obj):
        self.message_user(request, "Settings saved.", messages.SUCCESS)
        return redirect(request.path)


@admin.register(Service)
class ServiceAdmin(ImagePreviewMixin, admin.ModelAdmin):
    list_display = ("name", "category", "status", "is_published", "display_order")
    list_editable = ("status", "is_published", "display_order")
    list_filter = ("is_published", "status", "category")
    search_fields = ("name", "description", "category")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(HeroSlide)
class HeroSlideAdmin(ImagePreviewMixin, admin.ModelAdmin):
    list_display = ("title", "has_photo", "is_published", "display_order")
    list_editable = ("is_published", "display_order")

    @admin.display(boolean=True, description="photo")
    def has_photo(self, obj):
        return bool(obj.image)


class PageSectionInline(ImagePreviewMixin, admin.StackedInline):
    model = PageSection
    extra = 1
    fields = (
        "heading", "body", ("image", "image_position"),
        ("button_label", "button_url"), ("background", "display_order"),
    )


@admin.register(Page)
class PageAdmin(ImagePreviewMixin, admin.ModelAdmin):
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
