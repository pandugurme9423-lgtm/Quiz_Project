"""Root URL configuration for the Online Quiz & Assessment Platform."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Quiz & Assessment Admin"
admin.site.site_title = "Quiz Platform Admin"
admin.site.index_title = "Platform management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("", include("quizzes.urls")),
]
