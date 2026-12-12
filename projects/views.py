"""Вьюхи приложения projects."""

from __future__ import annotations

from http import HTTPStatus

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from team_finder.constants import PAGINATION_PAGE_SIZE

from .forms import ProjectForm
from .mixins import IsOwnerOrStaffMixin, SafePaginationMixin
from .models import Project

PROJECT_ID_KWARG = "project_id"


class UserFavoritesPrefetchMixin:
    """Prefetch избранного для проверки ``project in user.favorites.all``."""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        if user.is_authenticated:
            context["user"] = (
                get_user_model().objects.prefetch_related("favorites").get(pk=user.pk)
            )
        return context


def _projects_with_owner_and_participants():
    """Queryset для карточек: автор и участники без лишних запросов."""
    return (
        Project.objects.select_related("owner")
        .prefetch_related("participants")
        .order_by("-created_at")
    )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ProjectListView(UserFavoritesPrefetchMixin, SafePaginationMixin, ListView):
    """Лента проектов: новые сверху, 12 на страницу.

    ``ensure_csrf_cookie`` нужен для AJAX-кнопки избранного.
    """

    model = Project
    template_name = "projects/project_list.html"
    paginate_by = PAGINATION_PAGE_SIZE

    def get_queryset(self):
        return _projects_with_owner_and_participants()


@method_decorator(ensure_csrf_cookie, name="dispatch")
class FavoriteProjectListView(
    UserFavoritesPrefetchMixin, SafePaginationMixin, LoginRequiredMixin, ListView
):
    """Избранное текущего пользователя."""

    template_name = "projects/favorite_projects.html"
    context_object_name = "projects"
    paginate_by = PAGINATION_PAGE_SIZE

    def get_queryset(self):
        return (
            self.request.user.favorites.select_related("owner")
            .prefetch_related("participants")
            .order_by("-created_at")
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ProjectDetailView(DetailView):
    """Страница проекта."""

    model = Project
    template_name = "projects/project-details.html"
    pk_url_kwarg = PROJECT_ID_KWARG

    def get_queryset(self):
        return Project.objects.select_related("owner").prefetch_related("participants")


class ProjectCreateView(LoginRequiredMixin, CreateView):
    """Создание проекта. Автор автоматически становится участником."""

    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        self.object.participants.add(self.request.user)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = False
        return context

    def get_success_url(self):
        return reverse("projects:detail", kwargs={PROJECT_ID_KWARG: self.object.pk})


class ProjectUpdateView(LoginRequiredMixin, IsOwnerOrStaffMixin, UpdateView):
    """Редактирование проекта: только автор или администратор."""

    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"
    pk_url_kwarg = PROJECT_ID_KWARG

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = True
        return context

    def get_success_url(self):
        return reverse("projects:detail", kwargs={PROJECT_ID_KWARG: self.object.pk})


@login_required
@require_POST
def toggle_favorite_view(request, project_id: int):
    """Добавить/убрать проект из избранного текущего пользователя."""
    project = get_object_or_404(Project, pk=project_id)
    favorites = request.user.favorites

    favorited = favorites.filter(pk=project.pk).exists()
    if favorited:
        favorites.remove(project)
    else:
        favorites.add(project)

    return JsonResponse({"status": "ok", "favorited": not favorited})


@login_required
@require_POST
def toggle_participate_view(request, project_id: int):
    """Вступить в проект или отказаться от участия."""
    project = get_object_or_404(Project, pk=project_id)
    user = request.user

    if user.pk == project.owner_id:
        return JsonResponse(
            {"status": "error", "message": "Автор уже участвует в своём проекте."},
            status=HTTPStatus.BAD_REQUEST,
        )

    if participant := project.participants.filter(pk=user.pk).exists():
        project.participants.remove(user)
    else:
        if project.status != Project.Status.OPEN:
            return JsonResponse(
                {"status": "error", "message": "Проект закрыт, набор участников завершён."},
                status=HTTPStatus.BAD_REQUEST,
            )
        project.participants.add(user)

    return JsonResponse({"status": "ok", "participant": not participant})


@login_required
@require_POST
def complete_project_view(request, project_id: int):
    """Завершить проект: только автор (или администратор), только открытый."""
    project = get_object_or_404(Project, pk=project_id)

    if not request.user.is_staff and project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."},
            status=HTTPStatus.FORBIDDEN,
        )

    if project.status != Project.Status.OPEN:
        return JsonResponse(
            {"status": "error", "message": "Проект уже завершён."},
            status=HTTPStatus.BAD_REQUEST,
        )

    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])

    return JsonResponse({"status": "ok", "project_status": Project.Status.CLOSED})
