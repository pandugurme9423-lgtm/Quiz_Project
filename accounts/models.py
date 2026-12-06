from datetime import timedelta

from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils import timezone


class CustomUserManager(UserManager):
    """User manager that treats the email address as the login identifier."""

    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self._create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    """Platform user. Logs in with email; tracks a daily quiz streak."""

    email = models.EmailField("email address", unique=True)
    full_name = models.CharField(max_length=150)
    area_of_interest = models.ForeignKey(
        "quizzes.Category",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interested_users",
    )
    current_streak = models.IntegerField(default=0)
    last_quiz_date = models.DateField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = CustomUserManager()

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return self.full_name or self.email

    def save(self, *args, **kwargs):
        # Emails are stored lowercase; `username` (kept from AbstractUser) mirrors the email.
        self.email = self.email.lower()
        if not self.username:
            self.username = self.email
        super().save(*args, **kwargs)

    def get_full_name(self):
        return self.full_name

    @property
    def active_streak(self):
        """Streak to display: 0 if the user missed a day since their last quiz."""
        yesterday = timezone.localdate() - timedelta(days=1)
        if self.last_quiz_date and self.last_quiz_date >= yesterday:
            return self.current_streak
        return 0

    def update_streak(self):
        """
        Apply the daily-streak rule after a completed quiz:
          - last quiz was yesterday     -> streak + 1
          - last quiz was today         -> unchanged
          - older than yesterday / none -> reset to 1
        """
        today = timezone.localdate()
        if self.last_quiz_date == today:
            return self.current_streak
        if self.last_quiz_date == today - timedelta(days=1):
            self.current_streak += 1
        else:
            self.current_streak = 1
        self.last_quiz_date = today
        self.save(update_fields=["current_streak", "last_quiz_date"])
        return self.current_streak
