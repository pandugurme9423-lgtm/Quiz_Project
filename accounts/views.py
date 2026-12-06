import csv

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Avg, Count, Max
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from quizzes.models import Certificate, Result

from .forms import EmailAuthenticationForm, SignUpForm


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("quizzes:dashboard")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome aboard, {user.full_name}! Pick a quiz to get started.")
        return redirect("quizzes:dashboard")
    return render(request, "accounts/signup.html", {"form": form})


class EmailLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        if not form.cleaned_data.get("remember_me"):
            # Session ends when the browser closes.
            self.request.session.set_expiry(0)
        messages.success(self.request, f"Welcome back, {self.request.user.full_name}!")
        return response


STATS = {"attempts": Count("id"), "avg": Avg("percentage"), "best": Max("percentage")}


def _user_results(user):
    return (
        Result.objects.filter(attempt__user=user)
        .select_related("attempt__category", "certificate")
        .order_by("-completed_at")
    )


def _pct(value):
    return "-" if value is None else f"{value:.1f}"


@login_required
def profile_view(request):
    results = _user_results(request.user)
    by_category = (
        results.order_by()
        .values("attempt__category__name", "attempt__category__icon_class")
        .annotate(**STATS)
        .order_by("-attempts", "attempt__category__name")
    )
    certificates = Certificate.objects.filter(user=request.user).select_related("category", "result")

    return render(
        request,
        "accounts/profile.html",
        {
            "results": results,
            "summary": results.aggregate(**STATS),
            "by_category": by_category,
            "certificates": certificates,
        },
    )


@login_required
def download_report(request):
    """Downloadable performance summary as a CSV file."""
    user = request.user
    results = _user_results(user)
    summary = results.aggregate(**STATS)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = f"performance_report_{timezone.localdate():%Y%m%d}.csv"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response.write("\ufeff")  # BOM so Excel reads UTF-8 correctly

    writer = csv.writer(response)
    writer.writerow(["Performance Report"])
    writer.writerow(["Name", user.full_name])
    writer.writerow(["Email", user.email])
    writer.writerow(["Area of interest", user.area_of_interest or "-"])
    writer.writerow(["Current streak (days)", user.active_streak])
    writer.writerow(["Quizzes taken", summary["attempts"]])
    writer.writerow(["Average score (%)", _pct(summary["avg"])])
    writer.writerow(["Best score (%)", _pct(summary["best"])])
    writer.writerow(["Generated", timezone.localtime().strftime("%Y-%m-%d %H:%M")])
    writer.writerow([])
    writer.writerow(["Date", "Category", "Score", "Total Questions", "Percentage", "Certificate ID"])
    for r in results:
        cert = getattr(r, "certificate", None)
        writer.writerow(
            [
                timezone.localtime(r.completed_at).strftime("%Y-%m-%d %H:%M"),
                r.attempt.category.name,
                r.score,
                r.total_questions,
                _pct(r.percentage),
                str(cert.certificate_id) if cert else "",
            ]
        )
    return response
