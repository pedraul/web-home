from django.db import migrations
from django.db.models import Max


def add_courses_service(apps, schema_editor):
    """List the online courses (/courses/) among the portal's services."""
    Service = apps.get_model("services", "Service")
    if Service.objects.filter(url="/courses/").exists():
        return
    slug, n = "muzira-courses", 2
    while Service.objects.filter(slug=slug).exists():
        slug, n = f"muzira-courses-{n}", n + 1
    last = Service.objects.aggregate(m=Max("display_order"))["m"] or 0
    Service.objects.create(
        name="Muzira Courses", slug=slug, category="Education", url="/courses/", color="#9fd0ff",
        description="Online courses in digital skills and programming. Learn at your own pace and earn certificates.",
        status="online", is_published=True, display_order=last + 1,
    )


def remove_courses_service(apps, schema_editor):
    apps.get_model("services", "Service").objects.filter(url="/courses/").delete()


class Migration(migrations.Migration):

    dependencies = [
        ("services", "0008_course_payments_and_site_paths"),
    ]

    operations = [
        migrations.RunPython(add_courses_service, remove_courses_service),
    ]
