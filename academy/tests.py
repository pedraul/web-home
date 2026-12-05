import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from django.utils.html import escape

from .learning import progress_index
from .models import (
    CATEGORIES, Certificate, Course, Enrollment, Lesson, LessonQuestion, Notification, QuizAttempt, Section,
    StudyDay, Submission,
)

User = get_user_model()


class Helpers:
    def make_student(self, email="keza@example.org", first="Keza", last="Uwase"):
        user = User.objects.create_user(email, email, "pass-12345!", first_name=first, last_name=last)
        self.client.force_login(user)
        return user

    def post(self, url, data=None):
        return self.client.post(url, json.dumps(data or {}), content_type="application/json")

    def free_course(self):
        return Course.objects.filter(price=0).order_by("display_order").first()

    def paid_course(self):
        return Course.objects.filter(price__gt=0).order_by("display_order").first()

    def enroll(self, user, course):
        return Enrollment.objects.create(user=user, course=course, activated_at=timezone.now())

    def finish_lesson(self, lesson):
        """Do whatever the lesson needs: watch, pass the quiz or hand in the assignment."""
        if lesson.kind == Lesson.QUIZ:
            answers = [q.correct_index for q in lesson.questions.all()]
            return self.post(f"/courses/api/quizzes/{lesson.pk}/submit/", {"answers": answers, "elapsed": 120})
        if lesson.kind == Lesson.ASSIGNMENT:
            return self.client.post(f"/courses/api/assignments/{lesson.pk}/submit/", {"note": "Here is my work."})
        return self.post(f"/courses/api/lessons/{lesson.pk}/complete/")


class CatalogTests(TestCase):
    def test_catalogue_is_digital_skills_and_programming(self):
        self.assertEqual(Course.objects.count(), 10)
        allowed = {c for c, _ in CATEGORIES}
        self.assertTrue(set(Course.objects.values_list("category", flat=True)) <= allowed)
        self.assertTrue(Course.objects.filter(title__icontains="Python").exists())
        self.assertTrue(Course.objects.filter(price=0).exists())
        self.assertTrue(Course.objects.filter(price__gt=0).exists())

    def test_every_quiz_has_valid_questions(self):
        quizzes = Lesson.objects.filter(kind=Lesson.QUIZ)
        self.assertGreater(quizzes.count(), 20)
        for quiz in quizzes:
            questions = list(quiz.questions.all())
            self.assertGreaterEqual(len(questions), 4, quiz)
            for q in questions:
                q.full_clean()
                self.assertTrue(q.options[q.correct_index], q)

    def test_assignments_have_briefs(self):
        for lesson in Lesson.objects.filter(kind=Lesson.ASSIGNMENT):
            self.assertTrue(lesson.brief, lesson)


class AccountTests(Helpers, TestCase):
    def test_dashboard_requires_sign_in(self):
        self.assertRedirects(self.client.get("/courses/"), "/courses/login/?next=/courses/")

    def test_sign_up_creates_a_student_and_signs_in(self):
        response = self.client.post("/courses/signup/", {
            "first_name": "Aline", "last_name": "Mutesi", "email": "Aline@Example.org",
            "password1": "learn-python-2026", "password2": "learn-python-2026",
        })
        self.assertRedirects(response, "/courses/")
        user = User.objects.get(email="aline@example.org")
        self.assertFalse(user.is_staff)
        self.assertContains(self.client.get("/courses/"), "Aline Mutesi")

    def test_sign_up_rejects_existing_email_and_weak_password(self):
        User.objects.create_user("taken@example.org", "taken@example.org", "x")
        response = self.client.post("/courses/signup/", {
            "first_name": "A", "last_name": "B", "email": "taken@example.org", "password1": "123", "password2": "123",
        })
        self.assertContains(response, "already exists")
        self.assertContains(response, "too short")

    def test_students_sign_in_with_email(self):
        User.objects.create_user("k@example.org", "k@example.org", "pass-12345!")
        response = self.client.post("/courses/login/", {"username": "k@example.org", "password": "pass-12345!"})
        self.assertRedirects(response, "/courses/")

    def test_dashboard_page_has_live_data_and_no_prototype_label(self):
        user = self.make_student()
        response = self.client.get("/courses/")
        self.assertContains(response, 'id="mz-state"')
        self.assertContains(response, "Keza Uwase")
        self.assertNotContains(response, "Prototype")
        self.assertNotContains(response, "Switch to Instructor view")
        user.is_staff = True
        user.save()
        self.assertContains(self.client.get("/courses/?view=student"), "Switch to Instructor view")

    def test_profile_and_password(self):
        user = self.make_student()
        response = self.post("/courses/api/profile/", {"first_name": "Keza", "last_name": "Uwimana", "email": "new@example.org"})
        self.assertEqual(response.json()["state"]["student"]["name"], "Keza Uwimana")
        user.refresh_from_db()
        self.assertEqual(user.email, "new@example.org")
        response = self.post("/courses/api/password/", {
            "old_password": "pass-12345!", "new_password1": "brand-new-pass-77", "new_password2": "brand-new-pass-77",
        })
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.check_password("brand-new-pass-77"))
        self.assertEqual(self.post("/courses/api/password/", {"old_password": "wrong"}).status_code, 400)

    def test_api_needs_sign_in(self):
        self.assertEqual(self.client.get("/courses/api/state/").status_code, 401)


class EnrollmentTests(Helpers, TestCase):
    def setUp(self):
        self.user = self.make_student()

    def test_free_course_opens_immediately(self):
        course = self.free_course()
        state = self.post(f"/courses/api/courses/{course.pk}/enroll/").json()["state"]
        self.assertEqual(state["progress"][str(course.pk)], 0)
        self.assertEqual(Enrollment.objects.get().status, Enrollment.ACTIVE)

    def test_paid_course_needs_payment_reference_then_staff_confirmation(self):
        course = self.paid_course()
        self.assertEqual(self.post(f"/courses/api/courses/{course.pk}/enroll/").status_code, 400)
        response = self.post(f"/courses/api/courses/{course.pk}/enroll/", {"reference": "MP261205.1234"})
        state = response.json()["state"]
        self.assertIn(course.pk, state["pending"])
        self.assertNotIn(str(course.pk), state["progress"])
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("MP261205.1234", mail.outbox[0].body)
        # Pending students can't open lessons yet
        lesson = course.ordered_lessons()[0]
        self.assertEqual(self.client.get(f"/courses/api/lessons/{lesson.pk}/").status_code, 404)

        staff = User.objects.create_superuser("boss", "boss@example.org", "pass-12345!")
        self.client.force_login(staff)
        enrollment = Enrollment.objects.get()
        self.client.post("/admin/academy/enrollment/", {
            "action": "confirm_payment", "_selected_action": [enrollment.pk],
        })
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, Enrollment.ACTIVE)
        self.assertTrue(Notification.objects.filter(user=self.user, message__contains="Payment confirmed").exists())

    def test_rating_needs_enrollment(self):
        course = self.free_course()
        self.assertEqual(self.post(f"/courses/api/courses/{course.pk}/rate/", {"stars": 5}).status_code, 403)
        self.enroll(self.user, course)
        state = self.post(f"/courses/api/courses/{course.pk}/rate/", {"stars": 4}).json()["state"]
        data = next(c for c in state["courses"] if c["id"] == course.pk)
        self.assertEqual((data["rating"], data["ratings"]), (4.0, 1))
        self.assertEqual(self.post(f"/courses/api/courses/{course.pk}/rate/", {"stars": 9}).status_code, 400)


class LearningTests(Helpers, TestCase):
    def setUp(self):
        self.user = self.make_student()
        self.course = self.free_course()
        self.enrollment = self.enroll(self.user, self.course)
        self.lessons = self.course.ordered_lessons()

    def test_lessons_unlock_in_order(self):
        first, second = self.lessons[0], self.lessons[1]
        self.assertEqual(self.client.get(f"/courses/api/lessons/{first.pk}/").status_code, 200)
        self.assertEqual(self.client.get(f"/courses/api/lessons/{second.pk}/").status_code, 403)
        response = self.post(f"/courses/api/lessons/{second.pk}/complete/")
        self.assertFalse(response.json()["completed"])
        response = self.post(f"/courses/api/lessons/{first.pk}/complete/")
        self.assertTrue(response.json()["completed"])
        self.assertEqual(response.json()["state"]["progress"][str(self.course.pk)], 1)
        self.assertEqual(self.client.get(f"/courses/api/lessons/{second.pk}/").status_code, 200)
        self.assertEqual(StudyDay.objects.get(user=self.user).minutes, first.minutes)

    def test_lesson_detail_note_and_question(self):
        lesson = self.lessons[0]
        detail = self.client.get(f"/courses/api/lessons/{lesson.pk}/").json()
        self.assertTrue(detail["points"])
        self.post(f"/courses/api/lessons/{lesson.pk}/note/", {"text": "Remember Ctrl + Z"})
        self.assertEqual(self.client.get(f"/courses/api/lessons/{lesson.pk}/").json()["note"], "Remember Ctrl + Z")
        qa = self.post(f"/courses/api/lessons/{lesson.pk}/questions/", {"text": "Do I need a laptop?"}).json()["qa"]
        self.assertEqual(qa[0]["who"], "Keza Uwase")

    def test_quiz_answers_stay_secret_until_passed(self):
        quiz = next(lesson for lesson in self.lessons if lesson.kind == Lesson.QUIZ)
        data = self.client.get(f"/courses/api/quizzes/{quiz.pk}/").json()
        self.assertIsNone(data["review"])
        self.assertNotIn("a", data["questions"][0])
        questions = list(quiz.questions.all())
        wrong = [(q.correct_index + 1) % len(q.options) for q in questions]
        result = self.post(f"/courses/api/quizzes/{quiz.pk}/submit/", {"answers": wrong}).json()["result"]
        self.assertFalse(result["passed"])
        self.assertNotIn("correct", result)
        self.assertEqual(result["marks"], [False] * len(questions))
        self.assertFalse(self.enrollment.completions.filter(lesson=quiz).exists())

    def test_passing_quiz_reveals_review_and_blocks_resubmission(self):
        quiz = next(lesson for lesson in self.lessons if lesson.kind == Lesson.QUIZ)
        answers = [q.correct_index for q in quiz.questions.all()]
        result = self.post(f"/courses/api/quizzes/{quiz.pk}/submit/", {"answers": answers}).json()["result"]
        self.assertTrue(result["passed"])
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["correct"], answers)
        self.assertEqual(self.post(f"/courses/api/quizzes/{quiz.pk}/submit/", {"answers": answers}).status_code, 400)
        self.assertIsNotNone(self.client.get(f"/courses/api/quizzes/{quiz.pk}/").json()["review"])

    def test_quiz_passed_ahead_counts_when_reached(self):
        idx = next(i for i, lesson in enumerate(self.lessons) if lesson.kind == Lesson.QUIZ)
        quiz = self.lessons[idx]
        self.finish_lesson(quiz)  # passed early: not the current lesson yet
        self.assertFalse(self.enrollment.completions.filter(lesson=quiz).exists())
        for lesson in self.lessons[:idx]:
            self.finish_lesson(lesson)
        response = self.post(f"/courses/api/lessons/{quiz.pk}/complete/")
        self.assertTrue(response.json()["completed"])

    def test_assignment_needs_file_or_comment_and_safe_file_types(self):
        assignment = next(lesson for lesson in self.lessons if lesson.kind == Lesson.ASSIGNMENT)
        url = f"/courses/api/assignments/{assignment.pk}/submit/"
        self.assertEqual(self.client.post(url, {}).status_code, 400)
        bad = SimpleUploadedFile("run.exe", b"MZ", content_type="application/octet-stream")
        self.assertEqual(self.client.post(url, {"file": bad}).status_code, 400)
        self.assertEqual(self.client.post(url, {"note": "Link to my work"}).status_code, 200)
        self.assertEqual(Submission.objects.get().status, "submitted")
        self.assertEqual(self.client.post(url, {"note": "again"}).status_code, 400)

    def test_finishing_every_lesson_issues_a_certificate(self):
        for lesson in self.lessons:
            response = self.finish_lesson(lesson)
            self.assertEqual(response.status_code, 200, lesson)
        self.assertTrue(response.json()["finished"])
        certificate = Certificate.objects.get()
        self.assertEqual(certificate.grade, "Distinction")
        self.assertTrue(certificate.code.startswith("MZ-"))
        state = response.json()["state"]
        self.assertEqual(state["certs"][str(self.course.pk)]["id"], certificate.code)
        self.assertEqual(state["progress"][str(self.course.pk)], len(self.lessons))
        self.assertTrue(Notification.objects.filter(user=self.user, message__startswith="Certificate issued").exists())

        self.assertContains(self.client.get(f"/courses/certificates/{certificate.code}/"), "Keza Uwase")
        self.client.logout()
        verify = self.client.get(f"/courses/verify/{certificate.code}/")
        self.assertContains(verify, "Valid certificate")
        self.assertContains(verify, escape(self.course.title))
        self.assertEqual(self.client.get("/courses/verify/MZ-0000-00000/").status_code, 404)
        self.make_student("other@example.org")
        self.assertEqual(self.client.get(f"/courses/certificates/{certificate.code}/").status_code, 404)

    def test_not_enrolled_students_cannot_open_lessons(self):
        other = Course.objects.exclude(pk=self.course.pk).first()
        lesson = other.ordered_lessons()[0]
        response = self.client.get(f"/courses/api/lessons/{lesson.pk}/")
        self.assertEqual(response.status_code, 404)
        self.assertIn("error", response.json())

    def test_tasks_deadlines_and_reminders(self):
        state = self.client.get("/courses/api/state/").json()
        tasks = state["tasks"]
        self.assertTrue(tasks)
        self.assertTrue(all(t["status"] == "todo" for t in tasks))
        # Only the current section's tasks are listed at the start
        first_section = self.lessons[0].section_id
        self.assertTrue(all(Lesson.objects.get(pk=t["id"]).section_id == first_section for t in tasks))
        # A task due within 3 days creates one reminder
        Enrollment.objects.filter(pk=self.enrollment.pk).update(activated_at=timezone.now() - timedelta(days=5))
        self.client.get("/courses/api/state/")
        self.client.get("/courses/api/state/")
        self.assertEqual(Notification.objects.filter(user=self.user, key__startswith="due-").count(), 1)

    def test_streak_counts_consecutive_days(self):
        today = timezone.localdate()
        for back in (1, 2, 3, 5):
            StudyDay.objects.create(user=self.user, date=today - timedelta(days=back), minutes=20)
        state = self.client.get("/courses/api/state/").json()
        self.assertEqual(state["streak"], 3)
        self.assertFalse(state["studiedToday"])
        self.assertEqual(sum(d["value"] for d in state["activity"]), 80)


class StaffTests(Helpers, TestCase):
    def setUp(self):
        self.student = self.make_student()
        self.course = self.free_course()
        self.enroll(self.student, self.course)
        self.staff = User.objects.create_superuser("boss", "boss@example.org", "pass-12345!")

    def test_grading_and_answering_notify_the_student(self):
        lesson = self.course.ordered_lessons()[0]
        submission = Submission.objects.create(user=self.student, lesson=lesson, note="Done")
        question = LessonQuestion.objects.create(user=self.student, lesson=lesson, text="Help?")
        self.client.force_login(self.staff)
        self.client.post(f"/admin/academy/submission/{submission.pk}/change/", {"score": "88", "feedback": "Good work"})
        self.client.post(f"/admin/academy/lessonquestion/{question.pk}/change/", {"answer": "Yes, you can."})
        submission.refresh_from_db()
        self.assertEqual(submission.score, 88)
        self.assertIsNotNone(submission.graded_at)
        messages = list(Notification.objects.filter(user=self.student).values_list("message", flat=True))
        self.assertTrue(any("was graded: 88%" in m for m in messages))
        self.assertTrue(any("was answered" in m for m in messages))

    def test_new_lesson_notifies_enrolled_students(self):
        self.client.force_login(self.staff)
        section = self.course.sections.first()
        self.client.post("/admin/academy/lesson/add/", {
            "section": section.pk, "title": "Bonus: using a printer", "kind": "video", "order": 9,
            "minutes": 6, "video_url": "", "key_points": "", "body": "", "brief": "", "due_days": "",
            "pass_mark": 70, "time_limit": 10,
            "questions-TOTAL_FORMS": 0, "questions-INITIAL_FORMS": 0,
            "resources-TOTAL_FORMS": 0, "resources-INITIAL_FORMS": 0,
        })
        self.assertTrue(Lesson.objects.filter(title="Bonus: using a printer").exists())
        self.assertTrue(Notification.objects.filter(user=self.student, message__startswith="New lesson added").exists())

    def test_admin_screens_load(self):
        self.client.force_login(self.staff)
        section = self.course.sections.first()
        lesson = self.course.ordered_lessons()[0]
        for url in (
            "/admin/academy/", "/admin/academy/course/", f"/admin/academy/course/{self.course.pk}/change/",
            f"/admin/academy/section/{section.pk}/change/", f"/admin/academy/lesson/{lesson.pk}/change/",
            "/admin/academy/enrollment/", "/admin/academy/submission/", "/admin/academy/lessonquestion/",
            "/admin/academy/certificate/", "/admin/academy/quizattempt/", "/admin/academy/announcement/add/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class ProgressRuleTests(TestCase):
    def test_progress_index(self):
        class L:
            def __init__(self, pk):
                self.id = pk
        lessons = [L(1), L(2), L(3)]
        self.assertEqual(progress_index(lessons, set()), 0)
        self.assertEqual(progress_index(lessons, {1, 3}), 1)
        self.assertEqual(progress_index(lessons, {1, 2, 3}), 3)

    def test_video_embed_urls(self):
        lesson = Lesson(video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(lesson.embed_url, "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?rel=0")
        self.assertIn("player.vimeo.com/video/76979871", Lesson(video_url="https://vimeo.com/76979871").embed_url)
        self.assertEqual(Lesson(video_url="https://example.com/x.mp4").embed_url, "")
