from django.contrib import admin

from .models import Category, Certificate, Question, QuizAttempt, Result


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0
    fields = ("question_text", "correct_option")
    show_change_link = True


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon_class", "question_count")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [QuestionInline]

    @admin.display(description="Questions")
    def question_count(self, obj):
        return obj.questions.count()


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "category", "correct_option")
    list_filter = ("category", "correct_option")
    search_fields = ("question_text", "option_a", "option_b", "option_c", "option_d")
    list_select_related = ("category",)
    fieldsets = (
        (None, {"fields": ("category", "question_text")}),
        ("Options", {"fields": ("option_a", "option_b", "option_c", "option_d", "correct_option")}),
    )

    @admin.display(description="Question")
    def short_text(self, obj):
        return obj.question_text[:90]


class ResultInline(admin.StackedInline):
    model = Result
    extra = 0
    can_delete = False
    readonly_fields = ("score", "total_questions", "percentage", "completed_at")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "category", "num_questions", "started_at", "is_completed")
    list_filter = ("is_completed", "category", "started_at")
    search_fields = ("user__email", "user__full_name", "category__name")
    list_select_related = ("user", "category")
    date_hierarchy = "started_at"
    filter_horizontal = ("questions",)
    inlines = [ResultInline]


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ("attempt_user", "attempt_category", "score", "total_questions", "percentage", "completed_at")
    list_filter = ("attempt__category", "completed_at")
    search_fields = ("attempt__user__email", "attempt__user__full_name")
    list_select_related = ("attempt__user", "attempt__category")
    date_hierarchy = "completed_at"

    @admin.display(description="User", ordering="attempt__user__email")
    def attempt_user(self, obj):
        return obj.attempt.user

    @admin.display(description="Category", ordering="attempt__category__name")
    def attempt_category(self, obj):
        return obj.attempt.category


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("certificate_id", "user", "category", "percentage", "issued_at")
    list_filter = ("category", "issued_at")
    search_fields = ("certificate_id", "user__email", "user__full_name")
    list_select_related = ("user", "category", "result")
    readonly_fields = ("certificate_id",)
    date_hierarchy = "issued_at"

    @admin.display(description="Score %", ordering="result__percentage")
    def percentage(self, obj):
        return f"{obj.result.percentage:.1f}%"
