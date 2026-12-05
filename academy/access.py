from .models import Course, Instructor


def teaching_scope(user):
    """The courses a user may manage in the instructor dashboard.

    Returns (instructor, courses): an account linked to an instructor profile manages that
    instructor's courses; other staff accounts manage every course (instructor is None).
    Returns None for everyone else.
    """
    if not user.is_authenticated:
        return None
    profile = Instructor.objects.filter(user=user).first()
    if profile:
        return profile, Course.objects.filter(instructor=profile)
    if user.is_staff:
        return None, Course.objects.all()
    return None


def can_teach(user):
    return teaching_scope(user) is not None
