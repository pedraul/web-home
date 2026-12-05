from django import forms
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.forms import AuthenticationForm

from services.forms import EmailLoginForm


User = get_user_model()


class StudentLoginForm(EmailLoginForm):
    """Email (or username) and password; unlike the staff login, any active account may sign in."""

    def confirm_login_allowed(self, user):
        AuthenticationForm.confirm_login_allowed(self, user)


class SignupForm(forms.Form):
    first_name = forms.CharField(max_length=60, widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(max_length=60, widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    password1 = forms.CharField(
        label="Password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="At least 8 characters, not only numbers.",
    )
    password2 = forms.CharField(
        label="Confirm password", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Sign in instead.")
        return email

    def clean(self):
        cleaned = super().clean()
        p1, p2 = cleaned.get("password1"), cleaned.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "The two passwords don’t match.")
        elif p1:
            user = User(
                username=cleaned.get("email", ""), email=cleaned.get("email", ""),
                first_name=cleaned.get("first_name", ""), last_name=cleaned.get("last_name", ""),
            )
            try:
                password_validation.validate_password(p1, user)
            except forms.ValidationError as error:
                self.add_error("password1", error)
        return cleaned

    def save(self):
        data = self.cleaned_data
        return User.objects.create_user(
            username=data["email"], email=data["email"], password=data["password1"],
            first_name=data["first_name"].strip(), last_name=data["last_name"].strip(),
        )


class ProfileForm(forms.Form):
    first_name = forms.CharField(max_length=60)
    last_name = forms.CharField(max_length=60)
    email = forms.EmailField()

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Another account already uses this email.")
        return email


ALLOWED_UPLOADS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv",
    ".png", ".jpg", ".jpeg", ".zip", ".py", ".html", ".css", ".js",
}
MAX_UPLOAD_MB = 20


class SubmissionForm(forms.Form):
    file = forms.FileField(required=False)
    note = forms.CharField(required=False, max_length=2000)

    def clean_file(self):
        f = self.cleaned_data.get("file")
        if not f:
            return f
        ext = "." + f.name.rsplit(".", 1)[-1].lower() if "." in f.name else ""
        if ext not in ALLOWED_UPLOADS:
            raise forms.ValidationError("This file type isn’t accepted. Use PDF, Word, Excel, PowerPoint, images, ZIP or code files.")
        if f.size > MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(f"The file is larger than {MAX_UPLOAD_MB} MB.")
        return f

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("file") and not (cleaned.get("note") or "").strip():
            raise forms.ValidationError("Please attach a file or write your answer in the comment box.")
        return cleaned
