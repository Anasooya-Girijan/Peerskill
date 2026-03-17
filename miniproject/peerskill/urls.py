from django.urls import path
from . import views

urlpatterns = [

    path("", views.home, name="home"),

    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    path("student-dashboard/", views.student_dashboard, name="student_dashboard"),
    path("faculty-dashboard/", views.faculty_dashboard, name="faculty_dashboard"),

    path("edit-profile/", views.edit_profile, name="edit_profile"),

    path("post-question/", views.post_question, name="post_question"),

    path("question/<int:question_id>/", views.question_detail, name="question_detail"),

    path("question/<int:question_id>/post/", views.post_answers, name="post_answers"),

    path("answer/<int:answer_id>/like/", views.like_answer, name="like_answer"),
    path("answer/<int:answer_id>/downvote/", views.downvote_answer, name="downvote_answer"),
    path("answer/<int:answer_id>/verify/", views.verify_answer, name="verify_answer"),
    path("answer/<int:answer_id>/comment/", views.add_comment, name="add_comment"),
    path("answer/<int:answer_id>/rate/", views.rate_answer, name="rate_answer"),
    path("answer/<int:answer_id>/edit/", views.edit_answer, name="edit_answer"),
    path("answer/<int:answer_id>/delete/", views.delete_answer, name="delete_answer"),
    path("question/<int:question_id>/edit/", views.edit_question, name="edit_question"),
    path("question/<int:question_id>/delete/", views.delete_question, name="delete_question"),
]