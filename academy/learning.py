"""Course progress rules shared by the dashboard state, the API and the admin."""
from datetime import timedelta

from django.db.models import F
from django.utils import timezone

from .models import (
    Certificate, Enrollment, Lesson, LessonCompletion, Notification, QuizAttempt, StudyDay, Submission,
)


def notify(user, message, detail="", icon="bell", link="", key="", body=""):
    """Add a dashboard notification. With a `key`, the same notification is only created once."""
    fields = {"message": message[:240], "detail": detail[:160], "icon": icon, "link": link, "body": body}
    if key:
        obj, _ = Notification.objects.get_or_create(user=user, key=key[:80], defaults=fields)
        return obj
    return Notification.objects.create(user=user, **fields)


def log_study(user, minutes):
    """Add minutes to today's learning time (activity chart and streak)."""
    minutes = int(minutes or 0)
    if minutes <= 0:
        return
    day, created = StudyDay.objects.get_or_create(
        user=user, date=timezone.localdate(), defaults={"minutes": minutes},
    )
    if not created:
        StudyDay.objects.filter(pk=day.pk).update(minutes=F("minutes") + minutes)


def progress_index(lessons, done_ids):
    """Index of the first lesson not yet completed: earlier lessons are done, later ones locked."""
    for i, lesson in enumerate(lessons):
        if lesson.id not in done_ids:
            return i
    return len(lessons)


def enrollment_progress(enrollment, lessons=None):
    lessons = enrollment.course.ordered_lessons() if lessons is None else lessons
    done = set(enrollment.completions.values_list("lesson_id", flat=True))
    return progress_index(lessons, done), lessons


def lesson_requirement_met(user, lesson):
    """Quizzes must be passed and assignments handed in before they count as complete."""
    if lesson.kind == Lesson.QUIZ:
        return QuizAttempt.objects.filter(user=user, lesson=lesson, passed=True).exists()
    if lesson.kind == Lesson.ASSIGNMENT:
        return Submission.objects.filter(user=user, lesson=lesson).exists()
    return True


def complete_if_current(enrollment, lesson):
    """Mark `lesson` complete if it is the student's next lesson.

    Returns (completed, course_finished).
    """
    lessons = enrollment.course.ordered_lessons()
    done = set(enrollment.completions.values_list("lesson_id", flat=True))
    idx = progress_index(lessons, done)
    if idx >= len(lessons) or lessons[idx].id != lesson.id:
        return False, False
    LessonCompletion.objects.get_or_create(enrollment=enrollment, lesson=lesson)
    if lesson.kind in (Lesson.VIDEO, Lesson.READING):
        log_study(enrollment.user, lesson.minutes)
    # Lessons after this one may already be done (e.g. a lesson was inserted later).
    finished = progress_index(lessons, done | {lesson.id}) >= len(lessons)
    if finished:
        finish_course(enrollment)
    return True, finished


def finish_course(enrollment):
    """Every lesson is done: record it and issue the certificate if the course gives one."""
    if enrollment.course.has_certificate:
        return issue_certificate(enrollment)
    if not enrollment.completed_at:
        Enrollment.objects.filter(pk=enrollment.pk).update(completed_at=timezone.now())
        notify(
            enrollment.user, f"You completed **{enrollment.course.title}**", detail="Well done!",
            icon="award", link="courses", key=f"completed-{enrollment.pk}",
        )
    return None


def unlocked_sections(enrollment):
    """How many sections a weekly-release course has opened so far; None when everything is open."""
    if not enrollment.course.drip:
        return None
    start = timezone.localtime(enrollment.activated_at or enrollment.enrolled_at).date()
    return (timezone.localdate() - start).days // 7 + 1


def next_unlock_date(enrollment):
    n = unlocked_sections(enrollment)
    if n is None:
        return None
    start = timezone.localtime(enrollment.activated_at or enrollment.enrolled_at).date()
    return start + timedelta(days=7 * n)


def released(enrollment, lesson):
    """False while a weekly-release course hasn't opened the lesson's section yet."""
    n = unlocked_sections(enrollment)
    if n is None:
        return True
    section_ids = list(enrollment.course.sections.order_by("order", "id").values_list("id", flat=True))
    return section_ids.index(lesson.section_id) < n


def course_grade(enrollment):
    """Distinction, Merit or Pass from the student's best quiz scores and graded assignments."""
    lessons = Lesson.objects.filter(section__course=enrollment.course)
    scores = []
    for lesson in lessons.filter(kind=Lesson.QUIZ):
        best = lesson.attempts.filter(user=enrollment.user).order_by("-score").first()
        if best:
            scores.append(best.score)
    scores += list(
        Submission.objects.filter(user=enrollment.user, lesson__in=lessons, score__isnull=False)
        .values_list("score", flat=True)
    )
    if not scores:
        return "Pass"
    average = sum(scores) / len(scores)
    return "Distinction" if average >= 90 else "Merit" if average >= 80 else "Pass"


def issue_certificate(enrollment):
    if Certificate.objects.filter(enrollment=enrollment).exists():
        return None
    certificate = Certificate.objects.create(
        enrollment=enrollment, code=Certificate.new_code(), grade=course_grade(enrollment),
    )
    Enrollment.objects.filter(pk=enrollment.pk).update(completed_at=timezone.now())
    notify(
        enrollment.user, f"Certificate issued: **{enrollment.course.title}**",
        detail=f"Certificate ID {certificate.code}", icon="award", link="certificates",
        key=f"certificate-{enrollment.pk}",
    )
    return certificate


def activate_enrollment(enrollment):
    """Staff confirmed the payment: open the course to the student."""
    if enrollment.status == Enrollment.ACTIVE:
        return False
    enrollment.status = Enrollment.ACTIVE
    enrollment.activated_at = timezone.now()
    enrollment.amount = enrollment.course.price
    enrollment.save(update_fields=["status", "activated_at", "amount"])
    notify(
        enrollment.user, f"Payment confirmed — **{enrollment.course.title}** is ready to start",
        detail=enrollment.course.instructor.name, icon="checkc", link=f"learn/{enrollment.course_id}",
        key=f"activated-{enrollment.pk}",
    )
    return True


def notify_new_course(course):
    """A course just went live: tell every student (private courses stay quiet)."""
    if not course.is_published or course.is_private:
        return 0
    from django.contrib.auth import get_user_model

    students = get_user_model().objects.filter(is_active=True, is_staff=False).exclude(
        course_notifications__key=f"new-course-{course.pk}",
    )
    price = "Free" if course.price == 0 else f"RWF {course.price:,}"
    Notification.objects.bulk_create([
        Notification(
            user=user, message=f"New course: **{course.title}**", detail=f"{course.category} · {price}",
            icon="book", link=f"browse/{course.pk}", key=f"new-course-{course.pk}",
        )
        for user in students
    ])
    return len(students)


def notify_new_lesson(lesson):
    """Tell active students of a course that a lesson was added."""
    course = lesson.section.course
    for enrollment in course.enrollments.filter(status=Enrollment.ACTIVE).select_related("user"):
        notify(
            enrollment.user, f"New lesson added to **{course.title}**",
            detail=lesson.title, icon="video", link=f"learn/{course.pk}", key=f"new-lesson-{lesson.pk}",
        )
