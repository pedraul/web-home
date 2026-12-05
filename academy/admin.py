from django.contrib import admin, messages
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html

from .learning import activate_enrollment, notify, notify_new_course, notify_new_lesson
from .models import (
    Announcement, Certificate, Course, Enrollment, Instructor, Lesson, LessonQuestion, LessonResource,
    Question, QuizAttempt, Section, Submission,
)


@admin.register(Instructor)
class InstructorAdmin(admin.ModelAdmin):
    list_display = ("name", "headline", "user", "course_count")
    search_fields = ("name", "headline")
    autocomplete_fields = ("user",)
    fields = ("name", "headline", "user", "payout_number", "payout_name")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n=Count("courses"))

    @admin.display(description="courses", ordering="n")
    def course_count(self, obj):
        return obj.n


class SectionInline(admin.TabularInline):
    model = Section
    extra = 1
    fields = ("title", "order", "lesson_count")
    readonly_fields = ("lesson_count",)
    show_change_link = True

    @admin.display(description="lessons")
    def lesson_count(self, obj):
        return obj.lessons.count() if obj.pk else "—"


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "level", "instructor", "price_label", "learners", "is_published", "display_order")
    list_editable = ("is_published", "display_order")
    list_filter = ("is_published", "category", "level", "instructor")
    search_fields = ("title", "description")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [SectionInline]
    readonly_fields = ("invite_link",)
    fieldsets = [
        (None, {"fields": ("title", "subtitle", "description", "instructor", "category", "level", "language")}),
        ("Price and length", {"fields": ("price", "hours", "pass_mark")}),
        ("Card picture", {
            "description": "The course card shows the cover picture, or the icon on a gradient between these two colours.",
            "fields": ("cover", "icon", ("color_from", "color_to")),
        }),
        ("Settings", {"fields": ("has_certificate", "allow_questions", "drip", "is_private", "invite_link")}),
        ("Publishing", {"fields": ("is_published", "display_order", "slug")}),
    ]

    def save_model(self, request, obj, form, change):
        was_live = change and Course.objects.filter(pk=obj.pk, is_published=True).exists()
        super().save_model(request, obj, form, change)
        if obj.is_published and not was_live:
            notify_new_course(obj)

    @admin.display(description="invite link")
    def invite_link(self, obj):
        if not (obj.pk and obj.is_private and obj.invite_code):
            return "Shown here once the course is private and saved."
        return reverse("academy:join", args=[obj.invite_code])

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            n=Count("enrollments", filter=Q(enrollments__status=Enrollment.ACTIVE)),
        )

    @admin.display(description="price", ordering="price")
    def price_label(self, obj):
        return "Free" if obj.price == 0 else f"RWF {obj.price:,}"

    @admin.display(description="learners", ordering="n")
    def learners(self, obj):
        return obj.n


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = ("title", "kind", "minutes", "order")
    show_change_link = True


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    """Reached from a course: lists the lessons of one section."""

    list_display = ("title", "course", "order")
    list_filter = ("course",)
    inlines = [LessonInline]

    def get_model_perms(self, request):
        return {}  # hidden from the admin home; open sections from their course

    def save_formset(self, request, form, formset, change):
        new = [f.instance for f in formset.forms if f.has_changed() and not f.instance.pk and f.is_valid()]
        super().save_formset(request, form, formset, change)
        for lesson in new:
            if lesson.pk:
                notify_new_lesson(lesson)


class QuestionInline(admin.StackedInline):
    model = Question
    extra = 1
    fields = ("text", ("option_1", "option_2"), ("option_3", "option_4"), ("correct", "order"), "explanation")


class ResourceInline(admin.TabularInline):
    model = LessonResource
    extra = 1


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "course_title", "section", "kind", "order")
    list_filter = ("kind", "section__course")
    search_fields = ("title", "section__title", "section__course__title")
    list_select_related = ("section__course",)
    inlines = [QuestionInline, ResourceInline]
    fieldsets = [
        (None, {"fields": ("section", "title", "kind", "order")}),
        ("Video or reading", {"fields": ("minutes", "video_url", "key_points", "body")}),
        ("Quiz or assignment", {
            "description": "Quizzes: add the questions below. Assignments: write the brief.",
            "fields": ("brief", "due_days", "pass_mark", "time_limit"),
        }),
    ]

    @admin.display(description="course", ordering="section__course__title")
    def course_title(self, obj):
        return obj.section.course.title

    def save_model(self, request, obj, form, change):
        is_new = obj.pk is None
        super().save_model(request, obj, form, change)
        if is_new:
            notify_new_lesson(obj)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "status", "payment_reference", "amount", "enrolled_at", "completed_at")
    list_filter = ("status", "course")
    search_fields = ("user__email", "user__first_name", "user__last_name", "payment_reference", "course__title")
    list_select_related = ("user", "course")
    readonly_fields = ("amount", "enrolled_at", "activated_at", "last_opened_at", "completed_at")
    actions = ["confirm_payment"]
    autocomplete_fields = ("course",)
    raw_id_fields = ("user",)

    @admin.display(description="student", ordering="user__first_name")
    def student(self, obj):
        return obj.user.get_full_name() or obj.user.email

    @admin.action(description="Confirm payment and open the course")
    def confirm_payment(self, request, queryset):
        count = sum(activate_enrollment(e) for e in queryset.select_related("course__instructor", "user"))
        self.message_user(request, f"Opened {count} course(s). The students were notified.", messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        was_pending = change and Enrollment.objects.filter(pk=obj.pk, status=Enrollment.PENDING).exists()
        if was_pending and obj.status == Enrollment.ACTIVE:
            obj.status = Enrollment.PENDING  # let activate_enrollment record the date and notify
            super().save_model(request, obj, form, change)
            activate_enrollment(obj)
        else:
            if obj.status == Enrollment.ACTIVE and not obj.activated_at:
                obj.activated_at = timezone.now()
            super().save_model(request, obj, form, change)


class GradedFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "graded"

    def lookups(self, request, model_admin):
        return [("no", "Waiting for a grade"), ("yes", "Graded")]

    def queryset(self, request, queryset):
        if self.value() == "no":
            return queryset.filter(score__isnull=True)
        if self.value() == "yes":
            return queryset.filter(score__isnull=False)
        return queryset


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("lesson", "course_title", "student", "submitted_at", "score")
    list_filter = (GradedFilter, "lesson__section__course")
    search_fields = ("user__email", "user__first_name", "user__last_name", "lesson__title")
    list_select_related = ("user", "lesson__section__course")
    readonly_fields = ("user", "lesson", "download", "note", "submitted_at", "graded_at")
    fields = ("user", "lesson", "download", "note", "submitted_at", "score", "feedback", "graded_at")

    def has_add_permission(self, request):
        return False

    @admin.display(description="student")
    def student(self, obj):
        return obj.user.get_full_name() or obj.user.email

    @admin.display(description="course")
    def course_title(self, obj):
        return obj.lesson.section.course.title

    @admin.display(description="file")
    def download(self, obj):
        if not obj.file:
            return "No file — see the comment."
        return format_html('<a href="{}" target="_blank" rel="noopener">Download {}</a>', obj.file.url, obj.file.name.rsplit("/", 1)[-1])

    def save_model(self, request, obj, form, change):
        newly_graded = obj.score is not None and "score" in form.changed_data
        if newly_graded:
            obj.graded_at = timezone.now()
        super().save_model(request, obj, form, change)
        if newly_graded:
            notify(
                obj.user, f"Your assignment **{obj.lesson.title}** was graded: {obj.score}%",
                detail=obj.lesson.section.course.title, icon="checkc", link="tasks",
                key=f"graded-{obj.pk}-{obj.score}",
            )


@admin.register(LessonQuestion)
class LessonQuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "lesson", "student", "created_at", "answered")
    list_filter = (("answered_at", admin.EmptyFieldListFilter), "lesson__section__course")
    search_fields = ("text", "answer", "user__email")
    list_select_related = ("user", "lesson")
    readonly_fields = ("lesson", "user", "text", "created_at", "answered_at")
    fields = ("lesson", "user", "text", "created_at", "answer", "answered_at")

    def has_add_permission(self, request):
        return False

    @admin.display(description="student")
    def student(self, obj):
        return obj.user.get_full_name() or obj.user.email

    @admin.display(boolean=True)
    def answered(self, obj):
        return bool(obj.answer)

    def save_model(self, request, obj, form, change):
        newly_answered = obj.answer.strip() and "answer" in form.changed_data
        if newly_answered:
            obj.answered_at = timezone.now()
        super().save_model(request, obj, form, change)
        if newly_answered:
            course = obj.lesson.section.course
            notify(
                obj.user, f"Your question on **{obj.lesson.title}** was answered",
                detail=course.instructor.name, icon="message", link=f"learn/{course.pk}",
                key=f"answered-{obj.pk}",
            )


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "author", "created_at", "is_published")
    list_editable = ("is_published",)
    list_filter = ("is_published", "course")


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("code", "student", "course", "grade", "issued_at", "verify_link")
    search_fields = ("code", "enrollment__user__email", "enrollment__user__last_name")
    list_select_related = ("enrollment__user", "enrollment__course")
    readonly_fields = ("enrollment", "code", "grade", "issued_at")

    def has_add_permission(self, request):
        return False

    @admin.display(description="student")
    def student(self, obj):
        return obj.enrollment.user.get_full_name() or obj.enrollment.user.email

    @admin.display(description="course")
    def course(self, obj):
        return obj.enrollment.course

    @admin.display(description="verify")
    def verify_link(self, obj):
        return format_html('<a href="{}" target="_blank" rel="noopener">Open</a>', reverse("academy:verify", args=[obj.code]))


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    """Read-only quiz results."""

    list_display = ("lesson", "student", "score", "passed", "created_at")
    list_filter = ("passed", "lesson__section__course")
    search_fields = ("user__email", "user__first_name", "user__last_name", "lesson__title")
    list_select_related = ("user", "lesson")

    @admin.display(description="student")
    def student(self, obj):
        return obj.user.get_full_name() or obj.user.email

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
