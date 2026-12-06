from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm

from quizzes.models import Category

from .models import CustomUser


def _style_fields(form):
    """Add Bootstrap classes to every widget of a form."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            widget.attrs.setdefault("class", "form-check-input")
        elif isinstance(widget, forms.Select):
            widget.attrs.setdefault("class", "form-select")
        else:
            widget.attrs.setdefault("class", "form-control")


class SignUpForm(BaseUserCreationForm):
    """Sign up with full name, email, password and area of interest."""

    class Meta:
        model = CustomUser
        fields = ("full_name", "email", "area_of_interest")
        labels = {"email": "Email address", "area_of_interest": "Area of interest"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        interest = self.fields["area_of_interest"]
        interest.queryset = Category.objects.order_by("name")
        interest.required = True
        interest.empty_label = "Choose a subject..."
        self.fields["full_name"].widget.attrs.update(
            {"placeholder": "e.g. Priya Sharma", "autocomplete": "name", "autofocus": True}
        )
        email_attrs = self.fields["email"].widget.attrs
        email_attrs.update({"placeholder": "you@example.com", "autocomplete": "email"})
        email_attrs.pop("autofocus", None)  # the base form autofocuses USERNAME_FIELD
        _style_fields(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if CustomUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class EmailAuthenticationForm(AuthenticationForm):
    """Login form that uses the email address as the username."""

    username = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(
            attrs={"autofocus": True, "autocomplete": "email", "placeholder": "you@example.com"}
        ),
    )
    remember_me = forms.BooleanField(required=False, initial=True, label="Keep me signed in")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password"].widget.attrs["placeholder"] = "Your password"
        _style_fields(self)

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()
