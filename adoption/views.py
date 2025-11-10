import json
from typing import Optional

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from .matching import distance_km, find_matches
from .models import Choice, Dog, Question, QuizResult, Shelter

# rough centre of each city, used when the user does not share their location
CITIES: dict[str, tuple[float, float]] = {
    "Mississauga": (43.5890, -79.6441),
    "Brampton": (43.7315, -79.7624),
    "Toronto": (43.6532, -79.3832),
    "Oakville": (43.4675, -79.6877),
    "Milton": (43.5183, -79.8774),
    "Vaughan": (43.8361, -79.4983),
    "Markham": (43.8561, -79.3370),
    "Caledon": (43.8668, -79.8563),
    "Burlington": (43.3255, -79.7990),
}

TOP_MATCHES = 3


def to_float(value, low: float, high: float) -> Optional[float]:
    """Return value as a float if it is a number between low and high."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if low <= number <= high else None


def home(request: HttpRequest) -> HttpResponse:
    photos = list(Dog.objects.filter(adopted=False).exclude(photo_url=""))
    half = len(photos) // 2
    return render(
        request,
        "adoption/index.html",
        {"strip1": photos[:half], "strip2": photos[half:]},
    )


def dogs(request: HttpRequest) -> HttpResponse:
    shelters = Shelter.objects.all()
    dog_list = Dog.objects.filter(adopted=False).select_related("shelter")

    shelter_id = request.GET.get("shelter", "")
    size = request.GET.get("size", "")
    if shelter_id.isdigit():
        dog_list = dog_list.filter(shelter_id=int(shelter_id))
    if size in dict(Dog.SIZES):
        dog_list = dog_list.filter(size=size)

    return render(
        request,
        "adoption/dogs.html",
        {
            "shelters": shelters,
            "dogs": dog_list,
            "sizes": Dog.SIZES,
            "shelter_id": shelter_id,
            "size": size,
        },
    )


def dog_detail(request: HttpRequest, dog_id: int) -> HttpResponse:
    dog = get_object_or_404(Dog.objects.select_related("shelter"), pk=dog_id)
    return render(request, "adoption/dog.html", {"dog": dog})


def quiz(request: HttpRequest) -> HttpResponse:
    return render(request, "adoption/quiz.html", {"cities": CITIES})


@require_GET
def quiz_questions(request: HttpRequest) -> JsonResponse:
    questions = []
    for q in Question.objects.prefetch_related("choices"):
        questions.append(
            {
                "id": q.id,
                "kind": q.kind,
                "text": q.text,
                "explanation": q.explanation,
                "choices": [
                    {"id": c.id, "text": c.text, "correct": c.is_correct}
                    for c in q.choices.all()
                ],
            }
        )
    return JsonResponse({"questions": questions})


@require_POST
def quiz_submit(request: HttpRequest) -> JsonResponse:
    try:
        data = json.loads(request.body)
        answers = {int(q): int(c) for q, c in data["answers"].items()}
    except (ValueError, KeyError, TypeError, AttributeError):
        return JsonResponse({"error": "invalid quiz answers"}, status=400)

    questions = {q.id: q for q in Question.objects.all()}
    if any(question_id not in answers for question_id in questions):
        return JsonResponse({"error": "not every question was answered"}, status=400)

    profile: dict[str, str] = {}
    correct = 0
    total = 0
    choices = Choice.objects.filter(id__in=answers.values())
    picked = {c.id: c for c in choices}

    for question_id, choice_id in answers.items():
        question = questions.get(question_id)
        choice = picked.get(choice_id)
        if question is None or choice is None or choice.question_id != question_id:
            return JsonResponse({"error": "invalid quiz answers"}, status=400)
        if question.kind == "learn":
            total += 1
            correct += choice.is_correct
        else:
            profile[question.trait] = choice.value

    latitude = to_float(data.get("latitude"), -90, 90)
    longitude = to_float(data.get("longitude"), -180, 180)
    city = data.get("city")
    if (latitude is None or longitude is None) and city in CITIES:
        latitude, longitude = CITIES[city]
    if latitude is None or longitude is None:
        latitude = longitude = None

    radius = to_float(data.get("max_distance_km"), 1, 500)

    result = QuizResult.objects.create(
        profile=profile,
        learn_correct=correct,
        learn_total=total,
        latitude=latitude,
        longitude=longitude,
        max_distance_km=int(radius) if radius and latitude is not None else None,
    )
    return JsonResponse({"url": reverse("results", args=[result.id])})


def results(request: HttpRequest, result_id) -> HttpResponse:
    result = get_object_or_404(QuizResult, pk=result_id)
    matches = find_matches(
        result.profile, result.latitude, result.longitude, result.max_distance_km
    )

    widened = False
    if not matches and result.max_distance_km:
        # nothing inside the radius they picked, so show everything instead
        matches = find_matches(result.profile, result.latitude, result.longitude)
        widened = True

    return render(
        request,
        "adoption/results.html",
        {
            "result": result,
            "top": matches[:TOP_MATCHES],
            "others": matches[TOP_MATCHES:],
            "widened": widened,
        },
    )


@require_POST
def choose_dog(request: HttpRequest, result_id) -> HttpResponse:
    result = get_object_or_404(QuizResult, pk=result_id)
    dog_id = request.POST.get("dog", "")
    if not dog_id.isdigit():
        return HttpResponse(status=400)
    dog = get_object_or_404(Dog, pk=int(dog_id), adopted=False)
    result.chosen_dog = dog
    result.save(update_fields=["chosen_dog"])
    return redirect("results", result_id=result.id)


@require_GET
def nearby_shelters(request: HttpRequest) -> JsonResponse:
    latitude = to_float(request.GET.get("lat"), -90, 90)
    longitude = to_float(request.GET.get("lng"), -180, 180)
    if latitude is None or longitude is None:
        return JsonResponse({"error": "lat and lng are required"}, status=400)

    shelters = []
    for s in Shelter.objects.all():
        shelters.append(
            {
                "id": s.id,
                "name": s.name,
                "distance_km": round(
                    distance_km(latitude, longitude, s.latitude, s.longitude), 1
                ),
            }
        )
    shelters.sort(key=lambda s: s["distance_km"])
    return JsonResponse({"shelters": shelters})
