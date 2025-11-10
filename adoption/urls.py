from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("dogs/", views.dogs, name="dogs"),
    path("dogs/<int:dog_id>/", views.dog_detail, name="dog_detail"),
    path("quiz/", views.quiz, name="quiz"),
    path("results/<uuid:result_id>/", views.results, name="results"),
    path("results/<uuid:result_id>/choose/", views.choose_dog, name="choose_dog"),
    path("api/quiz/", views.quiz_questions, name="quiz_questions"),
    path("api/quiz/submit/", views.quiz_submit, name="quiz_submit"),
    path("api/shelters/nearby/", views.nearby_shelters, name="nearby_shelters"),
]
