import io
import json
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.utils import timezone
from PIL import Image

from .learning import activate_enrollment
from .models import (
    Announcement, Certificate, Course, Enrollment, Instructor, Lesson, LessonCompletion, LessonQuestion,
    LessonResource, Notification, Question, Submission,
)

User = get_user_model()


def full_course(title="Mobile Apps with Flutter", **extra):
    return {
        "title": title, "subtitle": "Build your first app.", "cat": "Programming", "level": "Beginner",
        "lang": "English", "desc": "Learn to build mobile apps for Android and iPhone from scratch.",
        "sections": [
            {"id": None, "title": "Getting started", "lessons": [
                {"id": None, "type": "video", "title": "What Flutter is", "dur": 8},
                {"id": None, "type": "reading", "title": "Installing Flutter", "dur": 6},
            ]},
            {"id": None, "title": "Widgets", "lessons": [
                {"id": None, "type": "video", "title": "Your first widget", "dur": 12},
                {"id": None, "type": "quiz", "title": "Quiz: Widgets", "dur": 10},
            ]},
        ],
        "pricing": "free", "price": 0, "pass": 70, "cert": True, "qa": True, "drip": False, "private": False,
        "status": "draft", **extra,
    }


class TeachTestCase(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.override = self.settings(MEDIA_ROOT=self.media)
        self.override.enable()
        self.staff = User.objects.create_user("boss@example.org", "boss@example.org", "pass-12345!", is_staff=True, first_name="Ada", last_name="Boss")
        self.client.force_login(self.staff)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.media, ignore_errors=True)

    def post(self, url, data=None):
        return self.client.post(url, json.dumps(data or {}), content_type="application/json")

    def save(self, payload, pk=None, files=None):
        url = f"/courses/api/teach/courses/{pk}/save/" if pk else "/courses/api/teach/courses/"
        return self.client.post(url, {"data": json.dumps(payload), **(files or {})})

    def student(self, email="keza@example.org"):
        return User.objects.create_user(email, email, "pass-12345!", first_name="Keza", last_name="Uwase")


class AccessTests(TeachTestCase):
    def test_who_can_open_the_instructor_dashboard(self):
        response = self.client.get("/courses/teach/")
        self.assertContains(response, "Instructor Dashboard")
        self.assertContains(response, 'id="mz-state"')
        self.assertNotContains(response, "Prototype")
        self.client.logout()
        self.assertRedirects(self.client.get("/courses/teach/"), "/courses/login/?next=/courses/teach/")
        self.client.force_login(self.student())
        self.assertRedirects(self.client.get("/courses/teach/"), "/courses/")
        self.assertEqual(self.post("/courses/api/teach/announcements/", {}).status_code, 403)

    def test_instructor_profile_sees_only_own_courses(self):
        teacher = User.objects.create_user("t@example.org", "t@example.org", "pass-12345!")
        profile = Instructor.objects.get(name="Patrick Habimana")
        profile.user = teacher
        profile.save()
        self.client.force_login(teacher)
        state = self.client.get("/courses/teach/").context["state"]
        titles = {c["title"] for c in state["courses"]}
        self.assertEqual(titles, set(Course.objects.filter(instructor=profile).values_list("title", flat=True)))
        other = Course.objects.exclude(instructor=profile).first()
        self.assertEqual(self.client.get(f"/courses/api/teach/courses/{other.pk}/").status_code, 404)
        self.assertFalse(state["me"]["owner"])

    def test_student_dashboard_links_to_instructor_view(self):
        self.assertContains(self.client.get("/courses/?view=student"), 'href="/courses/teach/"')

    def test_courses_link_sends_each_person_to_the_right_place(self):
        # Instructors land on the instructor dashboard
        self.assertRedirects(self.client.get("/courses/"), "/courses/teach/")
        # ...can choose the student view, which is remembered...
        self.assertEqual(self.client.get("/courses/?view=student").status_code, 200)
        self.assertEqual(self.client.get("/courses/").status_code, 200)
        # ...until they open the instructor view again
        self.client.get("/courses/teach/")
        self.assertRedirects(self.client.get("/courses/"), "/courses/teach/")
        # Students land on their dashboard; visitors on the sign-in page with a sign-up button
        self.client.force_login(self.student())
        self.assertEqual(self.client.get("/courses/").status_code, 200)
        self.client.logout()
        self.assertRedirects(self.client.get("/courses/"), "/courses/login/?next=/courses/")
        self.assertContains(self.client.get("/courses/login/?next=/courses/"), "Create a free account")

    def test_courses_is_a_fixed_link_in_the_site_menu(self):
        self.client.logout()
        home = self.client.get("/")
        self.assertContains(home, '<a href="/courses/">Courses</a>', count=2)  # top menu and footer
        self.assertContains(home, '<li><a href="/courses/">Courses</a></li>')


class BuilderTests(TeachTestCase):
    def test_draft_needs_a_title_and_publish_needs_the_checklist(self):
        self.assertEqual(self.save({"title": ""}).status_code, 400)
        draft = self.save({"title": "Flutter", "sections": [], "status": "draft"}).json()["course"]
        self.assertFalse(Course.objects.get(pk=draft["id"]).is_published)
        response = self.save({"title": "Flutter", "desc": "short", "sections": [], "status": "published"}, pk=draft["id"])
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 3 lessons", response.json()["error"])

    def test_publish_creates_sections_lessons_and_settings(self):
        data = self.save(full_course(status="published", pricing="paid", price=25000, drip=True)).json()
        course = Course.objects.get(pk=data["course"]["id"])
        self.assertTrue(course.is_published)
        self.assertEqual((course.price, course.drip, course.category, course.icon), (25000, True, "Programming", "terminal"))
        self.assertEqual([s.title for s in course.sections.all()], ["Getting started", "Widgets"])
        self.assertEqual([l.title for l in course.ordered_lessons()], ["What Flutter is", "Installing Flutter", "Your first widget", "Quiz: Widgets"])
        self.assertEqual(course.hours, 1)
        self.assertIn(course.pk, [c["id"] for c in data["state"]["courses"]])

    def test_editing_keeps_lessons_and_student_progress(self):
        course_data = self.save(full_course(status="published")).json()["course"]
        course = Course.objects.get(pk=course_data["id"])
        learner = self.student()
        enrollment = Enrollment.objects.create(user=learner, course=course, activated_at=timezone.now())
        first = course.ordered_lessons()[0]
        LessonCompletion.objects.create(enrollment=enrollment, lesson=first)
        # Rename a lesson, move the reading to the end, delete the quiz, add a new lesson
        s1, s2 = course_data["sections"]
        s1["lessons"][0]["title"] = "What Flutter is and why"
        reading = s1["lessons"].pop(1)
        s2["lessons"] = [s2["lessons"][0], reading, {"id": None, "type": "assignment", "title": "Build a counter app", "dur": 30}]
        payload = full_course(status="draft", sections=course_data["sections"])
        self.save(payload, pk=course.pk)
        first.refresh_from_db()
        self.assertEqual(first.title, "What Flutter is and why")
        self.assertTrue(LessonCompletion.objects.filter(enrollment=enrollment, lesson=first).exists())
        self.assertEqual([l.title for l in course.ordered_lessons()], ["What Flutter is and why", "Your first widget", "Installing Flutter", "Build a counter app"])
        self.assertTrue(Course.objects.get(pk=course.pk).is_published)  # saving a draft keeps a live course live
        self.assertTrue(Notification.objects.filter(user=learner, message__startswith="New lesson added").exists())

    def test_private_course_gets_an_invite_link_and_cover_is_converted(self):
        buf = io.BytesIO()
        Image.new("RGB", (2400, 1350), "teal").save(buf, "PNG")
        cover = SimpleUploadedFile("cover.png", buf.getvalue(), content_type="image/png")
        data = self.save(full_course(private=True), files={"cover": cover}).json()["course"]
        course = Course.objects.get(pk=data["id"])
        self.assertTrue(course.invite_code)
        self.assertIn(f"/courses/join/{course.invite_code}/", data["inviteUrl"])
        self.assertTrue(course.cover.name.endswith(".webp"))
        with Image.open(course.cover.path) as img:
            self.assertEqual(max(img.size), 1280)

    def test_new_course_reaches_students(self):
        learner = self.student()
        draft = self.save(full_course(title="Flutter for Beginners")).json()["course"]
        course = Course.objects.get(pk=draft["id"])
        # A draft is invisible to students and nobody is told about it
        self.client.force_login(learner)
        self.assertNotIn(course.pk, [c["id"] for c in self.client.get("/courses/api/state/").json()["courses"]])
        self.assertFalse(Notification.objects.filter(user=learner, key=f"new-course-{course.pk}").exists())
        # Publishing shows it as new and notifies each student once
        self.client.force_login(self.staff)
        self.save(full_course(title="Flutter for Beginners", status="published"), pk=course.pk)
        course.refresh_from_db()
        self.assertIsNotNone(course.published_at)
        self.save(full_course(title="Flutter for Beginners", status="published"), pk=course.pk)
        notes = Notification.objects.filter(key=f"new-course-{course.pk}")
        self.assertEqual(list(notes.values_list("user__email", flat=True)), [learner.email])  # staff aren't notified
        self.assertEqual(notes.get().link, f"browse/{course.pk}")
        self.client.force_login(learner)
        state = self.client.get("/courses/api/state/").json()
        new = next(c for c in state["courses"] if c["id"] == course.pk)
        self.assertTrue(new["isNew"])
        self.assertFalse(next(c for c in state["courses"] if c["title"] == "Git & GitHub for Beginners")["isNew"])

    def test_private_course_publishes_quietly_and_list_publish_notifies(self):
        learner = self.student()
        private = self.save(full_course(title="Private class", status="published", private=True)).json()["course"]
        self.assertFalse(Notification.objects.filter(user=learner, key=f"new-course-{private['id']}").exists())
        draft = self.save(full_course(title="Public class")).json()["course"]
        self.post(f"/courses/api/teach/courses/{draft['id']}/publish/")
        self.assertTrue(Notification.objects.filter(user=learner, key=f"new-course-{draft['id']}").exists())

    def test_publishing_in_the_admin_notifies(self):
        learner = self.student()
        course = Course.objects.create(title="Admin made", category="Data", instructor=Instructor.objects.first(), description="x", is_published=False)
        self.staff.is_superuser = True
        self.staff.save()
        self.client.post("/admin/academy/course/", {
            "form-TOTAL_FORMS": "1", "form-INITIAL_FORMS": "1", "form-0-id": course.pk,
            "form-0-is_published": "on", "form-0-display_order": "5", "_save": "Save",
        })
        course.refresh_from_db()
        self.assertTrue(course.is_published)
        self.assertTrue(Notification.objects.filter(user=learner, key=f"new-course-{course.pk}").exists())

    def test_move_to_drafts_and_delete(self):
        course = Course.objects.get(pk=self.save(full_course(status="published")).json()["course"]["id"])
        self.post(f"/courses/api/teach/courses/{course.pk}/unpublish/")
        course.refresh_from_db()
        self.assertFalse(course.is_published)
        # A course with learners (or a payment waiting) can't be deleted
        Enrollment.objects.create(user=self.student(), course=course, status=Enrollment.PENDING, payment_reference="MP1")
        response = self.post(f"/courses/api/teach/courses/{course.pk}/delete/")
        self.assertEqual(response.status_code, 400)
        self.assertIn("drafts", response.json()["error"])
        course.enrollments.all().delete()
        data = self.post(f"/courses/api/teach/courses/{course.pk}/delete/").json()
        self.assertFalse(Course.objects.filter(pk=course.pk).exists())
        self.assertFalse(Lesson.objects.filter(section__course_id=course.pk).exists())
        self.assertNotIn(course.pk, [c["id"] for c in data["state"]["courses"]])

    def test_publish_from_the_course_list(self):
        course = Course.objects.create(title="Hi", category="Data", instructor=Instructor.objects.first(), description="x", is_published=False)
        self.assertEqual(self.post(f"/courses/api/teach/courses/{course.pk}/publish/").status_code, 400)
        draft = self.save(full_course()).json()["course"]
        self.assertEqual(self.post(f"/courses/api/teach/courses/{draft['id']}/publish/").status_code, 200)
        self.assertTrue(Course.objects.get(pk=draft["id"]).is_published)


class LessonContentTests(TeachTestCase):
    def setUp(self):
        super().setUp()
        self.course = Course.objects.get(pk=self.save(full_course()).json()["course"]["id"])
        self.video, _, _, self.quiz = self.course.ordered_lessons()

    def test_video_link_must_be_youtube_or_vimeo(self):
        url = f"/courses/api/teach/lessons/{self.video.pk}/"
        self.assertEqual(self.post(url, {"videoUrl": "https://example.com/v.mp4"}).status_code, 400)
        data = self.post(url, {"videoUrl": "https://youtu.be/dQw4w9WgXcQ", "points": "One\nTwo", "body": "Hello"}).json()
        self.assertEqual(data["lesson"]["videoUrl"], "https://youtu.be/dQw4w9WgXcQ")
        self.video.refresh_from_db()
        self.assertIn("youtube-nocookie.com/embed/dQw4w9WgXcQ", self.video.embed_url)

    def test_quiz_questions_are_validated_and_saved(self):
        url = f"/courses/api/teach/lessons/{self.quiz.pk}/"
        bad = {"questions": [{"text": "Q?", "options": ["Only one", "", "", ""], "correct": 0}]}
        self.assertIn("two answer options", self.post(url, bad).json()["error"])
        no_answer = {"questions": [{"text": "Q?", "options": ["A", "B", "", ""], "correct": -1}]}
        self.assertIn("correct answer", self.post(url, no_answer).json()["error"])
        good = {"timeLimit": 15, "dueDays": 7, "questions": [
            {"text": "What is a widget?", "options": ["A building block", "", "A database", "A server"], "correct": 3, "explanation": "No."},
            {"text": "", "options": ["", "", "", ""], "correct": -1},  # empty card is ignored
        ]}
        data = self.post(url, good).json()
        q = Question.objects.get(lesson=self.quiz)
        self.assertEqual(q.options, ["A building block", "A database", "A server"])
        self.assertEqual(q.correct_index, 2)  # “A server”, after the empty option was removed
        self.quiz.refresh_from_db()
        self.assertEqual((self.quiz.time_limit, self.quiz.due_days), (15, 7))
        lesson_row = data["course"]["sections"][1]["lessons"][1]
        self.assertEqual((lesson_row["note"], lesson_row["ready"]), ("1 question", True))

    def test_downloads_upload_and_delete(self):
        url = f"/courses/api/teach/lessons/{self.video.pk}/resources/"
        bad = SimpleUploadedFile("tool.exe", b"MZ")
        self.assertEqual(self.client.post(url, {"file": bad}).status_code, 400)
        good = SimpleUploadedFile("slides.pdf", b"%PDF-1.4 test")
        resources = self.client.post(url, {"file": good}).json()["lesson"]["resources"]
        self.assertEqual(resources[0]["name"], "slides.pdf")
        rid = resources[0]["id"]
        self.assertEqual(self.post(f"/courses/api/teach/resources/{rid}/delete/").json()["lesson"]["resources"], [])
        self.assertFalse(LessonResource.objects.exists())


class TeachingTests(TeachTestCase):
    def setUp(self):
        super().setUp()
        self.learner = self.student()
        self.course = Course.objects.get(title="Python Programming for Beginners")
        self.enrollment = Enrollment.objects.create(user=self.learner, course=self.course, activated_at=timezone.now())
        self.assignment = Lesson.objects.get(section__course=self.course, kind=Lesson.ASSIGNMENT)

    def test_grade_with_rubric_notifies_with_feedback(self):
        sub = Submission.objects.create(user=self.learner, lesson=self.assignment, note="My tracker")
        state = self.client.get("/courses/teach/").context["state"]
        self.assertEqual([s["id"] for s in state["submissions"]], [sub.pk])
        data = self.post(f"/courses/api/teach/submissions/{sub.pk}/grade/", {"rubric": [25, 20, 18, 22], "feedback": "Nice work"}).json()
        sub.refresh_from_db()
        self.assertEqual((sub.score, sub.rubric), (85, [25, 20, 18, 22]))
        self.assertEqual(data["state"]["submissions"], [])
        note = Notification.objects.get(user=self.learner, message__contains="was graded: 85%")
        self.assertEqual(note.body, "Nice work")

    def test_resubmission_reopens_the_assignment(self):
        sub = Submission.objects.create(user=self.learner, lesson=self.assignment, note="Draft")
        self.post(f"/courses/api/teach/submissions/{sub.pk}/resubmit/", {"feedback": "Add file saving"})
        self.client.force_login(self.learner)
        task = next(t for t in self.client.get("/courses/api/state/").json()["tasks"] if t["id"] == self.assignment.pk)
        self.assertEqual((task["status"], task["resubmit"], task["feedback"]), ("todo", True, "Add file saving"))
        response = self.client.post(f"/courses/api/assignments/{self.assignment.pk}/submit/", {"note": "Version 2"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Submission.objects.filter(user=self.learner, lesson=self.assignment).count(), 2)
        self.client.force_login(self.staff)
        queue = self.client.get("/courses/teach/").context["state"]["submissions"]
        self.assertEqual([s["text"] for s in queue], ["Version 2"])

    def test_answer_question_announce_message_and_remind(self):
        question = LessonQuestion.objects.create(user=self.learner, lesson=self.assignment, text="How big?")
        self.post(f"/courses/api/teach/questions/{question.pk}/answer/", {"answer": "About 50 lines."})
        question.refresh_from_db()
        self.assertEqual(question.answer, "About 50 lines.")

        data = self.post("/courses/api/teach/announcements/", {"course": "all", "subject": "Live session", "body": "Thursday 6 PM", "email": True}).json()
        self.assertEqual(data["reach"], 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.learner.email, mail.outbox[0].bcc)
        self.assertEqual(Announcement.objects.get().reach, 1)

        self.post(f"/courses/api/teach/learners/{self.enrollment.pk}/message/", {"body": "Hi Keza, great start!"})
        self.post(f"/courses/api/teach/learners/{self.enrollment.pk}/remind/")
        messages = list(Notification.objects.filter(user=self.learner).values_list("message", "body"))
        self.assertTrue(any("was answered" in m for m, _ in messages))
        self.assertTrue(any(m.startswith("New announcement") for m, _ in messages))
        self.assertTrue(any("sent you a message" in m and b == "Hi Keza, great start!" for m, b in messages))
        self.assertTrue(any(m.startswith("A reminder") for m, _ in messages))

        self.client.force_login(self.learner)
        state = self.client.get("/courses/api/state/").json()
        self.assertEqual(state["announcements"][0]["title"], "Live session")
        self.assertTrue(any(n["body"] == "Hi Keza, great start!" for n in state["notifications"]))

    def test_learners_analytics_csv_and_notifications(self):
        quiz = next(lesson for lesson in self.course.ordered_lessons() if lesson.kind == Lesson.QUIZ)
        self.client.force_login(self.learner)
        self.post(f"/courses/api/quizzes/{quiz.pk}/submit/", {"answers": [q.correct_index for q in quiz.questions.all()]})
        self.client.force_login(self.staff)
        state = self.client.get("/courses/teach/").context["state"]
        row = next(l for l in state["learners"] if l["id"] == self.enrollment.pk)
        self.assertEqual((row["name"], row["quiz"], row["status"]), ("Keza Uwase", 100, "ontrack"))
        self.assertTrue(any(f["verb"].startswith("scored") for f in state["feed"]))
        self.assertTrue(any(n["unread"] for n in state["notifications"]))
        self.post("/courses/api/teach/notifications/read/")
        self.assertFalse(any(n["unread"] for n in self.client.get("/courses/teach/").context["state"]["notifications"]))

        data = self.client.get(f"/courses/api/teach/courses/{self.course.pk}/analytics/").json()
        self.assertEqual(data["drop"][0]["value"], 100)
        self.assertEqual(data["dist"][-1], 1)  # one learner averaging 90–100
        self.assertEqual(data["quizzes"][0][1:], [1, 100, 100])

        csv_text = self.client.get(f"/courses/teach/learners.csv?course={self.course.pk}").content.decode("utf-8-sig")
        self.assertIn("Keza Uwase,keza@example.org,Python Programming for Beginners", csv_text)
        self.assertNotIn("Keza", self.client.get("/courses/teach/learners.csv?status=done").content.decode("utf-8-sig"))

    def test_earnings_count_confirmed_payments(self):
        web = Course.objects.get(title="Introduction to Web Development")
        pending = Enrollment.objects.create(user=self.learner, course=web, status=Enrollment.PENDING, payment_reference="MP1")
        activate_enrollment(pending)
        pending.refresh_from_db()
        self.assertEqual(pending.amount, 20000)
        state = self.client.get("/courses/teach/").context["state"]
        self.assertEqual(next(c for c in state["courses"] if c["id"] == web.pk)["earnings"], 20000)  # staff see the full amount


class CourseSwitchTests(TeachTestCase):
    """The builder's switches change what students can do."""

    def setUp(self):
        super().setUp()
        self.learner = self.student()

    def enroll(self, course, days_ago=0):
        return Enrollment.objects.create(user=self.learner, course=course, activated_at=timezone.now() - timedelta(days=days_ago))

    def test_weekly_release_locks_later_sections(self):
        course = Course.objects.get(pk=self.save(full_course(status="published", drip=True)).json()["course"]["id"])
        enrollment = self.enroll(course)
        LessonCompletion.objects.create(enrollment=enrollment, lesson=course.ordered_lessons()[0])
        LessonCompletion.objects.create(enrollment=enrollment, lesson=course.ordered_lessons()[1])
        self.client.force_login(self.learner)
        third = course.ordered_lessons()[2]
        response = self.client.get(f"/courses/api/lessons/{third.pk}/")
        self.assertEqual(response.status_code, 403)
        self.assertIn("opens on", response.json()["error"])
        drip = self.client.get("/courses/api/state/").json()["drip"][str(course.pk)]
        self.assertEqual(drip["unlocked"], 1)
        Enrollment.objects.filter(pk=enrollment.pk).update(activated_at=timezone.now() - timedelta(days=8))
        self.assertEqual(self.client.get(f"/courses/api/lessons/{third.pk}/").status_code, 200)

    def test_private_course_needs_the_invite_link(self):
        data = self.save(full_course(status="published", private=True)).json()["course"]
        course = Course.objects.get(pk=data["id"])
        self.client.force_login(self.learner)
        state = self.client.get("/courses/api/state/").json()
        self.assertNotIn(course.pk, [c["id"] for c in state["courses"]])
        self.assertEqual(self.post(f"/courses/api/courses/{course.pk}/enroll/").status_code, 403)
        response = self.client.get(f"/courses/join/{course.invite_code}/")
        self.assertRedirects(response, f"/courses/#/learn/{course.pk}", fetch_redirect_response=False)
        self.assertTrue(Enrollment.objects.filter(user=self.learner, course=course, status=Enrollment.ACTIVE).exists())
        self.assertIn(course.pk, [c["id"] for c in self.client.get("/courses/api/state/").json()["courses"]])

    def test_invite_link_survives_sign_up(self):
        data = self.save(full_course(status="published", private=True, pricing="paid", price=5000)).json()["course"]
        code = Course.objects.get(pk=data["id"]).invite_code
        self.client.logout()
        join = f"/courses/join/{code}/"
        self.assertRedirects(self.client.get(join), f"/courses/login/?next={join}")
        response = self.client.post(f"/courses/signup/?next={join}", {
            "first_name": "New", "last_name": "Learner", "email": "new@example.org",
            "password1": "learn-flutter-77", "password2": "learn-flutter-77", "next": join,
        })
        self.assertRedirects(response, join, fetch_redirect_response=False)
        self.assertRedirects(self.client.get(join), f"/courses/#/browse/{data['id']}", fetch_redirect_response=False)
        self.assertEqual(self.post(f"/courses/api/courses/{data['id']}/enroll/", {"reference": "MP777"}).status_code, 200)

    def test_q_and_a_and_certificate_switches(self):
        course = Course.objects.get(pk=self.save(full_course(status="published", qa=False, cert=False)).json()["course"]["id"])
        Question.objects.create(lesson=course.ordered_lessons()[3], text="Q?", option_1="A", option_2="B", correct=1)
        self.enroll(course)
        self.client.force_login(self.learner)
        first = course.ordered_lessons()[0]
        self.assertFalse(self.client.get(f"/courses/api/lessons/{first.pk}/").json()["qaEnabled"])
        self.assertEqual(self.post(f"/courses/api/lessons/{first.pk}/questions/", {"text": "Hi"}).status_code, 403)
        for lesson in course.ordered_lessons():
            if lesson.kind == Lesson.QUIZ:
                self.post(f"/courses/api/quizzes/{lesson.pk}/submit/", {"answers": [0]})
            else:
                self.post(f"/courses/api/lessons/{lesson.pk}/complete/")
        enrollment = Enrollment.objects.get(user=self.learner, course=course)
        self.assertIsNotNone(enrollment.completed_at)
        self.assertFalse(Certificate.objects.filter(enrollment=enrollment).exists())

    def test_payouts_only_for_instructor_profiles(self):
        self.assertEqual(self.post("/courses/api/teach/payouts/", {"number": "0788"}).status_code, 403)
        profile = Instructor.objects.first()
        profile.user = self.staff
        profile.save()
        self.post("/courses/api/teach/payouts/", {"number": "0788 000 111", "name": "Patrick H."})
        profile.refresh_from_db()
        self.assertEqual((profile.payout_number, profile.payout_name), ("0788 000 111", "Patrick H."))


class PreviewAndCheckTests(TeachTestCase):
    """Instructors can see a course the way learners see it, and find out why one is hidden."""

    def course_ids(self, response):
        return {c["id"] for c in response.context["state"]["courses"]}

    def test_instructor_previews_a_draft_as_a_learner(self):
        pk = self.save(full_course()).json()["course"]["id"]
        response = self.client.get(f"/courses/?preview={pk}")
        self.assertTemplateUsed(response, "academy/dashboard.html")
        self.assertIn(pk, self.course_ids(response))
        self.assertContains(response, "Learner preview of")
        self.assertContains(response, "draft")
        self.assertContains(response, 'data-preview="1"')

    def test_preview_is_ignored_for_learners_and_other_instructors(self):
        pk = self.save(full_course()).json()["course"]["id"]
        self.client.force_login(self.student())
        response = self.client.get(f"/courses/?preview={pk}")
        self.assertNotIn(pk, self.course_ids(response))
        self.assertNotContains(response, "Learner preview of")

        other = User.objects.create_user("teacher@example.org", "teacher@example.org", "pass-12345!", is_staff=True)
        Instructor.objects.create(name="Other Teacher", user=other)
        self.client.force_login(other)
        self.assertRedirects(self.client.get(f"/courses/?preview={pk}"), "/courses/teach/", fetch_redirect_response=False)

    def test_course_pages_are_never_cached(self):
        response = self.client.get("/courses/teach/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-cache", response["Cache-Control"])
        self.client.force_login(self.student())
        for url in ("/courses/", "/courses/api/state/"):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertIn("no-cache", response["Cache-Control"])

    def test_check_courses_explains_hidden_courses(self):
        from django.core.management import call_command

        self.save(full_course("Draft Flutter"))
        self.save(full_course("Secret Flutter", status="published", private=True))
        self.save(full_course("Open Flutter", status="published"))
        out = io.StringIO()
        call_command("check_courses", stdout=out, no_color=True)
        lines = out.getvalue().splitlines()
        row = {title: (lines[i], lines[i + 1]) for i, line in enumerate(lines) for title in
               ("Draft Flutter", "Secret Flutter", "Open Flutter") if title in line}
        self.assertIn("HIDDEN", row["Draft Flutter"][0])
        self.assertIn("press Publish", row["Draft Flutter"][1])
        self.assertIn("HIDDEN", row["Secret Flutter"][0])
        self.assertIn("turn off Private", row["Secret Flutter"][1])
        self.assertIn("VISIBLE", row["Open Flutter"][0])
