from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from quizzes.models import Category, Question
from quizzes.seed_data import CATEGORIES

VALID_LETTERS = {"A", "B", "C", "D"}


class Command(BaseCommand):
    help = (
        "Populate the quiz categories and sample multiple-choice questions. "
        "Safe to run repeatedly: existing rows are updated, not duplicated."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete all questions in the seeded categories before seeding "
            "(removes any manually added ones too). Past results and "
            "certificates are kept.",
        )

    def validate(self):
        """Fail fast on malformed seed data before touching the database."""
        max_q = settings.QUIZ_MAX_QUESTIONS
        errors = []
        for cat in CATEGORIES:
            name = cat["name"]
            texts = set()
            if len(cat["questions"]) > max_q:
                errors.append(f"{name}: {len(cat['questions'])} questions exceeds the max of {max_q}.")
            for i, (text, options, correct) in enumerate(cat["questions"], start=1):
                where = f"{name} #{i}"
                if len(options) != 4:
                    errors.append(f"{where}: needs exactly 4 options, got {len(options)}.")
                if len(set(options)) != len(options):
                    errors.append(f"{where}: duplicate options.")
                if correct not in VALID_LETTERS:
                    errors.append(f"{where}: correct option '{correct}' is not one of A-D.")
                if text in texts:
                    errors.append(f"{where}: duplicate question text.")
                texts.add(text)
        if errors:
            raise CommandError("Invalid seed data:\n  " + "\n  ".join(errors))

    @transaction.atomic
    def handle(self, *args, **options):
        self.validate()

        if options["reset"]:
            names = [c["name"] for c in CATEGORIES]
            deleted, _ = Question.objects.filter(category__name__in=names).delete()
            self.stdout.write(self.style.WARNING(f"Reset: deleted {deleted} row(s) (questions and attempt links)."))

        total_created = total_updated = 0

        for cat in CATEGORIES:
            category, cat_created = Category.objects.update_or_create(
                name=cat["name"],
                defaults={
                    "description": cat["description"],
                    "icon_class": cat["icon_class"],
                },
            )

            created = updated = 0
            for text, (a, b, c, d), correct in cat["questions"]:
                _, was_created = Question.objects.update_or_create(
                    category=category,
                    question_text=text,
                    defaults={
                        "option_a": a,
                        "option_b": b,
                        "option_c": c,
                        "option_d": d,
                        "correct_option": correct,
                    },
                )
                if was_created:
                    created += 1
                else:
                    updated += 1

            total_created += created
            total_updated += updated
            status = "created" if cat_created else "updated"
            self.stdout.write(
                f"  {category.name:<30} [{status}]  "
                f"+{created} new, {updated} updated, "
                f"{category.questions.count()} total"
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Done: {len(CATEGORIES)} categories, "
                f"{total_created} questions created, {total_updated} updated."
            )
        )
