"""Тесты проектов: модель, список, избранное, участие, завершение."""

from __future__ import annotations

import tempfile

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .forms import ProjectForm
from .models import Project

User = get_user_model()


class MediaTempTestCase(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media_dir = tempfile.TemporaryDirectory(prefix="teamfinder-projects-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir.name)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        cls._media_dir.cleanup()


class ProjectTestCase(MediaTempTestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="StrongPass123!",
            name="Владелец",
            surname="Проекта",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="StrongPass123!",
            name="Другой",
            surname="Участник",
        )
        self.project = Project.objects.create(
            name="Тестовый проект",
            description="Описание",
            owner=self.owner,
        )
        self.project.participants.add(self.owner)


class ProjectListTests(ProjectTestCase):
    def test_root_redirects_to_project_list(self):
        response = self.client.get("/")
        self.assertRedirects(response, reverse("projects:list"), fetch_redirect_response=False)

    def test_project_list_is_paginated_by_twelve(self):
        for index in range(14):
            Project.objects.create(name=f"Проект {index}", owner=self.owner)
        response = self.client.get(reverse("projects:list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"]), 12)
        self.assertTrue(response.context["is_paginated"])

    def test_soft_pagination_does_not_404(self):
        response = self.client.get(reverse("projects:list"), {"page": 999})
        self.assertEqual(response.status_code, 200)

    def test_card_shows_owner_name_and_status(self):
        response = self.client.get(reverse("projects:list"))
        self.assertContains(response, "Тестовый проект")
        self.assertContains(response, "Владелец")
        self.assertContains(response, "Открыт")

    def test_list_has_no_n_plus_one_queries(self):
        """Число запросов не растёт с количеством карточек."""
        authors = []
        for index in range(5):
            author = User.objects.create_user(
                email=f"author{index}@example.com",
                password="StrongPass123!",
                name=f"Автор{index}",
                surname="Тестов",
            )
            authors.append(author)
            project = Project.objects.create(name=f"Проект {index}", owner=author)
            project.participants.add(author, self.other)

        with self.assertNumQueries(3):
            response = self.client.get(reverse("projects:list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Проект 4")


class FavoriteTests(ProjectTestCase):
    def test_guest_is_redirected_from_favorites_page(self):
        response = self.client.get(reverse("projects:favorites"))
        self.assertRedirects(
            response,
            f"{reverse('users:login')}?next={reverse('projects:favorites')}",
            fetch_redirect_response=False,
        )

    def test_guest_cannot_toggle_favorite(self):
        response = self.client.post(
            reverse("projects:toggle-favorite", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 302)

    def test_toggle_favorite_returns_expected_json(self):
        self.client.force_login(self.other)
        url = reverse("projects:toggle-favorite", args=[self.project.pk])

        response = self.client.post(url)
        self.assertEqual(response.json(), {"status": "ok", "favorited": True})
        self.assertTrue(self.other.favorites.filter(pk=self.project.pk).exists())

        response = self.client.post(url)
        self.assertEqual(response.json(), {"status": "ok", "favorited": False})
        self.assertFalse(self.other.favorites.filter(pk=self.project.pk).exists())

    def test_favorites_page_shows_only_own_projects_and_lists_page_shows_state(self):
        self.other.favorites.add(self.project)
        self.client.force_login(self.other)

        response = self.client.get(reverse("projects:favorites"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context["projects"]), [self.project])

        response = self.client.get(reverse("projects:list"))
        self.assertEqual(next(iter(response.context["page_obj"])), self.project)
        self.assertContains(response, 'data-fav="true"')

    def test_list_query_count_does_not_grow_with_favorite_checks(self):
        """Проверка избранного в карточке не даёт запрос на каждую строку."""
        self.client.force_login(self.other)
        self.other.favorites.add(self.project)

        for index in range(6):
            extra = Project.objects.create(name=f"Ещё {index}", owner=self.owner)
            extra.participants.add(self.owner)

        with self.assertNumQueries(7):
            response = self.client.get(reverse("projects:list"))

        self.assertContains(response, 'data-fav="true"')

    def test_favorites_page_requires_csrf_cookie_for_ajax(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("projects:list"))
        self.assertIn("csrftoken", response.cookies)


class ParticipateTests(ProjectTestCase):
    def test_toggle_participate_returns_expected_json(self):
        self.client.force_login(self.other)
        url = reverse("projects:toggle-participate", args=[self.project.pk])

        response = self.client.post(url)
        self.assertEqual(response.json(), {"status": "ok", "participant": True})
        self.assertTrue(self.project.participants.filter(pk=self.other.pk).exists())

        response = self.client.post(url)
        self.assertEqual(response.json(), {"status": "ok", "participant": False})
        self.assertFalse(self.project.participants.filter(pk=self.other.pk).exists())

    def test_owner_cannot_join_own_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse("projects:toggle-participate", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 400)

    def test_closed_project_does_not_accept_new_participants(self):
        self.project.status = Project.Status.CLOSED
        self.project.save(update_fields=["status"])
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:toggle-participate", args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.project.participants.filter(pk=self.other.pk).exists())


class CompleteProjectTests(ProjectTestCase):
    def test_owner_completes_project(self):
        self.client.force_login(self.owner)
        response = self.client.post(reverse("projects:complete", args=[self.project.pk]))
        self.assertEqual(response.json(), {"status": "ok", "project_status": "closed"})
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, Project.Status.CLOSED)

    def test_already_closed_project_returns_error(self):
        self.project.status = Project.Status.CLOSED
        self.project.save(update_fields=["status"])
        self.client.force_login(self.owner)
        response = self.client.post(reverse("projects:complete", args=[self.project.pk]))
        self.assertEqual(response.status_code, 400)

    def test_non_owner_cannot_complete(self):
        self.client.force_login(self.other)
        response = self.client.post(reverse("projects:complete", args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)


class ProjectFormTests(ProjectTestCase):
    def test_create_project_sets_owner_and_participant(self):
        self.client.force_login(self.other)
        response = self.client.post(
            reverse("projects:create"),
            {
                "name": "Новый проект",
                "description": "Описание",
                "github_url": "https://github.com/example/repo",
                "status": Project.Status.OPEN,
            },
        )
        project = Project.objects.get(name="Новый проект")
        self.assertRedirects(response, reverse("projects:detail", args=[project.pk]))
        self.assertEqual(project.owner, self.other)
        self.assertTrue(project.participants.filter(pk=self.other.pk).exists())

    def test_non_github_url_is_rejected(self):
        form = ProjectForm(
            data={
                "name": "Проект",
                "description": "",
                "github_url": "https://example.com/repo",
                "status": Project.Status.OPEN,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("github_url", form.errors)

    def test_only_owner_or_staff_can_edit(self):
        self.client.force_login(self.other)
        response = self.client.get(reverse("projects:edit", args=[self.project.pk]))
        self.assertEqual(response.status_code, 403)

        self.other.is_staff = True
        self.other.save(update_fields=["is_staff"])
        response = self.client.get(reverse("projects:edit", args=[self.project.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_edit"])

    def test_edit_form_is_prefilled(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse("projects:edit", args=[self.project.pk]))
        self.assertContains(response, "Тестовый проект")
        self.assertContains(response, "Редактирование проекта")
