from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

User = get_user_model()


class LoginForm(forms.Form):
    username = forms.CharField(
        label="Логин",
        max_length=150,
        widget=forms.TextInput(attrs={
            "autocomplete": "username",
            "class": "w-full rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30",
            "placeholder": "Логин (username)"
        }),
    )
    password = forms.CharField(
        label="Құпиясөз",
        widget=forms.PasswordInput(attrs={
            "autocomplete": "current-password",
            "class": "w-full rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30",
            "placeholder": "Құпиясөз"
        }),
    )


class SignupForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Құпиясөз",
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "class": "w-full rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30",
            "placeholder": "Құпиясөз"
        }),
    )
    password2 = forms.CharField(
        label="Құпиясөзді қайталау",
        widget=forms.PasswordInput(attrs={
            "autocomplete": "new-password",
            "class": "w-full rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30",
            "placeholder": "Құпиясөзді қайта енгізіңіз"
        }),
    )

    class Meta:
        model = User
        fields = ("username",)
        widgets = {
            "username": forms.TextInput(attrs={
                "autocomplete": "username",
                "class": "w-full rounded-xl border border-slate-800 bg-slate-950/40 px-4 py-3 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-cyan-500/30",
                "placeholder": "Логин (мысалы: baglan16)"
            })
        }

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Бұл логин бос емес. Басқасын таңдаңыз.")
        return username

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password1") or ""
        p2 = cleaned.get("password2") or ""
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Құпиясөздер сәйкес келмейді.")
        if p1:
            validate_password(p1)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user
