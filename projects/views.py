"""Вьюхи приложения projects.

Контракты фронтенда (templates_var1 + static/js/projects.js):

* ``toggle-favorite``  → ``{"status": "ok", "favorited": bool}``
* ``toggle-participate`` → ``{"status": "ok", "participant": bool}``
* ``complete`` → ``{"status": "ok", "project_status": "closed"}``
* списки рендерят ``page_obj`` и ``query_prefix``;
* карточки проверяют ``project in user.favorites.all``.
"""

from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from .forms import ProjectForm
from .mixins import SafePaginationMixin
from .models import Project


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ProjectListView(SafePaginationMixin, ListView):
    """Главная страница: проекты от новых к старым, 12 на страницу.

    ``ensure_csrf_cookie`` обязателен: сердечко шлёт AJAX, а cookie
    ``csrftoken`` Django выставляет только там, где есть ``{% csrf_token %}``.
    На странице списка форм нет — без декоратора JS получал бы 403.
    """

    model = Project
    template_name = "projects/project_list.html"
    context_object_name = "projects"
    paginate_by = 12

    def get_queryset(self):
        return Project.objects.select_related("owner").order_by("-created_at")


@method_decorator(ensure_csrf_cookie, name="dispatch")
class FavoriteProjectListView(SafePaginationMixin, LoginRequiredMixin, ListView):
    """Приватная страница избранного текущего пользователя."""

    template_name = "projects/favorite_projects.html"
    context_object_name = "projects"
    paginate_by = 12

    def get_queryset(self):
        return (
            self.request.user.favorites.select_related("owner")
            .order_by("-created_at")
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class ProjectDetailView(DetailView):
    """Детальная страница проекта.

    В шаблоне ``user`` — текущий пользователь (из контекст-процессора),
    поэтому контекст вьюхи его не перекрывает. Cookie csrftoken нужен
    для кнопок «в избранное», «участвовать» и «завершить».
    """

    model = Project
    template_name = "projects/project-details.html"
    context_object_name = "project"

    def get_queryset(self):
        return Project.objects.select_related("owner").prefetch_related("participants")


class ProjectCreateView(LoginRequiredMixin, CreateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"

    def form_valid(self, form):
        form.instance.owner = self.request.user
        response = super().form_valid(form)
        # Автор автоматически становится участником.
        self.object.participants.add(self.request.user)
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = False
        return context

    def get_success_url(self):
        return reverse_lazy("projects:detail", args=[self.object.pk])


class IsOwnerOrStaffMixin(UserPassesTestMixin):
    def test_func(self) -> bool:
        project = self.get_object()
        user = self.request.user
        return user.is_authenticated and (user.is_staff or user.pk == project.owner_id)


class ProjectUpdateView(LoginRequiredMixin, IsOwnerOrStaffMixin, UpdateView):
    model = Project
    form_class = ProjectForm
    template_name = "projects/create-project.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["is_edit"] = True
        return context

    def get_success_url(self):
        return reverse_lazy("projects:detail", args=[self.object.pk])


@login_required
@require_POST
def toggle_favorite_view(request, pk: int):
    """Добавить/убрать проект из избранного текущего пользователя."""
    project = get_object_or_404(Project, pk=pk)
    user = request.user

    if user.favorites.filter(pk=project.pk).exists():
        user.favorites.remove(project)
        favorited = False
    else:
        user.favorites.add(project)
        favorited = True

    return JsonResponse({"status": "ok", "favorited": favorited})


@login_required
@require_POST
def toggle_participate_view(request, pk: int):
    """Вступить в проект или отказаться от участия."""
    project = get_object_or_404(Project, pk=pk)
    user = request.user

    if user.pk == project.owner_id:
        return JsonResponse(
            {"status": "error", "message": "Автор уже участвует в своём проекте."},
            status=400,
        )

    if project.participants.filter(pk=user.pk).exists():
        project.participants.remove(user)
        participant = False
    else:
        if project.status != Project.Status.OPEN:
            return JsonResponse(
                {"status": "error", "message": "Проект закрыт, набор участников завершён."},
                status=400,
            )
        project.participants.add(user)
        participant = True

    return JsonResponse({"status": "ok", "participant": participant})


@login_required
@require_POST
def complete_project_view(request, pk: int):
    """Завершить проект: только автор (или администратор), только открытый."""
    project = get_object_or_404(Project, pk=pk)

    if not request.user.is_staff and project.owner_id != request.user.pk:
        return JsonResponse(
            {"status": "error", "message": "Недостаточно прав."},
            status=403,
        )

    if project.status != Project.Status.OPEN:
        return JsonResponse(
            {"status": "error", "message": "Проект уже завершён."},
            status=400,
        )

    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])

    return JsonResponse({"status": "ok", "project_status": "closed"})
