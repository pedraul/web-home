"""Show which courses learners can see, and the reason when one is hidden.

    python manage.py check_courses
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.models import Count, Q

from academy.models import Course, Enrollment


def visibility(course):
    """(visible, explanation) for one course, using the same rule as the student dashboard."""
    if not course.is_published:
        return False, "draft: open it in the instructor dashboard and press Publish"
    if course.is_private:
        return False, "private: only people with the invite link can join (turn off Private in Course settings)"
    return True, "every signed-in learner sees it in Browse Courses"


class Command(BaseCommand):
    help = "List every course with whether learners can see it, and why not."

    def handle(self, *args, **options):
        out = self.stdout
        executor = MigrationExecutor(connection)
        pending = executor.migration_plan(executor.loader.graph.leaf_nodes())
        if pending:
            out.write(self.style.ERROR(
                f"{len(pending)} database update(s) not applied yet. Run: python manage.py migrate"
            ))
            return

        learners = get_user_model().objects.filter(is_active=True, is_staff=False, is_superuser=False).count()
        out.write(f"Learner accounts: {learners}")

        courses = (
            Course.objects.select_related("instructor")
            .annotate(
                lesson_count=Count("sections__lessons", distinct=True),
                learner_count=Count("enrollments", filter=Q(enrollments__status=Enrollment.ACTIVE), distinct=True),
            )
            .order_by("-is_published", "display_order", "title")
        )
        if not courses:
            out.write("No courses yet.")
            return

        shown = 0
        for course in courses:
            visible, why = visibility(course)
            shown += visible
            label = self.style.SUCCESS("VISIBLE") if visible else self.style.WARNING("HIDDEN ")
            out.write(f"{label}  #{course.pk} {course.title}  ({course.instructor.name})")
            out.write(
                f"          {why}. {course.lesson_count} lesson(s), {course.learner_count} learner(s)."
            )
        out.write(f"{shown} of {len(courses)} course(s) visible to learners.")
