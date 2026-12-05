"""Everything the student dashboard shows, as one JSON-ready dict for the signed-in student."""
from collections import defaultdict
from datetime import timedelta

from django.db.models import Avg, Count, Q
from django.utils import timezone

from services.context_processors import get_site_settings

from .learning import next_unlock_date, notify, progress_index, unlocked_sections
from .models import (
    CATEGORIES, Announcement, Certificate, Course, CourseRating, Enrollment, Lesson, LessonCompletion,
    Notification, Question, QuizAttempt, Section, StudyDay, Submission,
)


def initials(name):
    return "".join(part[0] for part in name.split()[:2]).upper() or "?"


def display_name(user):
    return user.get_full_name().strip() or user.email or user.get_username()


def fmt_date(d):
    return f"{d:%b} {d.day}, {d.year}"


def human_when(dt):
    now = timezone.now()
    seconds = (now - dt).total_seconds()
    if seconds < 60:
        return "Just now"
    if seconds < 3600:
        return f"{int(seconds // 60)} min ago"
    if seconds < 86400 and timezone.localtime(dt).date() == timezone.localdate():
        return f"{int(seconds // 3600)} h ago"
    days = (timezone.localdate() - timezone.localtime(dt).date()).days
    if days <= 1:
        return "Yesterday"
    if days < 7:
        return f"{days} days ago"
    d = timezone.localtime(dt).date()
    return f"{d:%b} {d.day}" if d.year == timezone.localdate().year else fmt_date(d)


def due_label(days):
    if days < 0:
        return "overdue"
    return "due today" if days == 0 else "due tomorrow" if days == 1 else f"due in {days} days"


def course_structure(courses):
    """Sections and lessons for the given courses, in course order: {course_id: [lessons]}."""
    ids = [c.id for c in courses]
    sections = defaultdict(list)
    for s in Section.objects.filter(course_id__in=ids).order_by("order", "id"):
        sections[s.course_id].append(s)
    lessons_by_section = defaultdict(list)
    for lesson in Lesson.objects.filter(section__course_id__in=ids).order_by("order", "id"):
        lessons_by_section[lesson.section_id].append(lesson)
    question_counts = dict(
        Question.objects.filter(lesson__section__course_id__in=ids)
        .values("lesson").annotate(n=Count("id")).values_list("lesson", "n")
    )
    ordered, payload = {}, {}
    for course in courses:
        flat, secs = [], []
        for si, section in enumerate(sections[course.id]):
            items = []
            for lesson in lessons_by_section[section.id]:
                lesson.section_index = si
                lesson.index = len(flat)
                flat.append(lesson)
                item = {
                    "id": lesson.id, "type": lesson.kind, "title": lesson.title,
                    "dur": lesson.duration_label(question_counts.get(lesson.id, 0)),
                }
                if lesson.kind == Lesson.QUIZ:
                    item["pass"] = lesson.pass_mark
                items.append(item)
            secs.append({"title": section.title, "lessons": items})
        ordered[course.id], payload[course.id] = flat, secs
    return ordered, payload


def build_state(user, invited=(), preview=()):
    """`invited`: private courses the student opened an invite link for.
    `preview`: courses an instructor is previewing as a learner (shown even as drafts).
    """
    today = timezone.localdate()
    site = get_site_settings()

    enrollments = {e.course_id: e for e in Enrollment.objects.filter(user=user)}
    courses = list(
        Course.objects.filter(
            Q(is_published=True, is_private=False) | Q(is_published=True, pk__in=list(invited))
            | Q(pk__in=list(preview))
            | Q(pk__in=list(enrollments))
        )
        .select_related("instructor").order_by("display_order", "title")
    )
    lessons_of, sections_of = course_structure(courses)
    learners = dict(
        Enrollment.objects.filter(status=Enrollment.ACTIVE).values("course")
        .annotate(n=Count("id")).values_list("course", "n")
    )
    ratings = {
        row["course"]: row for row in CourseRating.objects.values("course").annotate(avg=Avg("stars"), n=Count("id"))
    }
    my_ratings = dict(CourseRating.objects.filter(user=user).values_list("course", "stars"))

    course_list = []
    for c in courses:
        r = ratings.get(c.id)
        course_list.append({
            "id": c.id, "title": c.title, "instructor": c.instructor.name, "cat": c.category,
            "hours": c.hours, "level": c.level, "price": c.price,
            "rating": round(r["avg"], 1) if r else None, "ratings": r["n"] if r else 0,
            "learners": learners.get(c.id, 0), "icon": c.icon, "g": [c.color_from, c.color_to],
            "desc": c.description, "sections": sections_of[c.id],
            "cover": c.cover.url if c.cover else "", "certificate": c.has_certificate, "qa": c.allow_questions,
            "lang": c.language,
            "isNew": bool(c.published_at and c.published_at >= timezone.now() - timedelta(days=30)),
            "published": c.published_at.isoformat() if c.published_at else "",
        })

    # Progress, tasks and certificates for active enrollments
    done_ids = defaultdict(set)
    for enrollment_id, lesson_id in LessonCompletion.objects.filter(enrollment__user=user).values_list(
        "enrollment_id", "lesson_id"
    ):
        done_ids[enrollment_id].add(lesson_id)

    attempts = defaultdict(list)
    for a in QuizAttempt.objects.filter(user=user).order_by("created_at"):
        attempts[a.lesson_id].append(a)
    submissions = {}
    for s in Submission.objects.filter(user=user).order_by("submitted_at"):
        submissions[s.lesson_id] = s  # latest wins

    progress, pending, tasks, drip = {}, [], [], {}
    for course_id, enrollment in enrollments.items():
        if course_id not in lessons_of:
            continue
        if enrollment.status != Enrollment.ACTIVE:
            pending.append(course_id)
            continue
        lessons = lessons_of[course_id]
        idx = progress_index(lessons, done_ids[enrollment.id])
        progress[course_id] = idx
        current_section = lessons[min(idx, len(lessons) - 1)].section_index if lessons else 0
        opened = unlocked_sections(enrollment)
        if opened is not None:  # weekly release: later sections stay locked until their date
            drip[course_id] = {"unlocked": opened, "next": next_unlock_date(enrollment).isoformat()}
            current_section = min(current_section, opened - 1)
        started = timezone.localtime(enrollment.activated_at or enrollment.enrolled_at).date()
        for lesson in lessons:
            if not lesson.is_task:
                continue
            tried = attempts.get(lesson.id) or submissions.get(lesson.id)
            if lesson.section_index > current_section and not tried:
                continue  # not reached yet
            if opened is not None and lesson.section_index >= opened:
                continue  # not released yet
            task = {
                "id": lesson.id, "type": lesson.kind, "title": lesson.title, "course": course_id,
                "due": (started + timedelta(days=lesson.due_days)).isoformat() if lesson.due_days else None,
                "status": "todo", "score": None, "submitted": "", "brief": lesson.brief,
            }
            if lesson.kind == Lesson.QUIZ:
                tries = attempts.get(lesson.id, [])
                passed = [a for a in tries if a.passed]
                if passed:
                    task.update(status="graded", score=max(a.score for a in passed))
                elif tries:
                    task["lastScore"] = tries[-1].score
            elif lesson.id in submissions:
                sub = submissions[lesson.id]
                task.update(status=sub.status, score=sub.score, feedback=sub.feedback,
                            submitted=fmt_date(timezone.localtime(sub.submitted_at).date()))
                if sub.resubmit_requested:
                    task.update(score=None, resubmit=True)
            tasks.append(task)

            # One reminder per task when the deadline is close
            if task["status"] == "todo" and task["due"]:
                days = (started + timedelta(days=lesson.due_days) - today).days
                if 0 <= days <= 3:
                    course = next(c for c in courses if c.id == course_id)
                    notify(
                        user, f"**{lesson.title}** is {due_label(days)}", detail=course.title, icon="clock",
                        link=f"quiz/{lesson.id}" if lesson.kind == Lesson.QUIZ else "tasks",
                        key=f"due-{lesson.id}-{task['due']}",
                    )

    certs = {
        cert.enrollment.course_id: {
            "id": cert.code, "date": fmt_date(timezone.localtime(cert.issued_at).date()), "grade": cert.grade,
        }
        for cert in Certificate.objects.filter(enrollment__user=user).select_related("enrollment")
    }

    # Learning activity: minutes per day for the last 7 days, and the 7 days before
    minutes = dict(
        StudyDay.objects.filter(user=user, date__gt=today - timedelta(days=60)).values_list("date", "minutes")
    )
    activity = []
    for back in range(6, -1, -1):
        d = today - timedelta(days=back)
        label = "Today" if back == 0 else f"{d:%a}"
        full = f"Today, {d:%b} {d.day}" if back == 0 else f"{d:%A}, {d:%b} {d.day}"
        activity.append({"label": label, "full": full, "value": minutes.get(d, 0)})
    prev_week = sum(minutes.get(today - timedelta(days=back), 0) for back in range(7, 14))
    studied_today = minutes.get(today, 0) > 0
    streak, d = 0, today if studied_today else today - timedelta(days=1)
    while minutes.get(d, 0) > 0:
        streak, d = streak + 1, d - timedelta(days=1)

    active_ids = list(progress)
    open_courses = [
        e for e in enrollments.values()
        if e.course_id in progress and progress[e.course_id] < len(lessons_of[e.course_id])
    ]
    last = max(open_courses, key=lambda e: e.last_opened_at or e.activated_at or e.enrolled_at, default=None)

    notifications = list(Notification.objects.filter(user=user)[:20])
    announcements = (
        Announcement.objects.filter(is_published=True, created_at__lte=timezone.now())
        .filter(
            Q(course__isnull=True, author__isnull=True)  # everyone
            | Q(course_id__in=active_ids)
            | Q(course__isnull=True, author__courses__in=active_ids)  # all of an instructor's learners
        ).distinct().select_related("author", "course")[:5]
    )

    name = display_name(user)
    return {
        "today": today.isoformat(),
        "student": {
            "name": name, "first": user.first_name or name.split()[0], "initials": initials(name),
            "email": user.email, "firstName": user.first_name, "lastName": user.last_name,
        },
        "categories": [c for c, _ in CATEGORIES],
        "courses": course_list,
        "progress": progress,
        "pending": pending,
        "drip": drip,
        "myRatings": my_ratings,
        "certs": certs,
        "tasks": tasks,
        "activity": activity,
        "prevWeek": prev_week,
        "streak": streak,
        "studiedToday": studied_today,
        "lastCourse": last.course_id if last else None,
        "notifications": [
            {"id": n.id, "message": n.message, "detail": n.detail, "icon": n.icon, "link": n.link,
             "body": n.body, "read": n.is_read, "when": human_when(n.created_at)}
            for n in notifications
        ],
        "announcements": [
            {"title": a.title, "body": a.body, "when": human_when(a.created_at),
             "author": a.author.name if a.author else site.company_name,
             "course": a.course.title if a.course else ""}
            for a in announcements
        ],
        "payment": {"number": site.payment_number or site.contact_phone, "name": site.payment_name or site.company_name},
    }
