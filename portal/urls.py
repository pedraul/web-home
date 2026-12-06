from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve


urlpatterns = [
    path("admin/", admin.site.urls),
    # Uploaded files (logo, slides, service pictures, course uploads).
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
    # Online courses (student dashboard). Before the site pages, whose /<slug>/ matches anything.
    path("courses/", include("academy.urls")),
    path("", include("services.urls")),
]
