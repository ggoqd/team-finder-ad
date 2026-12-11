# TeamFinder — итоговый проект (вариант 1)

Платформа, на которой разработчики, дизайнеры и другие специалисты находят
единомышленников для pet-проектов.

Реализован **вариант 1: страница «Избранное» + фильтрация пользователей**.

Бэкенд написан под готовый фронтенд из стартового репозитория
(`templates_var1/` и `static/`) — HTML-шаблоны и JavaScript не менялись
за исключением мелких правок, перечисленных в разделе «Отличия от заготовки».

---

## Стек

| Компонент | Версия / назначение |
|---|---|
| Python | 3.12+ |
| Django | 5.2 |
| PostgreSQL | 16 — основная БД (как требует задание) |
| Pillow | генерация аватаров-заглушек |
| python-decouple | чтение `.env` |
| Gunicorn + WhiteNoise | production-запуск |
| Docker Compose | PostgreSQL + Django |

---

## Быстрый запуск через Docker (рекомендуется)

```bash
cp .env_example .env      # заполните DJANGO_SECRET_KEY
docker compose up -d --build
docker compose exec web python manage.py seed_demo
```

- приложение: <http://localhost:8000/>
- админка: <http://localhost:8000/admin/>

Создать администратора:

```bash
docker compose exec web python manage.py createsuperuser
```

Остановить:

```bash
docker compose down
```

Данные сохраняются в volumes (`postgres_data`, `media_data`, `static_data`),
поэтому перезапуск контейнеров их не стирает.

---

## Запуск без Docker (PostgreSQL)

1. Поднимите PostgreSQL (например, `docker compose up -d db`).
2. Создайте и активируйте виртуальное окружение:

   ```bash
   python -m venv venv
   source venv/bin/activate      # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Скопируйте `.env_example` в `.env` и укажите параметры БД:
   `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`,
   `POSTGRES_PORT`.
4. Примените миграции и загрузите демо-данные:

   ```bash
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver
   ```

5. Откройте <http://localhost:8000/>.

### Быстрый режим на SQLite (только для проверки без PostgreSQL)

В `.env` добавьте строку:

```text
DATABASE_ENGINE=sqlite3
```

и выполните `python manage.py migrate`. Для сдачи проекта используется
PostgreSQL — SQLite нужен лишь для быстрого локального прогона тестов.

---

## Тестовые пользователи

Команда `python manage.py seed_demo` создаёт трёх пользователей, у каждого
есть как минимум один проект. Пароль у всех: `password123`.

| Email | Пароль | Проект |
|---|---|---|
| `alice@example.com` | `password123` | TaskFlow — менеджер личных задач |
| `bob@example.com` | `password123` | EventMap — карта городских событий |
| `carol@example.com` | `password123` | BookClub — клуб совместного чтения |

Между ними настроены связи, чтобы все четыре фильтра сразу давали результат:

- Борис и Вера участвуют в проекте Алисы;
- Алиса участвует в проектах Бориса и Веры;
- Алиса добавила в избранное проекты Бориса и Веры;
- Борис и Вера добавили в избранное проект Алисы.

Повторный запуск команды безопасен — данные не дублируются.

---

## Тесты

```bash
python manage.py test
```

40 автотестов покрывают:

- модель `User`: генерация аватара, хеширование пароля, нормализация телефона;
- регистрацию, вход, выход, смену пароля;
- уникальность email и телефона (включая `8...` против `+7...`);
- валидацию ссылки на GitHub (только `github.com`);
- права на редактирование профиля и проектов;
- пагинацию по 12 и мягкую обработку `?page=999`;
- четыре фильтра пользователей и исключение самого себя из результатов;
- избранное (AJAX-JSON `{"status": "ok", "favorited": bool}`);
- участие в проекте (JSON-ключ `participant`, как ждёт фронтенд);
- завершение проекта;
- наличие CSRF-cookie на страницах с AJAX.

---

## Структура проекта

```text
team_finder/        настройки, корневые URL, WSGI/ASGI
users/              своя модель User, регистрация/вход, профиль, фильтры
projects/           модель Project, избранное, участие, завершение
templates_var1/     готовый фронтенд (вариант 1) — используется
static/             CSS/JS/шрифты/картинки из стартового репозитория
docs/               материалы задания
```

Модели и связи:

```text
User
 ├─ owned_projects      ← Project.owner (ForeignKey)
 ├─ participated_projects ← Project.participants (ManyToMany)
 └─ favorites           → Project (ManyToMany, related_name="interested_users")
```

---

## Основные URL

| Страница | URL |
|---|---|
| Главная (список проектов) | `/projects/list/` (и алиас `/project/list/`) |
| Проект | `/projects/<id>/` |
| Создание проекта | `/projects/create-project/` |
| Редактирование проекта | `/projects/<id>/edit/` |
| Избранное | `/projects/favorites/` |
| Пользователи | `/users/list/` |
| Профиль | `/users/<id>/` |
| Редактирование профиля | `/users/edit-profile/` (и `/users/<id>/edit/`) |
| Регистрация | `/users/register/` |
| Вход | `/users/login/` |
| Выход | `/users/logout/` |
| Смена пароля | `/users/change-password/` |
| Админка | `/admin/` |

AJAX-эндпоинты (POST, только для авторизованных):

| Эндпоинт | Ответ |
|---|---|
| `/projects/<id>/toggle-favorite/` | `{"status": "ok", "favorited": bool}` |
| `/projects/<id>/toggle-participate/` | `{"status": "ok", "participant": bool}` |
| `/projects/<id>/complete/` | `{"status": "ok", "project_status": "closed"}` |

---

## Фильтрация пользователей (вариант 1)

GET-параметр `filter` на `/users/list/`, учитывается только для
авторизованных пользователей:

| Значение `filter` | Кого показывает |
|---|---|
| `owners-of-favorite-projects` | авторов проектов, добавленных мной в избранное |
| `owners-of-participating-projects` | авторов проектов, в которых я участвую |
| `interested-in-my-projects` | тех, кому нравятся мои проекты |
| `participants-of-my-projects` | участников моих проектов |

Пример:

```text
/users/list/?filter=participants-of-my-projects
```

Текущий пользователь из результатов исключается, дубликаты M2M убираются
через `distinct()`. Активный фильтр подсвечивается, ссылка «Сбросить»
возвращает полный список.

Реализация — `users/views.py`, `UserListView.get_queryset()`.

---

## Права доступа

| Роль | Возможности |
|---|---|
| Гость | проекты, профили, регистрация, вход |
| Авторизованный | всё выше + избранное, создание/редактирование/завершение своих проектов, участие в чужих, редактирование своего профиля, смена пароля |
| Администратор | всё выше + `/admin/`: создание, блокировка, удаление пользователей, смена пароля любого пользователя, редактирование и удаление любых проектов |

---

## Сортировка и пагинация

| Страница | Порядок | Размер страницы |
|---|---|---|
| Проекты | по `created_at`, новые сверху | 12 |
| Пользователи | по `date_joined`, новые сверху (id как tie-breaker) | 12 |
| Избранное | по `created_at`, новые сверху | 12 |

> **Про сортировку пользователей.** В материалах задания есть расхождение:
> урок «Рекомендации по реализации» предлагает сортировать пользователей
> «в порядке добавления в базу (по id)», а урок «Функциональность проекта»
> и чек-лист сдачи требуют «по дате добавления от новых к старым».
> Выбран вариант из **чек-листа сдачи** — новые сверху. Порядок по id для
> этого проекта эквивалентен, так как `date_joined` заполняется при создании.
> Если ревьюер ожидает обратный порядок, достаточно поменять одну строку
> в `users/views.py` (`UserListView.get_queryset`).

Неверный номер страницы (`?page=999`, `?page=abc`) не приводит к 404 —
показывается первая или последняя страница (`projects/mixins.py`).

## Отличия от заготовки

Шаблоны и статика из `templates_var1/` и `static/` сохранены, но в трёх
местах потребовались правки, чтобы фронтенд заработал корректно:

1. **`team_finder/settings.py`** — реализованы настройки: шаблоны подхватываются
   из `templates_var1` (по `TASK_VERSION`), добавлены приложения `users` и
   `projects`, настроены `ALLOWED_HOSTS`, статика, медиа, WhiteNoise.
2. **`users/views.py`** — в контекст `user-details.html` передаётся `user`,
   равный владельцу профиля (шаблон использует `user`, а не
   `profile_user`), а в `header.html` ссылка ведёт на
   `/users/edit-profile/` без id — поэтому реализованы оба адреса.
3. **CSRF для AJAX** — на страницах списков и странице проекта нет HTML-форм,
   поэтому Django не выставлял cookie `csrftoken`, и `fetch` из
   `project-fav-toggle.js` / `projects.js` получал 403. На вьюхи
   `ProjectListView`, `FavoriteProjectListView`, `ProjectDetailView`
   добавлен `@method_decorator(ensure_csrf_cookie)`.

Дополнительно (не влияет на контракты фронтенда):

- добавлен миксин мягкой пагинации (`projects/mixins.py`): `?page=999`
  показывает последнюю страницу вместо 404;
- в форму профиля добавлена валидация телефона с нормализацией
  (`8 999 123-45-67` → `+79991234567`) и проверкой уникальности;
- максимальная длина поля телефона в форме увеличена до 32 символов,
  чтобы принимать номера с пробелами и дефисами (в БД по-прежнему 12).
- в список пользователей добавлен необязательный поиск `?q=` (работает
  вместе с фильтром и сохраняется при перелистывании страниц).

Шаблоны `templates_var2` и `templates_var3` удалены, так как реализован
вариант 1.

---

## Production

1. `DJANGO_DEBUG=False`
2. длинный случайный `DJANGO_SECRET_KEY`
3. домен в `ALLOWED_HOSTS`, при HTTPS — `CSRF_TRUSTED_ORIGINS`
4. `python manage.py check --deploy`
5. резервное копирование PostgreSQL и каталога `media/`

`entrypoint.sh` сам применяет миграции, собирает статику и запускает
Gunicorn на порту 8000.


## Проверка перед сдачей

```bash
# 1. линтер (PEP 8, длина строки до 100)
pip install ruff
ruff check . --line-length 100 --exclude migrations --ignore RUF012

# 2. проверка конфигурации Django
python manage.py check

# 3. миграции актуальны
python manage.py makemigrations --check --dry-run

# 4. автотесты
python manage.py test
```

Все четыре команды должны завершиться без ошибок. Текущий статус:
`ruff` — All checks passed, `check` — no issues, миграции актуальны,
40 тестов проходят.

### CI через GitHub Actions (необязательный пункт)

Файл `.github/workflows/ci.yml` настроен на два джоба:

1. **lint** — `ruff check` с длиной строки 100;
2. **tests** — PostgreSQL 16 как service-контейнер, `manage.py check`,
   `makemigrations --check`, `python manage.py test`.

Джоб тестов запускается на настоящем PostgreSQL, то есть CI проверяет
именно ту конфигурацию, которая нужна ревьюеру.
