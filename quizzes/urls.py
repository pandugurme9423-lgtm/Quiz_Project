from django.urls import path

from . import views

app_name = "quizzes"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("quizzes/", views.quiz_list, name="quiz_list"),
    path("quizzes/start/", views.start_quiz, name="start_quiz"),
    path("attempt/<int:pk>/", views.take_quiz, name="take_quiz"),
    path("attempt/<int:pk>/submit/", views.submit_quiz, name="submit_quiz"),
    path("results/<int:pk>/", views.result_detail, name="result"),
    path("certificates/<uuid:certificate_id>/", views.certificate_detail, name="certificate"),
]
