import io
from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from .models import Category, Certificate, QuizAttempt, Result


class QuizFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_quizzes", stdout=io.StringIO())
        cls.category = Category.objects.get(name="Programming & IT")
        cls.user = CustomUser.objects.create_user(
            email="learner@example.com", password="S3cure-pass!", full_name="Test Learner",
            area_of_interest=cls.category,
        )

    def setUp(self):
        self.client.force_login(self.user)

    # ---------------------------------------------------------------- helpers
    def start(self, n=5, category=None):
        resp = self.client.post(
            reverse("quizzes:start_quiz"),
            {"category_id": (category or self.category).pk, "num_questions": n},
        )
        attempt = QuizAttempt.objects.filter(user=self.user).latest("started_at")
        self.assertRedirects(resp, reverse("quizzes:take_quiz", args=[attempt.pk]))
        return attempt

    def submit(self, attempt, correct_count):
        data = {}
        for i, q in enumerate(attempt.questions.order_by("id")):
            if i < correct_count:
                data[f"q_{q.id}"] = q.correct_option
            else:
                data[f"q_{q.id}"] = next(l for l in "ABCD" if l != q.correct_option)
        return self.client.post(reverse("quizzes:submit_quiz", args=[attempt.pk]), data)

    # ------------------------------------------------------------------ tests
    def test_seed_data_loaded(self):
        self.assertEqual(Category.objects.count(), 8)
        for c in Category.objects.all():
            self.assertGreaterEqual(c.questions.count(), 15)

    def test_all_pages_render(self):
        for name in ["quizzes:dashboard", "quizzes:quiz_list", "accounts:profile"]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 200, name)

    def test_random_sample_and_count(self):
        attempt = self.start(n=7)
        self.assertEqual(attempt.num_questions, 7)
        self.assertEqual(len(attempt.question_order), 7)
        self.assertEqual(attempt.questions.count(), 7)
        self.assertTrue(all(q.category_id == self.category.pk for q in attempt.questions.all()))
        resp = self.client.get(reverse("quizzes:take_quiz", args=[attempt.pk]))
        self.assertContains(resp, 'type="radio"', count=7 * 4)

    def test_requested_count_is_clamped(self):
        attempt = self.start(n=50)  # category has 20
        self.assertEqual(attempt.num_questions, self.category.questions.count())
        attempt = self.start(n=0)
        self.assertEqual(attempt.num_questions, 1)

    def test_scoring_and_breakdown(self):
        attempt = self.start(n=4)
        resp = self.submit(attempt, correct_count=3)
        self.assertRedirects(resp, reverse("quizzes:result", args=[attempt.pk]))
        result = Result.objects.get(attempt=attempt)
        self.assertEqual((result.score, result.total_questions, result.percentage), (3, 4, 75.0))
        attempt.refresh_from_db()
        self.assertTrue(attempt.is_completed)
        self.assertFalse(Certificate.objects.filter(result=result).exists())

        page = self.client.get(reverse("quizzes:result", args=[attempt.pk]))
        self.assertContains(page, "75.0%")
        self.assertContains(page, 'data-answer="correct"', count=3)
        self.assertContains(page, 'data-answer="wrong"', count=1)

    def test_double_submit_does_not_regrade(self):
        attempt = self.start(n=2)
        self.submit(attempt, correct_count=2)
        self.submit(attempt, correct_count=0)
        self.assertEqual(Result.objects.filter(attempt=attempt).count(), 1)
        self.assertEqual(Result.objects.get(attempt=attempt).score, 2)

    def test_certificate_issued_at_90_percent(self):
        attempt = self.start(n=10)
        self.submit(attempt, correct_count=9)  # 90%
        cert = Certificate.objects.get(user=self.user)
        self.assertEqual(cert.category, self.category)
        resp = self.client.get(reverse("quizzes:certificate", args=[cert.certificate_id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "<canvas")
        self.assertContains(resp, str(cert.certificate_id))
        self.assertContains(resp, 'id="certData"')

    def test_certificate_not_visible_to_other_users(self):
        attempt = self.start(n=1)
        self.submit(attempt, correct_count=1)
        cert = Certificate.objects.get(user=self.user)
        other = CustomUser.objects.create_user(email="other@example.com", password="x-Pass-123!", full_name="Other")
        self.client.force_login(other)
        resp = self.client.get(reverse("quizzes:certificate", args=[cert.certificate_id]))
        self.assertEqual(resp.status_code, 404)

    def test_attempts_are_private(self):
        attempt = self.start(n=1)
        other = CustomUser.objects.create_user(email="other@example.com", password="x-Pass-123!", full_name="Other")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("quizzes:take_quiz", args=[attempt.pk])).status_code, 404)

    def test_streak_rules(self):
        today = timezone.localdate()
        u = self.user
        self.assertEqual(u.update_streak(), 1)  # first ever
        self.assertEqual(u.update_streak(), 1)  # same day: unchanged
        u.last_quiz_date = today - timedelta(days=1)
        self.assertEqual(u.update_streak(), 2)  # yesterday: +1
        u.last_quiz_date = today - timedelta(days=3)
        self.assertEqual(u.update_streak(), 1)  # gap: reset
        self.assertEqual(u.last_quiz_date, today)

    def test_submit_updates_streak(self):
        self.user.current_streak = 4
        self.user.last_quiz_date = timezone.localdate() - timedelta(days=1)
        self.user.save()
        self.submit(self.start(n=1), correct_count=0)
        self.user.refresh_from_db()
        self.assertEqual(self.user.current_streak, 5)

    def test_dashboard_stats_and_last_three_average(self):
        for correct in (5, 4, 3, 0):  # oldest -> newest: 100, 80, 60, 0
            self.submit(self.start(n=5), correct_count=correct)
        resp = self.client.get(reverse("quizzes:dashboard"))
        # last 3 = 80, 60, 0 -> 46.7
        self.assertAlmostEqual(resp.context["last_three_avg"], (80 + 60 + 0) / 3)
        self.assertEqual(resp.context["stats"]["quizzes_taken"], 4)
        self.assertEqual(resp.context["stats"]["certificates"], 1)
        self.assertEqual(resp.context["stats"]["learners"], 1)

    def test_csv_report(self):
        self.submit(self.start(n=2), correct_count=2)
        resp = self.client.get(reverse("accounts:download_report"))
        self.assertEqual(resp.status_code, 200)
        self.assertIn("attachment", resp["Content-Disposition"])
        body = resp.content.decode("utf-8-sig")
        self.assertIn("Programming & IT", body)
        self.assertIn("100.0", body)

    def test_login_required(self):
        self.client.logout()
        for name in ["quizzes:dashboard", "quizzes:quiz_list", "accounts:profile"]:
            resp = self.client.get(reverse(name))
            self.assertEqual(resp.status_code, 302)
            self.assertIn(reverse("accounts:login"), resp["Location"])


class AuthTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Geography", icon_class="bi-globe")

    def test_signup_logs_in_and_redirects(self):
        resp = self.client.post(
            reverse("accounts:signup"),
            {
                "full_name": "New Learner",
                "email": "New.Learner@Example.com",
                "area_of_interest": self.category.pk,
                "password1": "Very-secure-123",
                "password2": "Very-secure-123",
            },
        )
        self.assertRedirects(resp, reverse("quizzes:dashboard"))
        user = CustomUser.objects.get(email="new.learner@example.com")
        self.assertEqual(user.full_name, "New Learner")
        self.assertEqual(user.area_of_interest, self.category)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_signup_rejects_duplicate_email(self):
        CustomUser.objects.create_user(email="dup@example.com", password="x-Pass-123!", full_name="Dup")
        resp = self.client.post(
            reverse("accounts:signup"),
            {"full_name": "X", "email": "DUP@example.com", "area_of_interest": self.category.pk,
             "password1": "Very-secure-123", "password2": "Very-secure-123"},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "already exists")

    def test_login_with_email_case_insensitive_and_logout(self):
        CustomUser.objects.create_user(email="me@example.com", password="Very-secure-123", full_name="Me")
        resp = self.client.post(
            reverse("accounts:login"),
            {"username": "ME@Example.com", "password": "Very-secure-123", "remember_me": "on"},
        )
        self.assertRedirects(resp, reverse("quizzes:dashboard"))
        resp = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(resp, reverse("accounts:login"), fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_without_remember_me_uses_browser_session(self):
        CustomUser.objects.create_user(email="me@example.com", password="Very-secure-123", full_name="Me")
        self.client.post(reverse("accounts:login"), {"username": "me@example.com", "password": "Very-secure-123"})
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_auth_pages_render(self):
        for name in ["accounts:login", "accounts:signup"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
