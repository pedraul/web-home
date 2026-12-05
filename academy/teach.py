"""Instructor dashboard: what an instructor sees, and every action they take from it."""
import csv
import json
import logging
from collections import defaultdict
from datetime import timedelta
from functools import wraps

from django import forms
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import Avg, Count, Max, Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from services.context_processors import get_site_settings

from .access import teaching_scope
from .forms import ALLOWED_UPLOADS, MAX_UPLOAD_MB
from .learning import notify, notify_new_course, notify_new_lesson, progress_index
from .models import (
    CATEGORIES, CATEGORY_STYLE, LANGUAGES, LEVELS, Announcement, Certificate, Course, CourseRating, Enrollment,
    Instructor, Lesson, LessonCompletion, LessonQuestion, LessonResource, Notification, Question, QuizAttempt,
    Section, Submission, TeacherSettings,
)
from .state import course_structure, display_name, fmt_date, human_when, initials

logger = logging.getLogger(__name__)

LESSON_TYPES = {kind for kind, _ in Lesson.KINDS}
RUBRIC = ["Understanding of the topic", "Practical application", "Use of real examples", "Clarity & presentation"]
BUCKETS = [(0, 49), (50, 59), (60, 69), (70, 79), (80, 89), (90, 100)]


def learner_status(progress, last_days, quiz):
    """Same rules as the dashboard badges: completed, inactive, at risk or on track."""
    if progress >= 100:
        return "done"
    if last_days is not None and last_days > 21:
        return "inactive"
    if (last_days is not None and last_days > 7) or (quiz is not None and quiz < 60):
        return "risk"
    return "ontrack"


# --- Access -----------------------------------------------------------------

@never_cache
@login_required(login_url="academy:login")
def dashboard(request):
    scope = teaching_scope(request.user)
    if scope is None:
        return redirect("academy:dashboard")
    request.session["academy_view"] = "teach"  # /courses/ brings instructors back here
    return render(request, "academy/instructor.html", {"state": build_teach_state(request, *scope)})


def teach_api(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Please sign in again."}, status=401)
        scope = teaching_scope(request.user)
        if scope is None:
            return JsonResponse({"error": "Only instructors can do this."}, status=403)
        request.instructor, request.teach_courses = scope
        try:
            return view(request, *args, **kwargs)
        except Http404:
            return JsonResponse({"error": "This item isn’t available to you."}, status=404)
    return wrapper


def _data(request):
    if request.content_type == "application/json":
        try:
            return json.loads(request.body or b"{}")
        except ValueError:
            return {}
    if "data" in request.POST:
        try:
            return json.loads(request.POST["data"])
        except ValueError:
            return {}
    return request.POST


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _ok(request, **extra):
    return JsonResponse({"ok": True, **extra, "state": build_teach_state(request, request.instructor, request.teach_courses)})


def _int(value, default=0, low=None, high=None):
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    if low is not None:
        number = max(low, number)
    if high is not None:
        number = min(high, number)
    return number


def _send_email(subject, body, recipients):
    """Email learners in BCC batches; failures are logged, never shown to the instructor."""
    emails = sorted({e for e in recipients if e})
    if not emails:
        return
    site = get_site_settings()
    try:
        for start in range(0, len(emails), 50):
            EmailMessage(
                subject=f"[{site.company_name}] {subject}", body=body, to=[site.contact_email],
                bcc=emails[start:start + 50],
            ).send()
    except Exception:
        logger.exception("Could not email %s learner(s): %s", len(emails), subject)


# --- Dashboard state --------------------------------------------------------

def _learner_rows(courses, lessons_of, today):
    """Every active enrollment in the given courses, with progress, quiz average and last activity."""
    ids = [c.id for c in courses]
    enrollments = list(
        Enrollment.objects.filter(course_id__in=ids, status=Enrollment.ACTIVE).select_related("user")
        .order_by("-activated_at", "-enrolled_at")
    )
    done, last_seen = defaultdict(set), {}
    for eid, lid, at in LessonCompletion.objects.filter(enrollment__in=enrollments).values_list(
        "enrollment_id", "lesson_id", "completed_at",
    ):
        done[eid].add(lid)
        last_seen[eid] = max(at, last_seen.get(eid, at))
    best, touched = {}, {}
    for a in QuizAttempt.objects.filter(lesson__section__course_id__in=ids).values(
        "user_id", "lesson_id", "score", "passed", "created_at", "lesson__section__course_id",
    ):
        key = (a["user_id"], a["lesson_id"])
        old = best.get(key)
        best[key] = (max(a["score"], old[0]) if old else a["score"], a["passed"] or (old[1] if old else False))
        ck = (a["user_id"], a["lesson__section__course_id"])
        touched[ck] = max(a["created_at"], touched.get(ck, a["created_at"]))
    for s in Submission.objects.filter(lesson__section__course_id__in=ids).values(
        "user_id", "submitted_at", "lesson__section__course_id",
    ):
        ck = (s["user_id"], s["lesson__section__course_id"])
        touched[ck] = max(s["submitted_at"], touched.get(ck, s["submitted_at"]))

    rows = []
    for e in enrollments:
        lessons = lessons_of.get(e.course_id, [])
        total = len(lessons)
        idx = progress_index(lessons, done[e.id])
        quizzes = [
            {"title": l.title, "score": best[(e.user_id, l.id)][0], "passed": best[(e.user_id, l.id)][1]}
            for l in lessons if l.kind == Lesson.QUIZ and (e.user_id, l.id) in best
        ]
        quiz_avg = round(sum(q["score"] for q in quizzes) / len(quizzes)) if quizzes else None
        moments = [e.last_opened_at, last_seen.get(e.id), touched.get((e.user_id, e.course_id)), e.activated_at or e.enrolled_at]
        last = max(m for m in moments if m)
        progress = round(idx / total * 100) if total else 0
        last_days = (today - timezone.localtime(last).date()).days
        joined = timezone.localtime(e.activated_at or e.enrolled_at).date()
        rows.append({
            "id": e.id, "name": display_name(e.user), "email": e.user.email, "course": e.course_id,
            "progress": progress, "quiz": quiz_avg, "last": last_days, "lessonsDone": min(idx, total),
            "lessonsTotal": total, "quizzes": quizzes, "joined": f"{joined:%b} {joined.day}",
            "joinedFull": fmt_date(joined), "status": learner_status(progress, last_days, quiz_avg),
            "_index": idx, "_user": e.user_id, "_completed": bool(e.completed_at),
        })
    return rows


def build_teach_state(request, instructor, course_qs):
    user = request.user
    today = timezone.localdate()
    now = timezone.now()
    site = get_site_settings()
    owner = instructor is None
    share = 100 if owner else site.instructor_share
    courses = list(course_qs.select_related("instructor").order_by("display_order", "title"))
    ids = [c.id for c in courses]
    lessons_of, _ = course_structure(courses)
    learners = _learner_rows(courses, lessons_of, today)

    ratings = {r["course"]: r for r in CourseRating.objects.filter(course_id__in=ids).values("course").annotate(avg=Avg("stars"), n=Count("id"))}
    certs = dict(Certificate.objects.filter(enrollment__course_id__in=ids).values("enrollment__course").annotate(n=Count("id")).values_list("enrollment__course", "n"))
    month_start = today.replace(day=1)
    paid = Enrollment.objects.filter(course_id__in=ids, status=Enrollment.ACTIVE, amount__gt=0)
    earned = dict(paid.filter(activated_at__date__gte=month_start).values("course").annotate(s=Sum("amount")).values_list("course", "s"))
    prev_start = (month_start - timedelta(days=1)).replace(day=1)
    earned_prev = paid.filter(activated_at__date__gte=prev_start, activated_at__date__lt=month_start).aggregate(s=Sum("amount"))["s"] or 0

    by_course = defaultdict(list)
    for row in learners:
        by_course[row["course"]].append(row)
    course_list = []
    for c in courses:
        rows = by_course[c.id]
        quiz_scores = [r["quiz"] for r in rows if r["quiz"] is not None]
        r = ratings.get(c.id)
        course_list.append({
            "id": c.id, "title": c.title, "subtitle": c.subtitle, "cat": c.category, "level": c.level,
            "lang": c.language, "status": "published" if c.is_published else "draft",
            "learners": len(rows),
            "completion": round(sum(1 for x in rows if x["_completed"]) / len(rows) * 100) if rows else 0,
            "rating": round(r["avg"], 1) if r else None, "reviews": r["n"] if r else 0, "price": c.price,
            "earnings": round(earned.get(c.id, 0) * share / 100), "updated": timezone.localtime(c.updated_at).date().isoformat(),
            "quizAvg": round(sum(quiz_scores) / len(quiz_scores)) if quiz_scores else None, "certs": certs.get(c.id, 0),
            "icon": c.icon, "g": [c.color_from, c.color_to], "cover": c.cover.url if c.cover else "",
            "lessons": len(lessons_of[c.id]), "private": c.is_private, "instructor": c.instructor.name,
            "certificate": c.has_certificate,
            "inviteUrl": request.build_absolute_uri(reverse("academy:join", args=[c.invite_code])) if c.is_private and c.invite_code else "",
        })

    # New enrollments per week, last 12 weeks (weeks start on Monday)
    week_start = today - timedelta(days=today.weekday())
    starts = [week_start - timedelta(weeks=n) for n in range(11, -1, -1)]
    joined_days = [
        timezone.localtime(d).date()
        for d in Enrollment.objects.filter(course_id__in=ids, status=Enrollment.ACTIVE, activated_at__date__gte=starts[0])
        .values_list("activated_at", flat=True) if d
    ]
    enroll = [
        {"label": f"{s:%b} {s.day}", "full": f"Week of {s:%b} {s.day}", "value": sum(1 for d in joined_days if s <= d < s + timedelta(days=7))}
        for s in starts
    ]

    to_grade = list(
        Submission.objects.filter(lesson__section__course_id__in=ids, score__isnull=True, resubmit_requested=False)
        .select_related("user", "lesson__section").order_by("-submitted_at")[:200]
    )
    starts_by_pair = {
        (e.user_id, e.course_id): timezone.localtime(e.activated_at or e.enrolled_at).date()
        for e in Enrollment.objects.filter(course_id__in=ids)
    }

    def late(sub):
        start = starts_by_pair.get((sub.user_id, sub.lesson.section.course_id))
        return bool(sub.lesson.due_days and start and timezone.localtime(sub.submitted_at).date() > start + timedelta(days=sub.lesson.due_days))

    submissions = [{
        "id": s.id, "learner": display_name(s.user), "course": s.lesson.section.course_id, "title": s.lesson.title,
        "when": human_when(s.submitted_at), "file": s.file.name.rsplit("/", 1)[-1] if s.file else "",
        "fileUrl": s.file.url if s.file else "", "size": _size(s.file), "text": s.note, "late": late(s),
    } for s in to_grade]
    graded = [{
        "id": s.id, "learner": display_name(s.user), "course": s.lesson.section.course_id, "title": s.lesson.title,
        "score": s.score, "when": human_when(s.graded_at or s.submitted_at),
    } for s in Submission.objects.filter(lesson__section__course_id__in=ids, score__isnull=False)
        .select_related("user", "lesson__section").order_by("-graded_at", "-submitted_at")[:15]]

    questions = [{
        "id": q.id, "who": display_name(q.user), "course": q.lesson.section.course_id, "lesson": q.lesson.title,
        "when": human_when(q.created_at), "q": q.text, "a": q.answer,
    } for q in LessonQuestion.objects.filter(lesson__section__course_id__in=ids)
        .select_related("user", "lesson__section").order_by("-created_at")[:150]]

    announcement_qs = Announcement.objects.filter(course_id__in=ids)
    announcement_qs |= Announcement.objects.filter(course__isnull=True, author=instructor) if instructor else Announcement.objects.filter(course__isnull=True)
    announcements = [{
        "course": a.course_id or "all", "subject": a.title, "when": human_when(a.created_at), "reach": a.reach,
    } for a in announcement_qs.order_by("-created_at")[:20]]

    seen = TeacherSettings.objects.filter(user=user).values_list("notifications_seen_at", flat=True).first()
    pending = Enrollment.objects.filter(course_id__in=ids, status=Enrollment.PENDING).select_related("user", "course")
    payments_url = reverse("admin:academy_enrollment_changelist") + "?status__exact=pending" if user.is_staff else ""

    rating_rows = list(CourseRating.objects.filter(course_id__in=ids).values_list("stars", flat=True))
    name = display_name(user)
    return {
        "today": today.isoformat(),
        "me": {
            "name": name, "first": user.first_name or name.split()[0], "initials": initials(name), "owner": owner,
            "email": user.email, "firstName": user.first_name, "lastName": user.last_name,
            "payoutNumber": instructor.payout_number if instructor else "", "payoutName": instructor.payout_name if instructor else "",
            "headline": instructor.headline if instructor else "",
        },
        "month": f"{today:%B}", "share": share,
        "categories": [c for c, _ in CATEGORIES], "levels": [l for l, _ in LEVELS], "languages": [l for l, _ in LANGUAGES],
        "catStyle": {cat: {"icon": icon, "g": [a, b]} for cat, (icon, a, b) in CATEGORY_STYLE.items()},
        "instructors": [{"id": i.id, "name": i.name} for i in Instructor.objects.all()] if owner else [],
        "instructorName": instructor.name if instructor else "",
        "rubric": RUBRIC,
        "rating": {"avg": round(sum(rating_rows) / len(rating_rows), 1) if rating_rows else None, "count": len(rating_rows)},
        "earningsPrev": round(earned_prev * share / 100),
        "courses": course_list,
        "enroll": enroll,
        "learners": [{k: v for k, v in row.items() if not k.startswith("_")} for row in learners],
        "submissions": submissions,
        "graded": graded,
        "questions": questions,
        "announcements": announcements,
        "feed": _feed(ids),
        "notifications": _notifications(ids, seen, pending, payments_url),
        "pendingPayments": pending.count() if user.is_staff else 0,
        "paymentsUrl": payments_url,
    }


def _size(field):
    if not field:
        return ""
    try:
        size = field.size
    except OSError:
        return ""
    return f"{size / 1024 / 1024:.1f} MB" if size >= 1024 * 1024 else f"{max(1, round(size / 1024))} KB"


def _feed(ids):
    """Latest learner activity across the courses."""
    events = []
    for c in LessonCompletion.objects.filter(enrollment__course_id__in=ids).select_related("enrollment__user", "enrollment__course", "lesson").order_by("-completed_at")[:8]:
        events.append((c.completed_at, display_name(c.enrollment.user), "completed the lesson", c.lesson.title, c.enrollment.course.title))
    for s in Submission.objects.filter(lesson__section__course_id__in=ids).select_related("user", "lesson__section__course").order_by("-submitted_at")[:8]:
        events.append((s.submitted_at, display_name(s.user), "submitted", s.lesson.title, s.lesson.section.course.title))
    for a in QuizAttempt.objects.filter(lesson__section__course_id__in=ids).select_related("user", "lesson__section__course").order_by("-created_at")[:8]:
        events.append((a.created_at, display_name(a.user), f"scored {a.score}% on", a.lesson.title, a.lesson.section.course.title))
    for r in CourseRating.objects.filter(course_id__in=ids).select_related("user", "course").order_by("-created_at")[:8]:
        events.append((r.created_at, display_name(r.user), "left a", f"{r.stars}-star review", r.course.title))
    for q in LessonQuestion.objects.filter(lesson__section__course_id__in=ids).select_related("user", "lesson__section__course").order_by("-created_at")[:8]:
        events.append((q.created_at, display_name(q.user), "asked a question in", q.lesson.title, q.lesson.section.course.title))
    for e in Enrollment.objects.filter(course_id__in=ids, status=Enrollment.ACTIVE).select_related("user", "course").order_by("-enrolled_at")[:8]:
        events.append((e.activated_at or e.enrolled_at, display_name(e.user), "joined", e.course.title, ""))
    events.sort(key=lambda ev: ev[0], reverse=True)
    return [{"who": who, "verb": verb, "object": obj, "course": course, "when": human_when(at)} for at, who, verb, obj, course in events[:6]]


def _notifications(ids, seen, pending, payments_url):
    """Recent things an instructor should know about, newest first."""
    since = timezone.now() - timedelta(days=14)
    items = []
    for s in Submission.objects.filter(lesson__section__course_id__in=ids, submitted_at__gte=since, score__isnull=True).select_related("user", "lesson__section__course")[:20]:
        items.append((s.submitted_at, "upload", f"**{display_name(s.user)}** submitted **{s.lesson.title}**", s.lesson.section.course.title, "grading", ""))
    for q in LessonQuestion.objects.filter(lesson__section__course_id__in=ids, created_at__gte=since, answer="").select_related("user", "lesson__section__course")[:20]:
        items.append((q.created_at, "message", f"**{display_name(q.user)}** asked a question", q.lesson.section.course.title, "messages", ""))
    joined = defaultdict(list)
    for e in Enrollment.objects.filter(course_id__in=ids, status=Enrollment.ACTIVE, activated_at__gte=since).select_related("course"):
        joined[(e.course, timezone.localtime(e.activated_at).date())].append(e.activated_at)
    for (course, _day), times in joined.items():
        n = len(times)
        items.append((max(times), "users", f"**{n} new learner{'s' if n != 1 else ''}** joined **{course.title}**", "", "learners", ""))
    for r in CourseRating.objects.filter(course_id__in=ids, created_at__gte=since).select_related("course")[:20]:
        items.append((r.created_at, "star", f"New {r.stars}-star review on **{r.course.title}**", "", "courses", ""))
    if payments_url:
        for e in pending[:20]:
            items.append((e.enrolled_at, "wallet", f"**{display_name(e.user)}** paid for **{e.course.title}**", "Confirm the payment to open the course", "", payments_url))
    items.sort(key=lambda it: it[0], reverse=True)
    return [{
        "icon": icon, "message": message, "detail": " · ".join(x for x in (detail, human_when(at)) if x),
        "link": link, "url": url, "unread": seen is None or at > seen,
    } for at, icon, message, detail, link, url in items[:12]]


# --- Course builder ---------------------------------------------------------

def _lesson_note(lesson, question_count):
    if lesson.kind == Lesson.QUIZ:
        return f"{question_count} question{'' if question_count == 1 else 's'}", question_count > 0
    if lesson.kind == Lesson.ASSIGNMENT:
        return ("Brief written", True) if lesson.brief else ("No brief yet", False)
    if lesson.kind == Lesson.VIDEO:
        return ("Video added", True) if lesson.video_url else ("No video yet", False)
    return ("Text added", True) if lesson.body else ("No text yet", False)


def course_detail(request, course):
    counts = dict(Question.objects.filter(lesson__section__course=course).values("lesson").annotate(n=Count("id")).values_list("lesson", "n"))
    sections = []
    for section in course.sections.order_by("order", "id"):
        lessons = []
        for lesson in section.lessons.order_by("order", "id"):
            note, ready = _lesson_note(lesson, counts.get(lesson.id, 0))
            lessons.append({"id": lesson.id, "type": lesson.kind, "title": lesson.title, "dur": lesson.minutes, "note": note, "ready": ready})
        sections.append({"id": section.id, "title": section.title, "lessons": lessons})
    return {
        "id": course.id, "title": course.title, "subtitle": course.subtitle, "cat": course.category, "level": course.level,
        "lang": course.language, "desc": course.description, "cover": course.cover.url if course.cover else "",
        "instructor": course.instructor_id, "sections": sections, "pricing": "paid" if course.price else "free",
        "price": course.price or 15000, "pass": course.pass_mark, "cert": course.has_certificate, "qa": course.allow_questions,
        "drip": course.drip, "private": course.is_private, "status": "published" if course.is_published else "draft",
        "inviteUrl": request.build_absolute_uri(reverse("academy:join", args=[course.invite_code])) if course.is_private and course.invite_code else "",
        "learners": course.enrollments.filter(status=Enrollment.ACTIVE).count(), "icon": course.icon, "g": [course.color_from, course.color_to],
    }


def publish_problems(title, description, titled_lessons, free, price):
    problems = []
    if len(title.strip()) < 5:
        problems.append("add a course title (5+ characters)")
    if len(description.strip()) < 30:
        problems.append("write a description of 30+ characters")
    if titled_lessons < 3:
        problems.append("add at least 3 lessons with titles")
    if not free and price <= 0:
        problems.append("set a price")
    return problems


@teach_api
@require_GET
def api_course(request, pk):
    course = get_object_or_404(request.teach_courses, pk=pk)
    return JsonResponse({"course": course_detail(request, course)})


@teach_api
@require_POST
def api_course_save(request, pk=None):
    data = _data(request)
    course = get_object_or_404(request.teach_courses, pk=pk) if pk else None
    publish = data.get("status") == "published"
    title = str(data.get("title", "")).strip()[:120]
    if not title:
        return _error("Add a course title to save your draft.")
    description = str(data.get("desc", "")).strip()[:2000]
    free = data.get("pricing") == "free"
    price = 0 if free else _int(data.get("price"), 0, 0, 10_000_000)
    sections = data.get("sections") if isinstance(data.get("sections"), list) else []
    titled = sum(1 for s in sections for l in (s.get("lessons") or []) if str(l.get("title", "")).strip())
    if publish:
        problems = publish_problems(title, description, titled, free, price)
        if problems:
            return _error("Before publishing: " + ", ".join(problems) + ".")

    cover = request.FILES.get("cover")
    if cover:
        try:
            cover = forms.ImageField().clean(cover)
        except forms.ValidationError:
            return _error("The cover must be a JPG, PNG or WebP image.")
        if cover.size > MAX_UPLOAD_MB * 1024 * 1024:
            return _error(f"The cover image is larger than {MAX_UPLOAD_MB} MB.")

    category = data.get("cat") if data.get("cat") in CATEGORY_STYLE else CATEGORIES[0][0]
    with transaction.atomic():
        if course is None:
            icon, color_from, color_to = CATEGORY_STYLE[category]
            last = Course.objects.aggregate(m=Max("display_order"))["m"] or 0
            course = Course(icon=icon, color_from=color_from, color_to=color_to, is_published=False, display_order=last + 1)
        course.instructor = _instructor_for(request, data, course)
        course.title = title
        course.subtitle = str(data.get("subtitle", "")).strip()[:140]
        course.category = category
        course.level = data.get("level") if data.get("level") in dict(LEVELS) else "Beginner"
        course.language = data.get("lang") if data.get("lang") in dict(LANGUAGES) else "English"
        course.description = description or course.description or ""
        course.price = price
        course.pass_mark = _int(data.get("pass"), 70, 0, 100)
        course.has_certificate = bool(data.get("cert"))
        course.allow_questions = bool(data.get("qa"))
        course.drip = bool(data.get("drip"))
        course.is_private = bool(data.get("private"))
        was_published = course.is_published
        if publish:
            course.is_published = True
        if cover:
            course.cover = cover
        course.save()
        new_lessons = _sync_curriculum(course, sections)
        minutes = sum(Lesson.objects.filter(section__course=course).values_list("minutes", flat=True))
        Course.objects.filter(pk=course.pk).update(hours=max(1, round(minutes / 60)))
    if was_published:
        for lesson in new_lessons:
            notify_new_lesson(lesson)
    elif publish:
        notify_new_course(course)
    course.refresh_from_db()
    return _ok(request, course=course_detail(request, course))


def _instructor_for(request, data, course):
    if request.instructor:
        return request.instructor
    chosen = Instructor.objects.filter(pk=_int(data.get("instructor"), 0)).first()
    if chosen:
        return chosen
    if course.pk:
        return course.instructor
    existing = Instructor.objects.first()
    if existing:
        return existing
    return Instructor.objects.create(name=display_name(request.user))


def _sync_curriculum(course, sections_data):
    """Save sections and lessons in the given order, keeping existing lessons (and learner progress) by id."""
    existing_sections = {s.id: s for s in course.sections.all()}
    existing_lessons = {l.id: l for l in Lesson.objects.filter(section__course=course)}
    keep_sections, keep_lessons, created = set(), set(), []
    for s_order, sd in enumerate(sections_data, start=1):
        title = str(sd.get("title", "")).strip()[:120] or "Untitled section"
        section = existing_sections.get(sd.get("id"))
        if section:
            section.title, section.order = title, s_order
            section.save(update_fields=["title", "order"])
        else:
            section = Section.objects.create(course=course, title=title, order=s_order)
        keep_sections.add(section.id)
        for l_order, ld in enumerate(sd.get("lessons") or [], start=1):
            kind = ld.get("type") if ld.get("type") in LESSON_TYPES else Lesson.VIDEO
            fields = {
                "section": section, "order": l_order, "kind": kind,
                "title": str(ld.get("title", "")).strip()[:160] or "Untitled lesson",
                "minutes": _int(ld.get("dur"), 10, 1, 600),
            }
            lesson = existing_lessons.get(ld.get("id"))
            if lesson:
                for key, value in fields.items():
                    setattr(lesson, key, value)
                lesson.save()
            else:
                lesson = Lesson.objects.create(pass_mark=course.pass_mark, due_days=None, **fields)
                created.append(lesson)
            keep_lessons.add(lesson.id)
    Lesson.objects.filter(section__course=course).exclude(id__in=keep_lessons).delete()
    course.sections.exclude(id__in=keep_sections).delete()
    Lesson.objects.filter(section__course=course, kind=Lesson.QUIZ).update(pass_mark=course.pass_mark)
    return created


@teach_api
@require_POST
def api_course_unpublish(request, pk):
    """Hide a course from the catalogue; enrolled learners keep their access."""
    course = get_object_or_404(request.teach_courses, pk=pk)
    course.is_published = False
    course.save()
    return _ok(request)


@teach_api
@require_POST
def api_course_delete(request, pk):
    course = get_object_or_404(request.teach_courses, pk=pk)
    if course.enrollments.exists():
        return _error("Learners are enrolled in this course (or waiting for a payment). Move it to drafts instead.")
    for resource in LessonResource.objects.filter(lesson__section__course=course):
        resource.file.delete(save=False)
    if course.cover:
        course.cover.delete(save=False)
    course.delete()
    return _ok(request)


@teach_api
@require_POST
def api_course_publish(request, pk):
    course = get_object_or_404(request.teach_courses, pk=pk)
    titled = Lesson.objects.filter(section__course=course).exclude(title="").count()
    problems = publish_problems(course.title, course.description, titled, course.price == 0, course.price)
    if problems:
        return _error("Before publishing: " + ", ".join(problems) + ".")
    was_published = course.is_published
    course.is_published = True
    course.save()
    if not was_published:
        notify_new_course(course)
    return _ok(request)


# --- Lesson content ---------------------------------------------------------

def _lesson_in_scope(request, pk):
    return get_object_or_404(Lesson.objects.select_related("section__course"), pk=pk, section__course__in=request.teach_courses)


def lesson_content(lesson):
    return {
        "id": lesson.id, "type": lesson.kind, "title": lesson.title, "videoUrl": lesson.video_url,
        "points": lesson.key_points, "body": lesson.body, "brief": lesson.brief, "dueDays": lesson.due_days,
        "timeLimit": lesson.time_limit, "passMark": lesson.pass_mark,
        "questions": [
            {"id": q.id, "text": q.text, "options": [q.option_1, q.option_2, q.option_3, q.option_4],
             "correct": q.correct_index, "explanation": q.explanation}
            for q in lesson.questions.all()
        ],
        "resources": [{"id": r.id, "name": str(r), "url": r.file.url, "size": _size(r.file)} for r in lesson.resources.all()],
    }


@teach_api
def api_lesson_content(request, pk):
    lesson = _lesson_in_scope(request, pk)
    if request.method != "POST":
        return JsonResponse({"lesson": lesson_content(lesson)})
    data = _data(request)
    video_url = str(data.get("videoUrl", "")).strip()[:200]
    if video_url:
        probe = Lesson(video_url=video_url)
        if not probe.embed_url:
            return _error("Paste a YouTube or Vimeo link for the video.")
    questions = []
    if lesson.kind == Lesson.QUIZ:
        for n, q in enumerate(data.get("questions") or [], start=1):
            text = str(q.get("text", "")).strip()[:300]
            raw = [str(o or "").strip()[:200] for o in (q.get("options") or [])][:4]
            correct = _int(q.get("correct"), -1)
            if not text and not any(raw):
                continue  # an empty card: ignore
            options, new_correct = [], -1
            for i, option in enumerate(raw):
                if option:
                    if i == correct:
                        new_correct = len(options)
                    options.append(option)
            if not text:
                return _error(f"Question {n} needs its question text.")
            if len(options) < 2:
                return _error(f"Question {n} needs at least two answer options.")
            if new_correct < 0:
                return _error(f"Choose the correct answer for question {n}.")
            questions.append((q.get("id"), text, options, new_correct, str(q.get("explanation", "")).strip()[:300]))
    with transaction.atomic():
        lesson.video_url = video_url
        lesson.key_points = str(data.get("points", ""))[:2000]
        lesson.body = str(data.get("body", ""))[:10000]
        lesson.brief = str(data.get("brief", ""))[:2000]
        due = data.get("dueDays")
        lesson.due_days = _int(due, 0, 1, 365) if due not in (None, "", 0, "0") else None
        lesson.time_limit = _int(data.get("timeLimit"), lesson.time_limit, 1, 180)
        lesson.save()
        if lesson.kind == Lesson.QUIZ:
            existing = {q.id: q for q in lesson.questions.all()}
            keep = set()
            for order, (qid, text, options, correct, explanation) in enumerate(questions, start=1):
                question = existing.get(qid) or Question(lesson=lesson)
                question.text, question.correct, question.explanation, question.order = text, correct + 1, explanation, order
                padded = options + [""] * (4 - len(options))
                question.option_1, question.option_2, question.option_3, question.option_4 = padded
                question.save()
                keep.add(question.id)
            lesson.questions.exclude(id__in=keep).delete()
    lesson.refresh_from_db()
    return JsonResponse({"ok": True, "lesson": lesson_content(lesson), "course": course_detail(request, lesson.section.course)})


@teach_api
@require_POST
def api_lesson_resource(request, pk):
    lesson = _lesson_in_scope(request, pk)
    upload = request.FILES.get("file")
    if not upload:
        return _error("Choose a file to upload.")
    ext = "." + upload.name.rsplit(".", 1)[-1].lower() if "." in upload.name else ""
    if ext not in ALLOWED_UPLOADS:
        return _error("This file type isn’t accepted. Use PDF, Word, Excel, PowerPoint, images, ZIP or code files.")
    if upload.size > MAX_UPLOAD_MB * 1024 * 1024:
        return _error(f"The file is larger than {MAX_UPLOAD_MB} MB.")
    LessonResource.objects.create(lesson=lesson, file=upload, title=str(request.POST.get("title", "")).strip()[:160])
    return JsonResponse({"ok": True, "lesson": lesson_content(lesson)})


@teach_api
@require_POST
def api_resource_delete(request, pk):
    resource = get_object_or_404(LessonResource, pk=pk, lesson__section__course__in=request.teach_courses)
    lesson = resource.lesson
    resource.file.delete(save=False)
    resource.delete()
    return JsonResponse({"ok": True, "lesson": lesson_content(lesson)})


# --- Grading, questions, announcements, messages ---------------------------

def _submission_in_scope(request, pk):
    return get_object_or_404(Submission.objects.select_related("user", "lesson__section__course"), pk=pk, lesson__section__course__in=request.teach_courses)


@teach_api
@require_POST
def api_grade(request, pk):
    sub = _submission_in_scope(request, pk)
    data = _data(request)
    rubric = data.get("rubric") if isinstance(data.get("rubric"), list) else []
    rubric = [_int(v, 0, 0, 25) for v in rubric[:len(RUBRIC)]]
    if len(rubric) != len(RUBRIC):
        return _error("Score every rubric row.")
    sub.rubric = rubric
    sub.score = sum(rubric)
    sub.feedback = str(data.get("feedback", "")).strip()[:4000]
    sub.graded_at = timezone.now()
    sub.resubmit_requested = False
    sub.save()
    notify(
        sub.user, f"Your assignment **{sub.lesson.title}** was graded: {sub.score}%", detail=sub.lesson.section.course.title,
        body=sub.feedback, icon="checkc", link="tasks", key=f"graded-{sub.pk}-{sub.score}",
    )
    return _ok(request)


@teach_api
@require_POST
def api_resubmit(request, pk):
    sub = _submission_in_scope(request, pk)
    feedback = str(_data(request).get("feedback", "")).strip()[:4000]
    sub.resubmit_requested = True
    sub.feedback = feedback
    sub.save(update_fields=["resubmit_requested", "feedback"])
    notify(
        sub.user, f"Please resubmit **{sub.lesson.title}**", detail=sub.lesson.section.course.title, body=feedback,
        icon="reply", link="tasks", key=f"resubmit-{sub.pk}",
    )
    return _ok(request)


@teach_api
@require_POST
def api_answer(request, pk):
    question = get_object_or_404(LessonQuestion.objects.select_related("user", "lesson__section__course__instructor"), pk=pk, lesson__section__course__in=request.teach_courses)
    answer = str(_data(request).get("answer", "")).strip()[:4000]
    if not answer:
        return _error("Write your answer first.")
    question.answer, question.answered_at = answer, timezone.now()
    question.save(update_fields=["answer", "answered_at"])
    course = question.lesson.section.course
    notify(
        question.user, f"Your question on **{question.lesson.title}** was answered", detail=course.instructor.name,
        icon="message", link=f"learn/{course.pk}", key=f"answered-{question.pk}",
    )
    return _ok(request)


@teach_api
@require_POST
def api_announce(request):
    data = _data(request)
    subject = str(data.get("subject", "")).strip()[:160]
    body = str(data.get("body", "")).strip()[:1000]
    if not subject or not body:
        return _error("Add a subject and a message first.")
    target = data.get("course")
    course = get_object_or_404(request.teach_courses, pk=_int(target)) if target not in (None, "", "all") else None
    enrollments = Enrollment.objects.filter(status=Enrollment.ACTIVE, course__in=[course] if course else request.teach_courses)
    users = {e.user for e in enrollments.select_related("user")}
    author = request.instructor or (course.instructor if course else None)
    announcement = Announcement.objects.create(course=course, author=author, title=subject, body=body, reach=len(users))
    sender = author.name if author else get_site_settings().company_name
    Notification.objects.bulk_create([
        Notification(user=u, message=f"New announcement: **{subject}**", detail=f"{sender}{' · ' + course.title if course else ''}",
                     body=body, icon="megaphone", link="overview", key=f"announcement-{announcement.pk}")
        for u in users
    ])
    if data.get("email"):
        _send_email(subject, f"{body}\n\n— {sender}", [u.email for u in users])
    return _ok(request, reach=len(users))


def _enrollment_in_scope(request, pk):
    return get_object_or_404(Enrollment.objects.select_related("user", "course"), pk=pk, course__in=request.teach_courses)


@teach_api
@require_POST
def api_message(request, pk):
    enrollment = _enrollment_in_scope(request, pk)
    body = str(_data(request).get("body", "")).strip()[:4000]
    if not body:
        return _error("Write your message first.")
    sender = request.instructor.name if request.instructor else display_name(request.user)
    notify(enrollment.user, f"**{sender}** sent you a message", detail=enrollment.course.title, body=body, icon="message")
    _send_email(f"Message from {sender}", f"{body}\n\n— {sender}, {enrollment.course.title}", [enrollment.user.email])
    return JsonResponse({"ok": True})


@teach_api
@require_POST
def api_remind(request, pk):
    enrollment = _enrollment_in_scope(request, pk)
    sender = request.instructor.name if request.instructor else display_name(request.user)
    text = f"Hi {enrollment.user.first_name or 'there'}, keep going with {enrollment.course.title}: a few minutes today makes a big difference. — {sender}"
    notify(
        enrollment.user, f"A reminder to keep going with **{enrollment.course.title}**", detail=sender, body=text,
        icon="bell", link=f"learn/{enrollment.course_id}",
    )
    return JsonResponse({"ok": True})


@teach_api
@require_POST
def api_notifications_read(request):
    TeacherSettings.objects.update_or_create(user=request.user, defaults={"notifications_seen_at": timezone.now()})
    return _ok(request)


@teach_api
@require_POST
def api_payouts(request):
    if not request.instructor:
        return _error("Payouts are set on instructor profiles.", 403)
    data = _data(request)
    request.instructor.payout_number = str(data.get("number", "")).strip()[:40]
    request.instructor.payout_name = str(data.get("name", "")).strip()[:100]
    request.instructor.save(update_fields=["payout_number", "payout_name"])
    return _ok(request)


# --- Analytics and export ---------------------------------------------------

@teach_api
@require_GET
def api_analytics(request, pk):
    course = get_object_or_404(request.teach_courses, pk=pk)
    lessons_of, _ = course_structure([course])
    lessons = lessons_of[course.id]
    rows = _learner_rows([course], lessons_of, timezone.localdate())
    n = len(rows)
    drop = [{
        "label": f"L{i + 1}", "full": f"Lesson {i + 1}: {lesson.title}",
        "value": round(sum(1 for r in rows if r["_index"] >= i) / n * 100) if n else 0,
    } for i, lesson in enumerate(lessons)]
    dist = [sum(1 for r in rows if r["quiz"] is not None and low <= r["quiz"] <= high) for low, high in BUCKETS]
    quizzes = []
    for lesson in (l for l in lessons if l.kind == Lesson.QUIZ):
        attempts = list(lesson.attempts.values_list("user_id", "score", "passed"))
        tried = {u for u, _, _ in attempts}
        passed = {u for u, _, ok in attempts if ok}
        quizzes.append([
            lesson.title, len(attempts), round(sum(s for _, s, _ in attempts) / len(attempts)) if attempts else None,
            round(len(passed) / len(tried) * 100) if tried else 0,
        ])
    return JsonResponse({"id": course.id, "drop": drop, "dist": dist, "buckets": [f"{a}–{b}" for a, b in BUCKETS], "quizzes": quizzes})


@login_required(login_url="academy:login")
def learners_csv(request):
    scope = teaching_scope(request.user)
    if scope is None:
        raise Http404
    instructor, courses_qs = scope
    courses = list(courses_qs)
    lessons_of, _ = course_structure(courses)
    rows = _learner_rows(courses, lessons_of, timezone.localdate())
    titles = {c.id: c.title for c in courses}
    course, status, query = request.GET.get("course", "all"), request.GET.get("status", "all"), request.GET.get("q", "").strip().lower()
    labels = {"ontrack": "On track", "risk": "At risk", "inactive": "Inactive", "done": "Completed"}
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="learners.csv"'
    response.write("﻿")  # Excel opens UTF-8 correctly with a BOM
    writer = csv.writer(response)
    writer.writerow(["Name", "Email", "Course", "Progress (%)", "Quiz average (%)", "Last active (days ago)", "Status", "Joined"])
    for r in rows:
        if course != "all" and str(r["course"]) != course:
            continue
        if status != "all" and r["status"] != status:
            continue
        if query and query not in r["name"].lower():
            continue
        writer.writerow([r["name"], r["email"], titles[r["course"]], r["progress"], "" if r["quiz"] is None else r["quiz"], r["last"], labels[r["status"]], r["joinedFull"]])
    return response
