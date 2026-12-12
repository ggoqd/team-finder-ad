"""Вьюхи приложения users."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import DetailView, ListView

from projects.mixins import SafePaginationMixin
from team_finder.constants import PAGINATION_PAGE_SIZE

from .forms import ChangePasswordForm, LoginForm, ProfileEditForm, RegistrationForm
from .models import User

# Канонические значения фильтра из задания + короткие алиасы.
FILTER_ALIASES = {
    "owners-of-favorite-projects": "owners-of-favorite-projects",
    "owners-of-participating-projects": "owners-of-participating-projects",
    "interested-in-my-projects": "interested-in-my-projects",
    "participants-of-my-projects": "participants-of-my-projects",
    "favorites": "owners-of-favorite-projects",
    "participated": "owners-of-participating-projects",
    "likes": "interested-in-my-projects",
    "participants": "participants-of-my-projects",
}


def register_view(request):
    """GET — форма, POST — создание пользователя и редирект на страницу входа."""
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = RegistrationForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Аккаунт создан. Теперь войдите в систему.")
        return redirect("users:login")

    return render(request, "users/register.html", {"form": form})


def login_view(request):
    """Вход по email и паролю."""
    if request.user.is_authenticated:
        return redirect("projects:list")

    form = LoginForm(request.POST or None)
    if form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["email"],
            password=form.cleaned_data["password"],
        )
        if user is None:
            form.add_error(None, "Неверный email или пароль")
        else:
            login(request, user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("projects:list")

    return render(request, "users/login.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:list")


class UserListView(SafePaginationMixin, ListView):
    """Список пользователей: новые сверху, пагинация по 12, 4 фильтра."""

    model = User
    template_name = "users/participants.html"
    context_object_name = "participants"
    paginate_by = PAGINATION_PAGE_SIZE

    def get_queryset(self):
        queryset = User.objects.all().order_by("-date_joined", "-id")

        requested_filter = self.request.GET.get("filter")
        active_filter = None

        if self.request.user.is_authenticated and requested_filter:
            active_filter = FILTER_ALIASES.get(requested_filter)
            me = self.request.user

            if active_filter == "owners-of-favorite-projects":
                queryset = queryset.filter(owned_projects__interested_users=me)
            elif active_filter == "owners-of-participating-projects":
                queryset = queryset.filter(owned_projects__participants=me)
            elif active_filter == "interested-in-my-projects":
                queryset = queryset.filter(favorites__owner=me)
            elif active_filter == "participants-of-my-projects":
                queryset = queryset.filter(participated_projects__owner=me)

            if active_filter:
                queryset = queryset.exclude(pk=me.pk).distinct()

        self.active_filter = active_filter

        # Поиск по имени/фамилии/email — дополнительная возможность.
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query)
                | Q(surname__icontains=query)
                | Q(email__icontains=query)
            )

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        active_filter = getattr(self, "active_filter", None)
        context["active_filter"] = active_filter

        # query_prefix сохраняет фильтр при перелистывании страниц.
        params = []
        if active_filter:
            params.append(f"filter={active_filter}")
        if self.request.GET.get("q"):
            params.append(f"q={self.request.GET['q']}")
        context["query_prefix"] = ("&".join(params) + "&") if params else ""
        return context


class UserDetailView(DetailView):
    """Публичный профиль. В шаблоне переменная ``user`` — владелец профиля."""

    model = User
    template_name = "users/user-details.html"
    context_object_name = "profile_user"
    pk_url_kwarg = "user_id"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["user"] = self.object
        return context


@login_required
def profile_edit_view(request, user_id: int | None = None):
    """Редактирование профиля: свой, либо любой для администратора."""
    target_pk = user_id or request.user.pk
    if target_pk != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("Можно редактировать только свой профиль.")

    profile = get_object_or_404(User, pk=target_pk)
    form = ProfileEditForm(
        request.POST or None,
        request.FILES or None,
        instance=profile,
    )

    if form.is_valid():
        form.save()
        messages.success(request, "Профиль обновлён.")
        return redirect("users:detail", user_id=profile.pk)

    return render(request, "users/edit_profile.html", {"form": form, "user": profile})


@login_required
def change_password_view(request):
    form = ChangePasswordForm(request.user, request.POST or None)
    if form.is_valid():
        form.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, "Пароль изменён.")
        return redirect("users:detail", user_id=request.user.pk)

    return render(request, "users/change_password.html", {"form": form})
