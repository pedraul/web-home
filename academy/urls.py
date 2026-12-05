from django.contrib.auth import views as auth_views
from django.urls import path

from . import teach, views


app_name = "academy"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("signup/", views.signup, name="signup"),
    path("logout/", auth_views.LogoutView.as_view(next_page="home"), name="logout"),
    path("certificates/<str:code>/", views.certificate_print, name="certificate"),
    path("verify/<str:code>/", views.verify, name="verify"),
    path("join/<str:code>/", views.join, name="join"),
    path("teach/", teach.dashboard, name="teach"),
    path("teach/learners.csv", teach.learners_csv, name="teach_learners_csv"),

    path("api/state/", views.api_state, name="api_state"),
    path("api/courses/<int:pk>/enroll/", views.api_enroll, name="api_enroll"),
    path("api/courses/<int:pk>/rate/", views.api_rate, name="api_rate"),
    path("api/lessons/<int:pk>/", views.api_lesson, name="api_lesson"),
    path("api/lessons/<int:pk>/complete/", views.api_complete, name="api_complete"),
    path("api/lessons/<int:pk>/note/", views.api_note, name="api_note"),
    path("api/lessons/<int:pk>/questions/", views.api_question, name="api_question"),
    path("api/quizzes/<int:pk>/", views.api_quiz, name="api_quiz"),
    path("api/quizzes/<int:pk>/submit/", views.api_quiz_submit, name="api_quiz_submit"),
    path("api/assignments/<int:pk>/submit/", views.api_assignment, name="api_assignment"),
    path("api/notifications/read/", views.api_notifications_read, name="api_notifications_read"),
    path("api/profile/", views.api_profile, name="api_profile"),
    path("api/password/", views.api_password, name="api_password"),

    # Instructor dashboard
    path("api/teach/courses/", teach.api_course_save, name="teach_course_create"),
    path("api/teach/courses/<int:pk>/", teach.api_course, name="teach_course"),
    path("api/teach/courses/<int:pk>/save/", teach.api_course_save, name="teach_course_save"),
    path("api/teach/courses/<int:pk>/publish/", teach.api_course_publish, name="teach_course_publish"),
    path("api/teach/courses/<int:pk>/unpublish/", teach.api_course_unpublish, name="teach_course_unpublish"),
    path("api/teach/courses/<int:pk>/delete/", teach.api_course_delete, name="teach_course_delete"),
    path("api/teach/courses/<int:pk>/analytics/", teach.api_analytics, name="teach_analytics"),
    path("api/teach/lessons/<int:pk>/", teach.api_lesson_content, name="teach_lesson"),
    path("api/teach/lessons/<int:pk>/resources/", teach.api_lesson_resource, name="teach_lesson_resource"),
    path("api/teach/resources/<int:pk>/delete/", teach.api_resource_delete, name="teach_resource_delete"),
    path("api/teach/submissions/<int:pk>/grade/", teach.api_grade, name="teach_grade"),
    path("api/teach/submissions/<int:pk>/resubmit/", teach.api_resubmit, name="teach_resubmit"),
    path("api/teach/questions/<int:pk>/answer/", teach.api_answer, name="teach_answer"),
    path("api/teach/announcements/", teach.api_announce, name="teach_announce"),
    path("api/teach/learners/<int:pk>/message/", teach.api_message, name="teach_message"),
    path("api/teach/learners/<int:pk>/remind/", teach.api_remind, name="teach_remind"),
    path("api/teach/notifications/read/", teach.api_notifications_read, name="teach_notifications_read"),
    path("api/teach/payouts/", teach.api_payouts, name="teach_payouts"),
]
