"""Создать демонстрационных пользователей и проекты.

Требование задания: несколько тестовых пользователей, у каждого — хотя бы
один проект. Команда идемпотентна: повторный запуск не дублирует данные.

Запуск::

    python manage.py seed_demo
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from projects.models import Project
from users.models import User

DEMO_PASSWORD = "password123"

DEMO_USERS = [
    {
        "email": "alice@example.com",
        "name": "Алиса",
        "surname": "Иванова",
        "phone": "+79990000001",
        "about": "Backend-разработчик. Люблю Django, PostgreSQL и понятную архитектуру.",
        "github_url": "https://github.com/example",
    },
    {
        "email": "bob@example.com",
        "name": "Борис",
        "surname": "Петров",
        "phone": "+79990000002",
        "about": "Frontend-разработчик: интерфейсы, доступность, немного дизайна.",
        "github_url": "https://github.com/example",
    },
    {
        "email": "carol@example.com",
        "name": "Вера",
        "surname": "Смирнова",
        "phone": "+79990000003",
        "about": "Продуктовый дизайнер. Превращаю сложные идеи в простые сценарии.",
        "github_url": "https://github.com/example",
    },
]

DEMO_PROJECTS = [
    {
        "owner": "alice@example.com",
        "name": "TaskFlow — менеджер личных задач",
        "description": (
            "Помогаем командам планировать спринты и не терять важные задачи. "
            "Ищем фронтендера и дизайнера."
        ),
        "github_url": "https://github.com/example/taskflow",
    },
    {
        "owner": "bob@example.com",
        "name": "EventMap — карта городских событий",
        "description": (
            "Сервис для поиска концертов, встреч и локальных мероприятий. "
            "Нужен бэкенд на Django и человек, который разбирается в картах."
        ),
        "github_url": "https://github.com/example/eventmap",
    },
    {
        "owner": "carol@example.com",
        "name": "BookClub — клуб совместного чтения",
        "description": (
            "Платформа для книжных клубов: обсуждения, закладки и рекомендации. "
            "Ищем разработчиков и активных читателей."
        ),
        "github_url": "https://github.com/example/bookclub",
    },
]


class Command(BaseCommand):
    help = "Создать демонстрационных пользователей и проекты."

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        for data in DEMO_USERS:
            query = User.objects.filter(email=data["email"])
            if query.exists():
                user = query.first()
                for field, value in data.items():
                    if field != "email":
                        setattr(user, field, value)
                user.set_password(DEMO_PASSWORD)
                user.save()
            else:
                user = User.objects.create_user(password=DEMO_PASSWORD, **data)
            users[user.email] = user

        projects = {}
        for data in DEMO_PROJECTS:
            owner = users[data["owner"]]
            project, _ = Project.objects.get_or_create(
                owner=owner,
                name=data["name"],
                defaults={
                    "description": data["description"],
                    "github_url": data["github_url"],
                    "status": Project.Status.OPEN,
                },
            )
            # Автор — участник своего проекта.
            project.participants.add(owner)
            projects[owner.email] = project

        alice = users["alice@example.com"]
        bob = users["bob@example.com"]
        carol = users["carol@example.com"]

        # Перекрёстные связи, чтобы все четыре фильтра было видно на демо-данных.
        projects["bob@example.com"].participants.add(alice)
        projects["carol@example.com"].participants.add(alice, bob)
        # Борис и Вера участвуют в проекте Алисы — тогда у неё работает
        # фильтр «Участники моих проектов».
        projects["alice@example.com"].participants.add(bob, carol)

        alice.favorites.add(projects["bob@example.com"], projects["carol@example.com"])
        bob.favorites.add(projects["alice@example.com"])
        carol.favorites.add(projects["alice@example.com"])

        self.stdout.write(self.style.SUCCESS("Демо-данные готовы."))
        self.stdout.write(f"Пароль для всех пользователей: {DEMO_PASSWORD}")
        for email, user in users.items():
            self.stdout.write(f"  {email} — {user.full_name}")
