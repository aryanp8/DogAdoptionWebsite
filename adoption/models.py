import uuid

from django.db import models


class Shelter(models.Model):
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=200)
    city = models.CharField(max_length=80)
    website = models.URLField(max_length=300)
    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self) -> str:
        return self.name


class Dog(models.Model):
    SIZES = [("small", "Small"), ("medium", "Medium"), ("large", "Large")]
    SEXES = [("M", "Male"), ("F", "Female")]

    shelter = models.ForeignKey(Shelter, on_delete=models.CASCADE, related_name="dogs")
    name = models.CharField(max_length=60)
    breed = models.CharField(max_length=80)
    sex = models.CharField(max_length=1, choices=SEXES)
    age_years = models.FloatField()
    size = models.CharField(max_length=6, choices=SIZES)
    # 1 (low) to 5 (high)
    energy = models.PositiveSmallIntegerField()
    independence = models.PositiveSmallIntegerField()
    # 1 = fine for a first time owner, 3 = needs an experienced owner
    experience_needed = models.PositiveSmallIntegerField()
    good_with_kids = models.BooleanField(default=True)
    good_with_dogs = models.BooleanField(default=True)
    good_with_cats = models.BooleanField(default=True)
    needs_yard = models.BooleanField(default=False)
    description = models.TextField()
    photo_url = models.URLField(max_length=300, blank=True)
    adopted = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.breed})"

    @property
    def age_group(self) -> str:
        if self.age_years < 1.5:
            return "puppy"
        if self.age_years < 8:
            return "adult"
        return "senior"

    @property
    def age_text(self) -> str:
        if self.age_years < 1:
            return f"{round(self.age_years * 12)} months"
        if self.age_years == 1:
            return "1 year"
        return f"{self.age_years:g} years"


class Question(models.Model):
    KINDS = [("learn", "Adoption knowledge"), ("match", "Matching")]

    kind = models.CharField(max_length=5, choices=KINDS)
    text = models.CharField(max_length=250)
    # for match questions, which part of the profile the answer fills in
    trait = models.CharField(max_length=30, blank=True)
    explanation = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order"]

    def __str__(self) -> str:
        return self.text


class Choice(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="choices"
    )
    text = models.CharField(max_length=200)
    value = models.CharField(max_length=30, blank=True)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.text


class QuizResult(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    profile = models.JSONField(default=dict)
    learn_correct = models.PositiveSmallIntegerField(default=0)
    learn_total = models.PositiveSmallIntegerField(default=0)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    max_distance_km = models.PositiveSmallIntegerField(null=True, blank=True)
    chosen_dog = models.ForeignKey(
        Dog, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    def __str__(self) -> str:
        return f"Quiz result {self.created_at:%Y-%m-%d %H:%M}"
