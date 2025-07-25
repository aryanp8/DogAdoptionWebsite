import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from adoption.models import Choice, Dog, Question, Shelter

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


class Command(BaseCommand):
    help = "Loads the sample shelters, dogs and quiz questions"

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset", action="store_true", help="delete existing data first"
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Shelter.objects.all().delete()
            Question.objects.all().delete()

        if Shelter.objects.exists() or Question.objects.exists():
            self.stdout.write("Data already loaded, use --reset to load it again")
            return

        with open(DATA_DIR / "shelters.json") as f:
            shelters = json.load(f)
        for shelter_data in shelters:
            dogs = shelter_data.pop("dogs")
            shelter = Shelter.objects.create(**shelter_data)
            Dog.objects.bulk_create(Dog(shelter=shelter, **d) for d in dogs)

        with open(DATA_DIR / "questions.json") as f:
            questions = json.load(f)
        for order, question_data in enumerate(questions, start=1):
            choices = question_data.pop("choices")
            question = Question.objects.create(order=order, **question_data)
            Choice.objects.bulk_create(Choice(question=question, **c) for c in choices)

        self.stdout.write(
            f"Loaded {Shelter.objects.count()} shelters, {Dog.objects.count()} dogs "
            f"and {Question.objects.count()} questions"
        )
