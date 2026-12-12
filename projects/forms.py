"""Формы приложения projects."""

from __future__ import annotations

from django import forms

from users.validators import validate_github_url

from .models import Project


class ProjectForm(forms.ModelForm):
    """Форма создания и редактирования проекта."""

    class Meta:
        model = Project
        fields = ("name", "description", "github_url", "status")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Например, TeamFinder"}),
            "description": forms.Textarea(
                attrs={
                    "rows": 6,
                    "placeholder": "Расскажите об идее, целях и задачах проекта",
                }
            ),
        }

    def clean_github_url(self) -> str:
        return validate_github_url(self.cleaned_data.get("github_url", ""))
