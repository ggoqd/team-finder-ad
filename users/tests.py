"""Тесты пользователей: модель, формы, регистрация/вход, фильтры."""

from __future__ import annotations

import tempfile

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from projects.models import Project

User = get_user_model()


class MediaTempTestCase(TestCase):
    """Аватары генерируются при сохранении — пишем их во временную папку."""

    @classmethod
    def setUpClass(cls):
        cls._media_dir = tempfile.TemporaryDirectory(prefix="teamfinder-users-")
        cls._media_override = override_settings(MEDIA_ROOT=cls._media_dir.name)
        cls._media_override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._media_override.disable()
        cls._media_dir.cleanup()


class UserModelTests(MediaTempTestCase):
    def test_avatar_is_generated_and_password_is_hashed(self):
        user = User.objects.create_user(
            email="User@Example.COM",
            password="StrongPass123!",
            name="Анна",
            surname="Тестова",
        )
        self.assertEqual(user.email, "user@example.com")
        self.assertTrue(user.avatar.name.endswith(".png"))
        self.assertNotEqual(user.password, "StrongPass123!")
        self.assertTrue(user.check_password("StrongPass123!"))

    def test_avatar_letter_fits_inside_image_for_wide_glyphs(self):
        """Широкие буквы не выходят за границы аватара."""
        from PIL import Image

        from team_finder.constants import AVATAR_SIZE
        from users.services import _fit_font, generate_default_avatar

        for letter in "ЩWЁАМU":
            font = _fit_font(letter, AVATAR_SIZE)
            bbox = font.getbbox(letter)
            width = bbox[2] - bbox[0]
            height = bbox[3] - bbox[1]
            self.assertLessEqual(width, AVATAR_SIZE, f"буква {letter} шире картинки")
            self.assertLessEqual(height, AVATAR_SIZE, f"буква {letter} выше картинки")

        avatar = generate_default_avatar("Щука")
        image = Image.open(avatar)
        self.assertEqual(image.size, (AVATAR_SIZE, AVATAR_SIZE))

    def test_phone_is_normalized_to_plus_seven(self):
        user = User.objects.create_user(
            email="phone@example.com",
            password="StrongPass123!",
            name="Иван",
            surname="Тестов",
            phone="8 (999) 123-45-67",
        )
        self.assertEqual(user.phone, "+79991234567")

    def test_invalid_phone_is_rejected(self):
        user = User(
            email="bad@example.com",
            name="Иван",
            surname="Тестов",
            phone="12345",
        )
        with self.assertRaises(ValidationError):
            user.full_clean()


class RegistrationFormTests(MediaTempTestCase):
    def test_registration_creates_user_with_generated_avatar(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Мария",
                "surname": "Иванова",
                "email": "maria@example.com",
                "password": "VeryStrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("users:login"))
        user = User.objects.get(email="maria@example.com")
        self.assertTrue(user.check_password("VeryStrongPass123!"))
        self.assertTrue(user.avatar)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            email="taken@example.com",
            password="StrongPass123!",
            name="Занятый",
            surname="Email",
        )
        response = self.client.post(
            reverse("users:register"),
            {
                "name": "Новый",
                "surname": "Пользователь",
                "email": "TAKEN@example.com",
                "password": "VeryStrongPass123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "уже зарегистрирован")


class AuthTests(MediaTempTestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="viewer@example.com",
            password="StrongPass123!",
            name="Зритель",
            surname="Тестов",
            phone="+79990000001",
        )

    def test_login_by_email_is_case_insensitive(self):
        response = self.client.post(
            reverse("users:login"),
            {"email": "VIEWER@example.com", "password": "StrongPass123!"},
        )
        self.assertRedirects(response, reverse("projects:list"))

    def test_login_error_message(self):
        response = self.client.post(
            reverse("users:login"),
            {"email": "viewer@example.com", "password": "wrong"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Неверный email или пароль")

    def test_logout_redirects_to_project_list(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("users:logout"))
        self.assertRedirects(response, reverse("projects:list"))

    def test_guest_cannot_open_edit_profile(self):
        response = self.client.get(reverse("users:edit-profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("users:login"), response["Location"])

    def test_only_owner_can_edit_profile(self):
        other = User.objects.create_user(
            email="other@example.com",
            password="StrongPass123!",
            name="Другой",
            surname="Пользователь",
        )
        self.client.force_login(other)
        response = self.client.get(reverse("users:edit", kwargs={"user_id": self.user.pk}))
        self.assertEqual(response.status_code, 403)

    def test_owner_edits_profile_and_phone_is_normalized(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit-profile"),
            {
                "name": "Зритель",
                "surname": "Тестов",
                "about": "Обновлено",
                "phone": "8 999 000 00 02",
                "github_url": "https://github.com/viewer",
            },
        )
        self.assertRedirects(response, reverse("users:detail", kwargs={"user_id": self.user.pk}))
        self.user.refresh_from_db()
        self.assertEqual(self.user.phone, "+79990000002")
        self.assertEqual(self.user.github_url, "https://github.com/viewer")
        self.assertEqual(self.user.about, "Обновлено")

    def test_duplicate_phone_in_different_format_is_rejected(self):
        # У второго пользователя номер записан через +7...
        User.objects.create_user(
            email="second@example.com",
            password="StrongPass123!",
            name="Второй",
            surname="Пользователь",
            phone="+79995550002",
        )
        self.client.force_login(self.user)
        # ...а первый пытается сохранить тот же номер через 8...
        response = self.client.post(
            reverse("users:edit-profile"),
            {
                "name": "Зритель",
                "surname": "Тестов",
                "about": "",
                "phone": "8 999 555 00 02",
                "github_url": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "уже указан")

    def test_non_github_link_is_rejected(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:edit-profile"),
            {
                "name": "Зритель",
                "surname": "Тестов",
                "about": "",
                "phone": "+79990000001",
                "github_url": "https://gitlab.com/viewer",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "именно на GitHub")

    def test_password_change(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change-password"),
            {
                "old_password": "StrongPass123!",
                "new_password1": "NewStrongPass123!",
                "new_password2": "NewStrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("users:detail", kwargs={"user_id": self.user.pk}))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass123!"))

    def test_password_change_rejects_wrong_old_password(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("users:change-password"),
            {
                "old_password": "wrong",
                "new_password1": "NewStrongPass123!",
                "new_password2": "NewStrongPass123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "неверно")


class UserListViewTests(MediaTempTestCase):
    def setUp(self):
        self.me = User.objects.create_user(
            email="me@example.com",
            password="StrongPass123!",
            name="Я",
            surname="Текущий",
        )

    def test_list_shows_twelve_per_page_and_newest_first(self):
        for index in range(14):
            User.objects.create_user(
                email=f"user{index}@example.com",
                password="StrongPass123!",
                name=f"Имя{index}",
                surname="Тестов",
            )
        response = self.client.get(reverse("users:list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["participants"]), 12)
        self.assertTrue(response.context["is_paginated"])

        # Чек-лист сдачи: пользователи отсортированы по дате регистрации,
        # новые сверху.
        joined = [user.date_joined for user in response.context["participants"]]
        self.assertEqual(joined, sorted(joined, reverse=True))

    def test_guest_filter_is_ignored(self):
        response = self.client.get(reverse("users:list"), {"filter": "favorites"})
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["active_filter"])

    def test_soft_pagination_does_not_404(self):
        response = self.client.get(reverse("users:list"), {"page": 999})
        self.assertEqual(response.status_code, 200)

    def test_four_filters(self):
        author = User.objects.create_user(
            email="author@example.com",
            password="StrongPass123!",
            name="Автор",
            surname="Проекта",
        )
        # Автор — создатель проекта, в котором я участвую.
        project = Project.objects.create(name="Проект автора", owner=author)
        project.participants.add(author, self.me)
        # Я добавил проект в избранное.
        self.me.favorites.add(project)
        # Мой проект, в котором автор участвует, и он его лайкнул.
        my_project = Project.objects.create(name="Мой проект", owner=self.me)
        my_project.participants.add(self.me, author)
        author.favorites.add(my_project)
        # Для фильтра «кому нравятся мои проекты» нужен ещё один лайк.
        liker = User.objects.create_user(
            email="liker@example.com",
            password="StrongPass123!",
            name="Лайкер",
            surname="Моих",
        )
        liker.favorites.add(my_project)

        self.client.force_login(self.me)

        cases = {
            "owners-of-favorite-projects": author,
            "owners-of-participating-projects": author,
            "interested-in-my-projects": author,
            "participants-of-my-projects": author,
        }
        for value, expected in cases.items():
            with self.subTest(value=value):
                response = self.client.get(reverse("users:list"), {"filter": value})
                participants = list(response.context["participants"])
                self.assertIn(expected, participants)
                self.assertNotIn(self.me, participants)
                self.assertEqual(response.context["active_filter"], value)

    def test_query_prefix_keeps_filter_in_pagination(self):
        for index in range(14):
            User.objects.create_user(
                email=f"fn{index}@example.com",
                password="StrongPass123!",
                name=f"Имя{index}",
                surname="Тестов",
            )
        author = User.objects.create_user(
            email="author2@example.com",
            password="StrongPass123!",
            name="Автор",
            surname="Проекта",
        )
        project = Project.objects.create(name="P", owner=author)
        project.participants.add(author, self.me)
        author.favorites.add(Project.objects.create(name="MP", owner=self.me))

        self.client.force_login(self.me)
        response = self.client.get(
            reverse("users:list"),
            {"filter": "owners-of-participating-projects"},
        )
        self.assertEqual(response.context["query_prefix"], "filter=owners-of-participating-projects&")


class UserDetailViewTests(MediaTempTestCase):
    def test_profile_uses_profile_owner_in_template(self):
        owner = User.objects.create_user(
            email="owner@example.com",
            password="StrongPass123!",
            name="Владелец",
            surname="Профиля",
        )
        viewer = User.objects.create_user(
            email="viewer2@example.com",
            password="StrongPass123!",
            name="Смотрящий",
            surname="Другой",
        )
        self.client.force_login(viewer)
        response = self.client.get(reverse("users:detail", kwargs={"user_id": owner.pk}))
        self.assertEqual(response.status_code, 200)
        # В шаблоне `user` — владелец профиля, а не текущий пользователь.
        self.assertEqual(response.context["user"], owner)
        self.assertContains(response, "Владелец")
