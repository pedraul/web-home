import re
import secrets
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify

from services.images import to_webp


CATEGORIES = [
    ("Digital Skills", "Digital Skills"),
    ("Programming", "Programming"),
    ("Web Development", "Web Development"),
    ("Data", "Data"),
    ("Design", "Design"),
    ("Cybersecurity", "Cybersecurity"),
]
LEVELS = [("Beginner", "Beginner"), ("Intermediate", "Intermediate"), ("Advanced", "Advanced")]
LANGUAGES = [("English", "English"), ("Kinyarwanda", "Kinyarwanda"), ("French", "French")]
# Card icon and colours a new course gets from its category (the course builder preview uses the same).
CATEGORY_STYLE = {
    "Digital Skills": ("globe", "#0b6470", "#22b8c6"),
    "Programming": ("terminal", "#0b6b3c", "#34c07c"),
    "Web Development": ("code", "#4224a8", "#8b6cff"),
    "Data": ("chart", "#0b5c66", "#2aa7b5"),
    "Design": ("pen", "#be185d", "#fb7185"),
    "Cybersecurity": ("shield", "#0d2470", "#3c76ff"),
}
# Icon names from static/academy/js/dashboard.js
ICONS = [
    ("code", "Code"), ("terminal", "Terminal"), ("braces", "Braces"), ("layers", "Layers"),
    ("globe", "Globe"), ("file", "Document"), ("chart", "Chart"), ("database", "Database"),
    ("shield", "Shield"), ("pen", "Pen"), ("git", "Git branch"), ("megaphone", "Megaphone"),
    ("video", "Video"), ("book", "Book"), ("cap", "Graduation cap"),
]
hex_color = RegexValidator(r"^#[0-9a-fA-F]{6}$", "Use a colour like #1747d6.")


class Instructor(models.Model):
    name = models.CharField(max_length=100)
    headline = models.CharField(max_length=120, blank=True, help_text="For example: Software engineer.")
    payout_number = models.CharField("payout Mobile Money number", max_length=40, blank=True)
    payout_name = models.CharField("payout account name", max_length=100, blank=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="instructor_profile",
        help_text="Optional: the staff account this instructor signs in with.",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Course(models.Model):
    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, unique=True, blank=True)
    subtitle = models.CharField("short description", max_length=140, blank=True)
    category = models.CharField(max_length=30, choices=CATEGORIES)
    level = models.CharField(max_length=20, choices=LEVELS, default="Beginner")
    instructor = models.ForeignKey(Instructor, on_delete=models.PROTECT, related_name="courses")
    description = models.TextField(max_length=2000)
    language = models.CharField(max_length=20, choices=LANGUAGES, default="English")
    cover = models.ImageField(upload_to="course-covers/", blank=True, help_text="Optional picture for the course card.")
    hours = models.PositiveSmallIntegerField("length in hours", default=6)
    price = models.PositiveIntegerField("price (RWF)", default=0, help_text="0 makes the course free.")
    icon = models.CharField(max_length=20, choices=ICONS, default="code")
    color_from = models.CharField("gradient start", max_length=7, default="#0d2f9e", validators=[hex_color])
    color_to = models.CharField("gradient end", max_length=7, default="#4f80ff", validators=[hex_color])
    pass_mark = models.PositiveSmallIntegerField(
        "quiz pass mark (%)", default=70, validators=[MaxValueValidator(100)],
        help_text="Used by every quiz in the course.",
    )
    has_certificate = models.BooleanField("certificate of completion", default=True)
    allow_questions = models.BooleanField("allow Q&A", default=True)
    drip = models.BooleanField("release lessons weekly", default=False, help_text="Unlock one section per week.")
    is_private = models.BooleanField(
        "private course", default=False, help_text="Hidden from the catalogue; learners join with the invite link.",
    )
    invite_code = models.CharField(max_length=24, unique=True, null=True, blank=True, editable=False)
    is_published = models.BooleanField("published", default=True)
    published_at = models.DateTimeField(
        null=True, blank=True, editable=False, help_text="When the course was first published (for the “New” label).",
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:70] or "course"
            slug, n = base, 2
            while Course.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        if self.is_published and not self.published_at:
            was_live = self.pk and Course.objects.filter(pk=self.pk, is_published=True).exists()
            if not was_live:
                self.published_at = timezone.now()
        if self.is_private and not self.invite_code:
            self.invite_code = secrets.token_urlsafe(9)
        if self.cover and not self.cover._committed:
            try:
                to_webp(self.cover, "cover")
            except ValueError:
                pass  # keep the original file if Pillow cannot convert it
        super().save(*args, **kwargs)

    def ordered_lessons(self):
        """Every lesson in course order: by section, then by lesson."""
        return list(
            Lesson.objects.filter(section__course=self)
            .select_related("section")
            .order_by("section__order", "section_id", "order", "id")
        )


class Section(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sections")
    title = models.CharField(max_length=120)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.course.title} › {self.title}"


YOUTUBE = re.compile(r"(?:youtube\.com/(?:watch\?v=|embed/|shorts/)|youtu\.be/)([\w-]{11})")
VIMEO = re.compile(r"vimeo\.com/(?:video/)?(\d+)")


class Lesson(models.Model):
    VIDEO, READING, QUIZ, ASSIGNMENT = "video", "reading", "quiz", "assignment"
    KINDS = [(VIDEO, "Video"), (READING, "Reading"), (QUIZ, "Quiz"), (ASSIGNMENT, "Assignment")]

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=160)
    kind = models.CharField(max_length=12, choices=KINDS, default=VIDEO)
    minutes = models.PositiveSmallIntegerField(default=10, help_text="Length of a video or reading, in minutes.")
    video_url = models.URLField(
        blank=True, help_text="YouTube or Vimeo link. Leave empty until the video is ready.",
    )
    body = models.TextField(
        "lesson text", blank=True,
        help_text="Shown under the lesson. Leave an empty line between paragraphs; start lines with “- ” for bullets.",
    )
    key_points = models.TextField("what you’ll learn", blank=True, help_text="One point per line.")
    brief = models.TextField("assignment brief", blank=True, help_text="Assignments: what the student must hand in.")
    due_days = models.PositiveSmallIntegerField(
        null=True, blank=True,
        help_text="Quizzes and assignments: due this many days after the student starts the course.",
    )
    pass_mark = models.PositiveSmallIntegerField(default=70, validators=[MaxValueValidator(100)])
    time_limit = models.PositiveSmallIntegerField("time limit (minutes)", default=10, validators=[MinValueValidator(1)])
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def course(self):
        return self.section.course

    @property
    def is_task(self):
        return self.kind in (self.QUIZ, self.ASSIGNMENT)

    def duration_label(self, question_count=None):
        if self.kind == self.QUIZ:
            n = self.questions.count() if question_count is None else question_count
            return f"{n} question{'' if n == 1 else 's'}"
        if self.kind == self.ASSIGNMENT:
            return "Project"
        return f"{self.minutes} min"

    @property
    def embed_url(self):
        """A privacy-friendly embed address for YouTube or Vimeo links, else ''."""
        if m := YOUTUBE.search(self.video_url or ""):
            return f"https://www.youtube-nocookie.com/embed/{m.group(1)}?rel=0"
        if m := VIMEO.search(self.video_url or ""):
            return f"https://player.vimeo.com/video/{m.group(1)}"
        return ""


def resource_upload_to(instance, filename):
    return f"course-resources/{uuid.uuid4().hex[:12]}/{filename}"


class LessonResource(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="resources")
    title = models.CharField(max_length=160, blank=True, help_text="Defaults to the file name.")
    file = models.FileField(upload_to=resource_upload_to)

    class Meta:
        ordering = ["id"]
        verbose_name = "download"

    def __str__(self):
        return self.title or self.file.name.rsplit("/", 1)[-1]


class Question(models.Model):
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="questions", limit_choices_to={"kind": Lesson.QUIZ},
    )
    text = models.CharField("question", max_length=300)
    option_1 = models.CharField(max_length=200)
    option_2 = models.CharField(max_length=200)
    option_3 = models.CharField(max_length=200, blank=True)
    option_4 = models.CharField(max_length=200, blank=True)
    correct = models.PositiveSmallIntegerField(
        "correct option", choices=[(1, "Option 1"), (2, "Option 2"), (3, "Option 3"), (4, "Option 4")],
    )
    explanation = models.CharField(max_length=300, blank=True, help_text="Shown after the student submits.")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.text

    @property
    def options(self):
        return [o for o in (self.option_1, self.option_2, self.option_3, self.option_4) if o]

    @property
    def correct_index(self):
        """Position of the correct answer in `options` (0-based)."""
        return self.correct - 1

    def clean(self):
        if self.correct and not getattr(self, f"option_{self.correct}", ""):
            raise ValidationError({"correct": "The correct option can’t be empty."})
        if self.option_4 and not self.option_3:
            raise ValidationError({"option_3": "Fill in option 3 before option 4."})


class Enrollment(models.Model):
    ACTIVE, PENDING = "active", "pending"
    STATUSES = [(ACTIVE, "Active"), (PENDING, "Awaiting payment confirmation")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=10, choices=STATUSES, default=ACTIVE)
    payment_reference = models.CharField(
        max_length=60, blank=True, help_text="Mobile Money transaction ID given by the student.",
    )
    amount = models.PositiveIntegerField("amount paid (RWF)", default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)
    last_opened_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-enrolled_at"]
        constraints = [models.UniqueConstraint(fields=["user", "course"], name="one_enrollment_per_course")]

    def __str__(self):
        return f"{self.user} — {self.course}"


class LessonCompletion(models.Model):
    enrollment = models.ForeignKey(Enrollment, on_delete=models.CASCADE, related_name="completions")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="completions")
    completed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["enrollment", "lesson"], name="complete_lesson_once")]


class QuizAttempt(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="attempts")
    answers = models.JSONField(default=list)
    score = models.PositiveSmallIntegerField()
    passed = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


def submission_upload_to(instance, filename):
    # A random folder keeps uploaded work unguessable.
    return f"submissions/{uuid.uuid4().hex}/{filename}"


class Submission(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="submissions")
    file = models.FileField(upload_to=submission_upload_to, blank=True)
    note = models.TextField("student comment", max_length=2000, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)], help_text="Out of 100. Saving a score grades the work.",
    )
    feedback = models.TextField(blank=True)
    rubric = models.JSONField(default=list, blank=True)
    resubmit_requested = models.BooleanField(
        default=False, help_text="The student was asked to hand in this assignment again.",
    )
    graded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "assignment submission"

    def __str__(self):
        return f"{self.lesson} — {self.user}"

    @property
    def status(self):
        if self.resubmit_requested:
            return "todo"
        return "graded" if self.score is not None else "submitted"


class LessonNote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_notes")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="notes")
    text = models.TextField(max_length=5000, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "lesson"], name="one_note_per_lesson")]


class LessonQuestion(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="student_questions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="lesson_questions")
    text = models.TextField("question", max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    answer = models.TextField(blank=True, help_text="Type a reply; the student is notified when you save.")
    answered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "student question"

    def __str__(self):
        return self.text[:80]


class Announcement(models.Model):
    course = models.ForeignKey(
        Course, null=True, blank=True, on_delete=models.CASCADE, related_name="announcements",
        help_text="Leave empty to show it to every student.",
    )
    author = models.ForeignKey(Instructor, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=160)
    body = models.TextField(max_length=1000, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField("published", default=True)
    reach = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="course_notifications")
    message = models.CharField(max_length=240, help_text="Wrap words in **double stars** to make them bold.")
    detail = models.CharField(max_length=160, blank=True)
    body = models.TextField(blank=True, help_text="Longer text, e.g. a message from an instructor.")
    icon = models.CharField(max_length=20, default="bell")
    link = models.CharField(max_length=80, blank=True, help_text="Dashboard route, e.g. tasks or learn/3.")
    key = models.CharField(max_length=80, blank=True, help_text="Prevents duplicate reminders.")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], condition=~Q(key=""), name="one_notification_per_key"),
        ]

    def __str__(self):
        return self.message


class Certificate(models.Model):
    enrollment = models.OneToOneField(Enrollment, on_delete=models.CASCADE, related_name="certificate")
    code = models.CharField(max_length=20, unique=True)
    grade = models.CharField(max_length=20, default="Pass")
    issued_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-issued_at"]

    def __str__(self):
        return self.code

    @staticmethod
    def new_code():
        year = timezone.localdate().year
        while True:
            code = f"MZ-{year}-{secrets.randbelow(90000) + 10000}"
            if not Certificate.objects.filter(code=code).exists():
                return code


class CourseRating(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="course_ratings")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="ratings")
    stars = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "course"], name="one_rating_per_course")]


class TeacherSettings(models.Model):
    """Per-user state for the instructor dashboard."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teacher_settings")
    notifications_seen_at = models.DateTimeField(null=True, blank=True)


class StudyDay(models.Model):
    """Minutes a student spent learning on one day: feeds the activity chart and streak."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_days")
    date = models.DateField()
    minutes = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "date"], name="one_study_day")]
