import json

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .matching import distance_km, find_matches, score_dog
from .models import Dog, Question, QuizResult, Shelter


def make_dog(shelter: Shelter, **kwargs) -> Dog:
    fields = {
        "name": "Test",
        "breed": "Mix",
        "sex": "F",
        "age_years": 3,
        "size": "medium",
        "energy": 3,
        "independence": 3,
        "experience_needed": 1,
        "description": "test dog",
    }
    fields.update(kwargs)
    return Dog.objects.create(shelter=shelter, **fields)


class MatchingTests(TestCase):
    def setUp(self):
        self.near = Shelter.objects.create(
            name="Near", address="1 Main St", city="Mississauga",
            website="https://example.com", latitude=43.58, longitude=-79.65,
        )
        self.far = Shelter.objects.create(
            name="Far", address="2 Main St", city="Ottawa",
            website="https://example.com", latitude=45.42, longitude=-75.70,
        )

    def test_distance(self):
        self.assertAlmostEqual(distance_km(43.58, -79.65, 43.58, -79.65), 0)
        # Mississauga to Ottawa is roughly 370 km
        self.assertTrue(350 < distance_km(43.58, -79.65, 45.42, -75.70) < 390)

    def test_perfect_match(self):
        dog = make_dog(self.near, energy=4, size="large", needs_yard=True)
        profile = {
            "energy": "4", "alone": "2", "experience": "2", "kids": "yes",
            "pets": "both", "home": "yard", "size": "large", "age": "adult",
        }
        score, reasons = score_dog(profile, dog)
        self.assertEqual(score, 100)
        self.assertIn("Good with kids", reasons)

    def test_kids_lowers_score(self):
        dog = make_dog(self.near, good_with_kids=False)
        with_kids, _ = score_dog({"kids": "yes", "energy": "3"}, dog)
        without_kids, _ = score_dog({"kids": "no", "energy": "3"}, dog)
        self.assertLess(with_kids, without_kids)

    def test_yard_dog_in_apartment(self):
        dog = make_dog(self.near, needs_yard=True)
        score, _ = score_dog({"home": "apartment"}, dog)
        self.assertEqual(score, 0)

    def test_empty_profile(self):
        dog = make_dog(self.near)
        self.assertEqual(score_dog({}, dog), (0, []))

    def test_ranked_best_first(self):
        lazy = make_dog(self.near, name="Lazy", energy=1)
        active = make_dog(self.near, name="Active", energy=5)
        matches = find_matches({"energy": "5"})
        self.assertEqual([m.dog for m in matches], [active, lazy])

    def test_closer_shelter_breaks_tie(self):
        a = make_dog(self.far, name="A")
        b = make_dog(self.near, name="B")
        matches = find_matches({"energy": "3"}, 43.59, -79.64)
        self.assertEqual([m.dog for m in matches], [b, a])

    def test_radius_and_adopted(self):
        make_dog(self.far, name="A")
        b = make_dog(self.near, name="B")
        make_dog(self.near, name="C", adopted=True)
        matches = find_matches({"energy": "3"}, 43.59, -79.64, 25)
        self.assertEqual([m.dog for m in matches], [b])


class QuizTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("loadsample", verbosity=0)

    def answers(self, correct: bool = True) -> dict[str, int]:
        picked = {}
        for q in Question.objects.prefetch_related("choices"):
            choices = list(q.choices.all())
            if q.kind == "learn":
                choice = next(c for c in choices if c.is_correct == correct)
            else:
                choice = choices[0]
            picked[str(q.id)] = choice.id
        return picked

    def submit(self, data: dict):
        return self.client.post(
            reverse("quiz_submit"), json.dumps(data), content_type="application/json"
        )

    def test_pages_load(self):
        for name in ["home", "dogs", "quiz"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        dog = Dog.objects.first()
        response = self.client.get(reverse("dog_detail", args=[dog.id]))
        self.assertContains(response, dog.name)
        self.assertEqual(self.client.get("/nope/").status_code, 404)

    def test_dog_filters(self):
        shelter = Shelter.objects.first()
        response = self.client.get(reverse("dogs"), {"shelter": shelter.id, "size": "small"})
        dogs = list(response.context["dogs"])
        self.assertTrue(dogs)
        self.assertTrue(all(d.shelter == shelter and d.size == "small" for d in dogs))

    def test_questions_api(self):
        data = self.client.get(reverse("quiz_questions")).json()
        self.assertEqual(len(data["questions"]), Question.objects.count())
        for q in data["questions"]:
            if q["kind"] == "learn":
                self.assertEqual(sum(c["correct"] for c in q["choices"]), 1)

    def test_submit_saves_result(self):
        response = self.submit(
            {"answers": self.answers(), "city": "Brampton", "max_distance_km": "25"}
        )
        self.assertEqual(response.status_code, 200)
        result = QuizResult.objects.get()
        self.assertEqual(result.learn_correct, result.learn_total)
        self.assertEqual(result.profile["home"], "apartment")
        self.assertEqual(result.max_distance_km, 25)
        self.assertIsNotNone(result.latitude)

        page = self.client.get(response.json()["url"])
        self.assertEqual(page.status_code, 200)
        self.assertEqual(len(page.context["top"]), 3)

    def test_wrong_answers_counted(self):
        self.submit({"answers": self.answers(correct=False)})
        self.assertEqual(QuizResult.objects.get().learn_correct, 0)

    def test_bad_submissions(self):
        answers = self.answers()
        first = next(iter(answers))

        missing = dict(answers)
        del missing[first]
        swapped = dict(answers)
        swapped[first] = max(answers.values()) + 1000

        for data in [{}, {"answers": "x"}, {"answers": missing}, {"answers": swapped}]:
            self.assertEqual(self.submit(data).status_code, 400)
        response = self.client.post(
            reverse("quiz_submit"), "not json", content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(QuizResult.objects.count(), 0)

    def test_radius_with_no_dogs_shows_all(self):
        response = self.submit(
            {"answers": self.answers(), "latitude": 45.42, "longitude": -75.70,
             "max_distance_km": 10}
        )
        page = self.client.get(response.json()["url"])
        self.assertTrue(page.context["widened"])
        self.assertTrue(page.context["top"])

    def test_choose_dog(self):
        response = self.submit({"answers": self.answers()})
        result = QuizResult.objects.get()
        dog = Dog.objects.last()
        url = reverse("choose_dog", args=[result.id])

        self.assertEqual(self.client.post(url, {"dog": "abc"}).status_code, 400)
        self.assertRedirects(self.client.post(url, {"dog": dog.id}), response.json()["url"])
        result.refresh_from_db()
        self.assertEqual(result.chosen_dog, dog)

    def test_nearby_shelters(self):
        url = reverse("nearby_shelters")
        self.assertEqual(self.client.get(url).status_code, 400)
        data = self.client.get(url, {"lat": 43.73, "lng": -79.76}).json()
        self.assertEqual(data["shelters"][0]["name"], "Brampton Animal Services")
