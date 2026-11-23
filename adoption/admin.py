from django.contrib import admin

from .models import Choice, Dog, Question, QuizResult, Shelter


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 1


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "kind", "trait", "order")
    inlines = [ChoiceInline]


@admin.register(Dog)
class DogAdmin(admin.ModelAdmin):
    list_display = ("name", "breed", "shelter", "size", "energy", "adopted")
    list_filter = ("shelter", "size", "adopted")
    search_fields = ("name", "breed")


@admin.register(Shelter)
class ShelterAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "website")


@admin.register(QuizResult)
class QuizResultAdmin(admin.ModelAdmin):
    list_display = ("id", "created_at", "learn_correct", "learn_total", "chosen_dog")
    readonly_fields = ("created_at",)
