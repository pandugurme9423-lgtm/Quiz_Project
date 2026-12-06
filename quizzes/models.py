import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon_class = models.CharField(
        max_length=60,
        default="bi-question-circle",
        help_text="Bootstrap Icons class, e.g. 'bi-code-slash'.",
    )

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Question(models.Model):
    class Option(models.TextChoices):
        A = "A", "Option A"
        B = "B", "Option B"
        C = "C", "Option C"
        D = "D", "Option D"

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="questions"
    )
    question_text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.CharField(max_length=1, choices=Option.choices)

    class Meta:
        verbose_name = "Question"
        verbose_name_plural = "Questions"
        ordering = ["category", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "question_text"],
                name="unique_question_per_category",
            )
        ]

    def __str__(self):
        return self.question_text[:80]

    @property
    def options(self):
        """List of (letter, text) pairs, handy for rendering in templates."""
        return [
            ("A", self.option_a),
            ("B", self.option_b),
            ("C", self.option_c),
            ("D", self.option_d),
        ]

    def option_text(self, letter):
        return dict(self.options).get((letter or "").upper(), "")

    @property
    def correct_answer_text(self):
        return self.option_text(self.correct_option)


class QuizAttempt(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="quiz_attempts"
    )
    num_questions = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(50)]
    )
    # The randomly sampled questions for this attempt, so submitted answers
    # are graded against exactly the questions that were shown.
    questions = models.ManyToManyField(Question, related_name="attempts", blank=True)
    # Question IDs in the (random) order they were shown to the user.
    question_order = models.JSONField(default=list, blank=True)
    started_at = models.DateTimeField(default=timezone.now)
    is_completed = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Quiz Attempt"
        verbose_name_plural = "Quiz Attempts"
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.user} - {self.category} ({self.started_at:%Y-%m-%d %H:%M})"


class Result(models.Model):
    attempt = models.OneToOneField(
        QuizAttempt, on_delete=models.CASCADE, related_name="result"
    )
    score = models.IntegerField()
    total_questions = models.IntegerField()
    percentage = models.FloatField()
    completed_at = models.DateTimeField(default=timezone.now)
    # Submitted answers in question order: [{"question": id, "selected": "A" | None}, ...]
    answers = models.JSONField(default=list, blank=True)

    class Meta:
        verbose_name = "Result"
        verbose_name_plural = "Results"
        ordering = ["-completed_at"]

    def __str__(self):
        return f"{self.attempt.user} - {self.attempt.category}: {self.percentage:.1f}%"

    @property
    def incorrect(self):
        return self.total_questions - self.score

    @property
    def earned_certificate(self):
        return self.percentage >= settings.CERTIFICATE_PASS_PERCENTAGE


class Certificate(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates"
    )
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="certificates"
    )
    result = models.OneToOneField(
        Result, on_delete=models.CASCADE, related_name="certificate"
    )
    certificate_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    issued_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Certificate"
        verbose_name_plural = "Certificates"
        ordering = ["-issued_at"]

    def __str__(self):
        return f"Certificate {self.certificate_id} - {self.user} ({self.category})"
