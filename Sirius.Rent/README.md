# Сириус.Аренда — сервис бронирования пространств

REST API для бронирования переговорных комнат и учебных пространств федеральной территории «Сириус». Реализовано в рамках конкурса «Всероссийский ИТ-раунд», трек «Разработка и управление программным обеспечением».

## Стек

- **Python 3.12 + FastAPI** — REST API, автогенерация документации Swagger/OpenAPI
- **SQLAlchemy 2.0 + SQLite** — хранение данных
- **Pydantic v2** — валидация входных данных
- **JWT (python-jose) + passlib/bcrypt** — аутентификация и роли
- **pytest + httpx** — тесты
- **Docker / Docker Compose** — упаковка
- Статический HTML/JS — минимальный веб-интерфейс

## Запуск локально

Требуется Python 3.11+.

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

uvicorn app.main:app --reload
```

Приложение поднимется на `http://localhost:8000`:
- `http://localhost:8000/` — веб-интерфейс (список комнат + форма бронирования)
- `http://localhost:8000/docs` — Swagger UI
- `http://localhost:8000/redoc` — ReDoc

При первом запуске автоматически создаётся администратор:
- `username: admin`
- `password: admin123`

Изменить учётные данные администратора или БД можно через переменные окружения (см. `app/config.py`): `DATABASE_URL`, `SECRET_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `ACCESS_TOKEN_EXPIRE_MINUTES`.

## Запуск в Docker

```bash
docker compose up --build
```

API будет доступен на `http://localhost:8000`. Данные SQLite сохраняются в volume `db_data`.

## Тесты

```bash
source venv/bin/activate
pytest -v
```

9 тестов покрывают: CRUD и валидацию комнат, проверку ролей (admin/user), проверку пересечений бронирований (409 Conflict), отмену и повторное бронирование освободившегося слота, поиск свободных пространств.

## Аутентификация

1. `POST /auth/register` — регистрация обычного пользователя (роль `user`).
2. `POST /auth/login` — вход (form-data: `username`, `password`), возвращает `access_token` (JWT).
3. Передавайте токен в заголовке `Authorization: Bearer <token>` для авторизованных действий.

Роли:
- **admin** — может создавать/редактировать/удалять пространства, отменять любые бронирования.
- **user** — может бронировать пространства и отменять только свои бронирования.

Бронирование доступно и без авторизации (достаточно указать `username` в теле запроса) — это соответствует MVP-требованиям задания; авторизация добавляет контроль владения бронью.

## Документация API

Полная интерактивная документация — `/docs` (Swagger UI). Кратко:

### Пространства

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| `POST` | `/rooms` | admin | Создать пространство |
| `GET` | `/rooms?min_capacity=&equipment=` | все | Список пространств с фильтрацией |
| `GET` | `/rooms/available?start=&end=&capacity=` | все | Поиск свободных пространств на интервал |
| `GET` | `/rooms/{id}` | все | Детали пространства |
| `PUT` | `/rooms/{id}` | admin | Редактировать пространство |
| `DELETE` | `/rooms/{id}` | admin | Удалить пространство |
| `GET` | `/rooms/{id}/bookings?date=YYYY-MM-DD` | все | Брони комнаты на дату |

Тело `POST /rooms` / `PUT /rooms/{id}`:
```json
{ "name": "Переговорная A", "capacity": 6, "equipment": ["проектор", "доска"] }
```

### Бронирования

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| `POST` | `/bookings` | все / user | Создать бронирование (с проверкой доступности) |
| `DELETE` | `/bookings/{id}` | владелец / admin | Отменить бронирование |

Тело `POST /bookings`:
```json
{
  "room_id": 1,
  "start_time": "2026-08-01T10:00:00",
  "end_time": "2026-08-01T11:00:00",
  "username": "ivanov"
}
```
Если запрос авторизован (передан JWT), `username` берётся из токена и поле в теле не обязательно.

### Аутентификация

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/auth/register` | Регистрация: `{"username": "...", "password": "..."}` |
| `POST` | `/auth/login` | Вход (form-data: `username`, `password`) → `{"access_token": "...", "token_type": "bearer"}` |

### Коды ответов

| Код | Когда |
|---|---|
| `200 OK` | успешный запрос (GET/PUT/DELETE) |
| `201 Created` | объект создан (POST) |
| `400 Bad Request` | ошибка валидации данных |
| `401 Unauthorized` | не передан/невалиден JWT |
| `403 Forbidden` | нет прав (не admin / чужая бронь) |
| `404 Not Found` | объект не найден |
| `409 Conflict` | пространство уже занято на выбранное время |

## Структура проекта

```
app/
├── main.py            # инициализация FastAPI, роутеры, сид-админ
├── config.py           # переменные окружения
├── database.py         # SQLAlchemy engine/session
├── models.py            # ORM-модели: User, Room, Booking
├── schemas.py           # Pydantic-схемы запросов/ответов
├── auth.py               # JWT, хэши паролей, зависимости ролей
└── routers/
    ├── auth.py           # /auth/register, /auth/login
    ├── rooms.py           # CRUD пространств, /rooms/available
    └── bookings.py         # бронирования, проверка пересечений
static/index.html         # минимальный веб-интерфейс
tests/                     # pytest-тесты
```
