import random

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Category, Certificate, Question, QuizAttempt, Result

VALID_LETTERS = {"A", "B", "C", "D"}


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------
@login_required
def dashboard(request):
    user = request.user
    User = get_user_model()

    recent_results = list(
        Result.objects.filter(attempt__user=user)
        .select_related("attempt__category")
        .order_by("-completed_at")[:5]
    )
    last_three = recent_results[:3]
    last_three_avg = (
        sum(r.percentage for r in last_three) / len(last_three) if last_three else None
    )

    context = {
        "stats": {
            "learners": User.objects.filter(is_staff=False, is_active=True).count(),
            "quizzes_taken": QuizAttempt.objects.filter(is_completed=True).count(),
            "certificates": Certificate.objects.count(),
        },
        "streak": user.active_streak,
        "last_three": last_three,
        "last_three_avg": last_three_avg,
        "recent_results": recent_results,
        "my_certificates": Certificate.objects.filter(user=user).count(),
        "my_quizzes": Result.objects.filter(attempt__user=user).count(),
        "interest": user.area_of_interest,
    }
    return render(request, "quizzes/dashboard.html", context)


# --------------------------------------------------------------------------
# Quiz catalogue + start
# --------------------------------------------------------------------------
@login_required
def quiz_list(request):
    categories = Category.objects.annotate(question_count=Count("questions")).order_by("name")
    context = {
        "categories": categories,
        "active_slug": request.GET.get("category", ""),
        "max_questions": settings.QUIZ_MAX_QUESTIONS,
        "min_questions": settings.QUIZ_MIN_QUESTIONS,
    }
    return render(request, "quizzes/quiz_list.html", context)


@login_required
@require_POST
def start_quiz(request):
    category = get_object_or_404(Category, pk=request.POST.get("category_id"))

    try:
        requested = int(request.POST.get("num_questions", 10))
    except (TypeError, ValueError):
        requested = 10
    requested = max(settings.QUIZ_MIN_QUESTIONS, min(settings.QUIZ_MAX_QUESTIONS, requested))

    question_ids = list(category.questions.values_list("id", flat=True))
    if not question_ids:
        messages.error(request, f"'{category.name}' has no questions yet.")
        return redirect("quizzes:quiz_list")

    num = min(requested, len(question_ids))
    if num < requested:
        messages.info(
            request,
            f"Only {num} questions are available in {category.name}, so your quiz has {num}.",
        )

    sampled = random.sample(question_ids, num)  # fresh random set every attempt
    with transaction.atomic():
        attempt = QuizAttempt.objects.create(
            user=request.user,
            category=category,
            num_questions=num,
            question_order=sampled,
        )
        attempt.questions.set(sampled)
    return redirect("quizzes:take_quiz", pk=attempt.pk)


def _ordered_questions(attempt):
    by_id = Question.objects.in_bulk(attempt.question_order)
    return [by_id[qid] for qid in attempt.question_order if qid in by_id]


@login_required
def take_quiz(request, pk):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("category"), pk=pk, user=request.user
    )
    if attempt.is_completed:
        return redirect("quizzes:result", pk=attempt.pk)

    questions = _ordered_questions(attempt)
    if not questions:
        messages.error(request, "The questions for this quiz are no longer available.")
        return redirect("quizzes:quiz_list")

    return render(
        request, "quizzes/take_quiz.html", {"attempt": attempt, "questions": questions}
    )


# --------------------------------------------------------------------------
# Scoring
# --------------------------------------------------------------------------
@login_required
@require_POST
def submit_quiz(request, pk):
    with transaction.atomic():
        # Lock the attempt row so a double-click can't grade it twice.
        attempt = get_object_or_404(
            QuizAttempt.objects.select_for_update().select_related("category"),
            pk=pk,
            user=request.user,
        )
        if attempt.is_completed:
            return redirect("quizzes:result", pk=attempt.pk)

        questions = _ordered_questions(attempt)
        if not questions:
            messages.error(request, "The questions for this quiz are no longer available.")
            return redirect("quizzes:quiz_list")

        score = 0
        answers = []
        for q in questions:
            selected = (request.POST.get(f"q_{q.id}") or "").upper()
            selected = selected if selected in VALID_LETTERS else None
            if selected == q.correct_option:
                score += 1
            answers.append({"question": q.id, "selected": selected})

        total = len(questions)
        percentage = round(score / total * 100, 2)
        now = timezone.now()

        result = Result.objects.create(
            attempt=attempt,
            score=score,
            total_questions=total,
            percentage=percentage,
            completed_at=now,
            answers=answers,
        )
        attempt.is_completed = True
        attempt.save(update_fields=["is_completed"])

        request.user.update_streak()

        if percentage >= settings.CERTIFICATE_PASS_PERCENTAGE:
            Certificate.objects.create(
                user=request.user, category=attempt.category, result=result, issued_at=now
            )
            messages.success(
                request, "Outstanding! You scored 90% or more and earned a certificate."
            )

    return redirect("quizzes:result", pk=attempt.pk)


@login_required
def result_detail(request, pk):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("category", "result"),
        pk=pk,
        user=request.user,
    )
    if not attempt.is_completed or not hasattr(attempt, "result"):
        return redirect("quizzes:take_quiz", pk=attempt.pk)

    result = attempt.result
    question_map = Question.objects.in_bulk([a["question"] for a in result.answers])

    breakdown = []
    for number, ans in enumerate(result.answers, start=1):
        q = question_map.get(ans["question"])
        if q is None:
            continue  # question removed since the attempt
        selected = ans.get("selected")
        breakdown.append(
            {
                "number": number,
                "question": q,
                "selected": selected,
                "selected_text": q.option_text(selected) if selected else "",
                "is_correct": selected == q.correct_option,
                "options": q.options,
            }
        )

    certificate = Certificate.objects.filter(result=result).first()
    return render(
        request,
        "quizzes/result.html",
        {
            "attempt": attempt,
            "result": result,
            "breakdown": breakdown,
            "certificate": certificate,
            "unanswered": sum(1 for b in breakdown if not b["selected"]),
        },
    )


# --------------------------------------------------------------------------
# Certificate
# --------------------------------------------------------------------------
@login_required
def certificate_detail(request, certificate_id):
    certificate = get_object_or_404(
        Certificate.objects.select_related("user", "category", "result"),
        certificate_id=certificate_id,
    )
    if certificate.user != request.user and not request.user.is_staff:
        raise Http404("Certificate not found.")

    issued_local = timezone.localtime(certificate.issued_at)
    cert_data = {
        "name": certificate.user.full_name or certificate.user.email,
        "category": certificate.category.name,
        "percentage": round(certificate.result.percentage, 1),
        "score": certificate.result.score,
        "total": certificate.result.total_questions,
        "date": issued_local.strftime("%B %d, %Y").replace(" 0", " "),
        "certificate_id": str(certificate.certificate_id),
    }
    return render(
        request,
        "quizzes/certificate.html",
        {"certificate": certificate, "cert_data": cert_data},
    )
