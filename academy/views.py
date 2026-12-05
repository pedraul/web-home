import json
import logging
from functools import wraps

from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.mail import EmailMessage
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from services.context_processors import get_site_settings
from services.templatetags.content import richtext

from .access import can_teach, teaching_scope
from .forms import ProfileForm, SignupForm, StudentLoginForm, SubmissionForm
from .learning import (
    complete_if_current, enrollment_progress, lesson_requirement_met, log_study, next_unlock_date, notify, released,
)
from .models import (
    Certificate, Course, CourseRating, Enrollment, Lesson, LessonNote, LessonQuestion, Notification,
    QuizAttempt, Submission,
)
from .state import build_state, display_name, human_when


logger = logging.getLogger(__name__)
student_login_required = login_required(login_url="academy:login")

DEFAULT_POINTS = [
    "The key ideas of this topic, explained simply",
    "A worked example you can follow step by step",
    "A short practice task to apply what you learned",
]


# --- Pages ------------------------------------------------------------------

INVITES = "academy_invites"
VIEW_CHOICE = "academy_view"  # "student" when an instructor chose the student view


def invited(request):
    return request.session.get(INVITES, [])


def state_for(request, preview=None):
    return build_state(request.user, invited=invited(request), preview=[preview.pk] if preview else ())


def _preview_course(request):
    """?preview=<id>: an instructor checks how learners see one of their courses (drafts included)."""
    scope = teaching_scope(request.user)
    pk = request.GET.get("preview", "")
    if scope is None or not pk.isdigit():
        return None
    return scope[1].filter(pk=int(pk)).first()


@never_cache
@student_login_required
def dashboard(request):
    """The entry to Muzira Courses: instructors land on their dashboard, students on theirs.

    Instructors can still open the student view (?view=student); the choice is remembered
    until they switch back to the instructor view. ?preview=<id> shows the student view of
    one course without changing that choice.
    """
    teacher = can_teach(request.user)
    preview = _preview_course(request) if teacher else None
    if teacher and not preview:
        if request.GET.get("view") == "student":
            request.session[VIEW_CHOICE] = "student"
        elif request.session.get(VIEW_CHOICE) != "student":
            return redirect("academy:teach")
    return render(request, "academy/dashboard.html", {
        "state": state_for(request, preview), "can_teach": teacher, "preview": preview,
    })


@student_login_required
def join(request, code):
    """Invite link of a private course: free courses open at once, paid ones show the payment step."""
    course = get_object_or_404(Course, invite_code=code, is_published=True)
    request.session[INVITES] = sorted(set(invited(request)) | {course.pk})
    if course.price == 0:
        Enrollment.objects.get_or_create(
            user=request.user, course=course, defaults={"activated_at": timezone.now()},
        )
        return redirect(reverse("academy:dashboard") + f"#/learn/{course.pk}")
    return redirect(reverse("academy:dashboard") + f"#/browse/{course.pk}")


class LoginView(auth_views.LoginView):
    template_name = "academy/auth.html"
    authentication_form = StudentLoginForm
    redirect_authenticated_user = True
    extra_context = {"mode": "login"}

    def get_default_redirect_url(self):
        return reverse("academy:dashboard")


def _next_url(request):
    url = request.POST.get("next") or request.GET.get("next") or ""
    if url and url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()):
        return url
    return reverse("academy:dashboard")


def signup(request):
    if request.user.is_authenticated:
        return redirect(_next_url(request))
    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return redirect(_next_url(request))
    return render(request, "academy/auth.html", {"form": form, "mode": "signup", "next": request.GET.get("next", "")})


def _certificate_context(certificate):
    enrollment = certificate.enrollment
    return {
        "certificate": certificate,
        "student_name": display_name(enrollment.user),
        "course": enrollment.course,
        "issued": timezone.localtime(certificate.issued_at).date(),
    }


@student_login_required
def certificate_print(request, code):
    certificate = get_object_or_404(Certificate.objects.select_related("enrollment__course__instructor"), code=code)
    if certificate.enrollment.user_id != request.user.id and not request.user.is_staff:
        raise Http404
    return render(request, "academy/certificate.html", _certificate_context(certificate))


def verify(request, code):
    certificate = Certificate.objects.select_related("enrollment__course__instructor", "enrollment__user").filter(
        code__iexact=code.strip()
    ).first()
    context = _certificate_context(certificate) if certificate else {"code": code}
    return render(request, "academy/verify.html", context, status=200 if certificate else 404)


# --- JSON API ---------------------------------------------------------------

def api_view(view):
    """Signed-in students only; answers with JSON instead of redirecting to the login page."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Please sign in again."}, status=401)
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
    return request.POST


def _error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def _ok(request, **extra):
    return JsonResponse({"ok": True, **extra, "state": state_for(request)})


def _active_enrollment(user, lesson):
    enrollment = Enrollment.objects.filter(
        user=user, course=lesson.section.course, status=Enrollment.ACTIVE,
    ).select_related("course").first()
    if not enrollment:
        raise Http404("Not enrolled in this course.")
    return enrollment


def _lesson(pk, kind=None):
    lessons = Lesson.objects.select_related("section__course__instructor")
    return get_object_or_404(lessons, pk=pk, **({"kind": kind} if kind else {}))


@never_cache
@api_view
@require_GET
def api_state(request):
    return JsonResponse(state_for(request))


@api_view
@require_POST
def api_enroll(request, pk):
    course = get_object_or_404(Course, pk=pk, is_published=True)
    enrollment = Enrollment.objects.filter(user=request.user, course=course).first()
    if enrollment and enrollment.status == Enrollment.ACTIVE:
        return _ok(request, status="active")
    if course.is_private and course.pk not in invited(request) and not enrollment:
        return _error("This course is private. Ask the instructor for the invite link.", 403)
    if course.price == 0:
        if enrollment:
            enrollment.status, enrollment.activated_at = Enrollment.ACTIVE, timezone.now()
            enrollment.save(update_fields=["status", "activated_at"])
        else:
            Enrollment.objects.create(user=request.user, course=course, activated_at=timezone.now())
        return _ok(request, status="active")

    reference = str(_data(request).get("reference", "")).strip()[:60]
    if len(reference) < 4:
        return _error("Enter the transaction ID from your Mobile Money confirmation SMS.")
    if enrollment:
        enrollment.payment_reference = reference
        enrollment.save(update_fields=["payment_reference"])
    else:
        enrollment = Enrollment.objects.create(
            user=request.user, course=course, status=Enrollment.PENDING, payment_reference=reference,
        )
    notify(
        request.user, f"We received your payment details for **{course.title}**",
        detail="We’ll open the course as soon as the payment is confirmed.", icon="wallet", link="browse",
        key=f"pending-{enrollment.pk}-{reference}",
    )
    _email_staff_about_payment(request, enrollment)
    return _ok(request, status="pending")


def _email_staff_about_payment(request, enrollment):
    site = get_site_settings()
    admin_url = request.build_absolute_uri(reverse("admin:academy_enrollment_changelist") + "?status__exact=pending")
    try:
        EmailMessage(
            subject=f"[{site.company_name}] Course payment to confirm: {enrollment.course.title}",
            body=(
                f"{display_name(enrollment.user)} <{enrollment.user.email}> paid for “{enrollment.course.title}” "
                f"(RWF {enrollment.course.price:,}).\nMobile Money transaction ID: {enrollment.payment_reference}\n\n"
                f"Check the payment, then activate the course here:\n{admin_url}"
            ),
            to=[site.contact_email],
        ).send()
    except Exception:
        logger.exception("Could not email the payment notice for enrollment %s", enrollment.pk)


@api_view
@require_POST
def api_rate(request, pk):
    course = get_object_or_404(Course, pk=pk)
    if not Enrollment.objects.filter(user=request.user, course=course, status=Enrollment.ACTIVE).exists():
        return _error("Enroll in the course to rate it.", 403)
    try:
        stars = int(_data(request).get("stars", 0))
    except (TypeError, ValueError):
        stars = 0
    if not 1 <= stars <= 5:
        return _error("Choose between 1 and 5 stars.")
    CourseRating.objects.update_or_create(user=request.user, course=course, defaults={"stars": stars})
    return _ok(request)


def _lesson_index(enrollment, lesson):
    idx, lessons = enrollment_progress(enrollment)
    position = next((i for i, item in enumerate(lessons) if item.id == lesson.id), None)
    return idx, position


@api_view
@require_GET
def api_lesson(request, pk):
    lesson = _lesson(pk)
    enrollment = _active_enrollment(request.user, lesson)
    idx, position = _lesson_index(enrollment, lesson)
    if position is None or position > idx:
        return _error("Finish the earlier lessons to unlock this one.", 403)
    if not released(enrollment, lesson):
        return _not_released(enrollment)
    Enrollment.objects.filter(pk=enrollment.pk).update(last_opened_at=timezone.now())

    points = [p.strip() for p in lesson.key_points.splitlines() if p.strip()] or DEFAULT_POINTS
    note = LessonNote.objects.filter(user=request.user, lesson=lesson).values_list("text", flat=True).first()
    return JsonResponse({
        "id": lesson.id,
        "points": points,
        "body": str(richtext(lesson.body)) if lesson.body else "",
        "video": lesson.embed_url,
        "resources": [
            {"name": str(r), "url": r.file.url, "size": _size(r.file)} for r in lesson.resources.all()
        ],
        "note": note or "",
        "qaEnabled": lesson.section.course.allow_questions,
        "qa": _questions(lesson) if lesson.section.course.allow_questions else [],
    })


def _not_released(enrollment):
    day = next_unlock_date(enrollment)
    return _error(f"This section opens on {day:%B} {day.day}.", 403)


def _size(field):
    try:
        size = field.size
    except OSError:
        return ""
    return f"{size / 1024 / 1024:.1f} MB" if size >= 1024 * 1024 else f"{max(1, round(size / 1024))} KB"


def _questions(lesson):
    return [
        {"who": display_name(q.user), "when": human_when(q.created_at), "q": q.text, "a": q.answer}
        for q in lesson.student_questions.select_related("user")
    ]


@api_view
@require_POST
def api_note(request, pk):
    lesson = _lesson(pk)
    _active_enrollment(request.user, lesson)
    text = str(_data(request).get("text", ""))[:5000]
    LessonNote.objects.update_or_create(user=request.user, lesson=lesson, defaults={"text": text})
    return JsonResponse({"ok": True})


@api_view
@require_POST
def api_question(request, pk):
    lesson = _lesson(pk)
    _active_enrollment(request.user, lesson)
    if not lesson.section.course.allow_questions:
        return _error("Questions are turned off for this course.", 403)
    text = str(_data(request).get("text", "")).strip()[:1000]
    if not text:
        return _error("Write your question first.")
    LessonQuestion.objects.create(lesson=lesson, user=request.user, text=text)
    return JsonResponse({"ok": True, "qa": _questions(lesson)})


@api_view
@require_POST
def api_complete(request, pk):
    lesson = _lesson(pk)
    enrollment = _active_enrollment(request.user, lesson)
    if not released(enrollment, lesson):
        return _not_released(enrollment)
    if not lesson_requirement_met(request.user, lesson):
        message = "Pass the quiz to continue." if lesson.kind == Lesson.QUIZ else "Submit the assignment to continue."
        return _error(message)
    completed, finished = complete_if_current(enrollment, lesson)
    return _ok(request, completed=completed, finished=finished)


# --- Quizzes ----------------------------------------------------------------

def _review(lesson, attempt):
    questions = list(lesson.questions.all())
    return {
        "answers": attempt.answers,
        "correct": [q.correct_index for q in questions],
        "explanations": [q.explanation for q in questions],
        "score": attempt.score,
        "correctCount": sum(1 for q, a in zip(questions, attempt.answers) if a == q.correct_index),
    }


@api_view
@require_GET
def api_quiz(request, pk):
    lesson = _lesson(pk, Lesson.QUIZ)
    _active_enrollment(request.user, lesson)
    questions = list(lesson.questions.all())
    best = QuizAttempt.objects.filter(user=request.user, lesson=lesson, passed=True).order_by("-score").first()
    return JsonResponse({
        "id": lesson.id,
        "title": lesson.title,
        "questions": [{"q": q.text, "o": q.options} for q in questions],
        "timeLimit": lesson.time_limit * 60,
        "passMark": lesson.pass_mark,
        "review": _review(lesson, best) if best else None,
    })


@api_view
@require_POST
def api_quiz_submit(request, pk):
    lesson = _lesson(pk, Lesson.QUIZ)
    enrollment = _active_enrollment(request.user, lesson)
    if not released(enrollment, lesson):
        return _not_released(enrollment)
    if QuizAttempt.objects.filter(user=request.user, lesson=lesson, passed=True).exists():
        return _error("You already passed this quiz.")
    questions = list(lesson.questions.all())
    if not questions:
        return _error("This quiz has no questions yet.")
    data = _data(request)
    raw = data.get("answers") if isinstance(data.get("answers"), list) else []
    answers = []
    for i, q in enumerate(questions):
        value = raw[i] if i < len(raw) else None
        answers.append(value if isinstance(value, int) and 0 <= value < len(q.options) else None)
    correct = sum(1 for q, a in zip(questions, answers) if a == q.correct_index)
    score = round(correct / len(questions) * 100)
    passed = score >= lesson.pass_mark
    attempt = QuizAttempt.objects.create(user=request.user, lesson=lesson, answers=answers, score=score, passed=passed)

    try:
        elapsed = int(data.get("elapsed", 0))
    except (TypeError, ValueError):
        elapsed = 0
    log_study(request.user, max(1, min(lesson.time_limit, round(elapsed / 60))))
    finished = False
    if passed:
        _, finished = complete_if_current(enrollment, lesson)
        result = {**_review(lesson, attempt), "passed": True}
    else:
        # Show which answers were wrong, but not the right ones, so a retake still tests the student.
        result = {
            "passed": False, "score": score, "correctCount": correct, "answers": answers,
            "marks": [a == q.correct_index for q, a in zip(questions, answers)],
        }
    return _ok(request, result=result, finished=finished)


# --- Assignments ------------------------------------------------------------

@api_view
@require_POST
def api_assignment(request, pk):
    lesson = _lesson(pk, Lesson.ASSIGNMENT)
    enrollment = _active_enrollment(request.user, lesson)
    if not released(enrollment, lesson):
        return _not_released(enrollment)
    latest = Submission.objects.filter(user=request.user, lesson=lesson).order_by("-submitted_at").first()
    if latest and not latest.resubmit_requested:
        return _error("You already submitted this assignment.")
    form = SubmissionForm(request.POST, request.FILES)
    if not form.is_valid():
        errors = [e for field_errors in form.errors.values() for e in field_errors]
        return _error(errors[0] if errors else "Please check your submission.")
    Submission.objects.create(
        user=request.user, lesson=lesson, file=form.cleaned_data.get("file") or "",
        note=form.cleaned_data.get("note", "").strip(),
    )
    log_study(request.user, 10)
    notify(
        request.user, f"Your assignment **{lesson.title}** was received", detail=enrollment.course.title,
        icon="checkc", link="tasks", key=f"received-{lesson.pk}",
    )
    _, finished = complete_if_current(enrollment, lesson)
    return _ok(request, finished=finished)


# --- Account ----------------------------------------------------------------

@api_view
@require_POST
def api_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return _ok(request)


@api_view
@require_POST
def api_profile(request):
    form = ProfileForm(_data(request), user=request.user)
    if not form.is_valid():
        errors = [e for field_errors in form.errors.values() for e in field_errors]
        return _error(errors[0])
    user = request.user
    user.first_name = form.cleaned_data["first_name"].strip()
    user.last_name = form.cleaned_data["last_name"].strip()
    user.email = form.cleaned_data["email"]
    user.save(update_fields=["first_name", "last_name", "email"])
    return _ok(request)


@api_view
@require_POST
def api_password(request):
    form = PasswordChangeForm(request.user, _data(request))
    if not form.is_valid():
        errors = [e for field_errors in form.errors.values() for e in field_errors]
        return _error(errors[0])
    form.save()
    update_session_auth_hash(request, form.user)
    return JsonResponse({"ok": True})
