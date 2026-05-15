# MiniTrack

MiniTrack - учебная микросервисная система управления задачами по мотивам Trello/Jira. Проект собран по ТЗ из `Tracker.pdf` и `rbac.pdf`: API Gateway на Nginx, три FastAPI-сервиса и отдельная PostgreSQL база для каждого сервиса.

## Состав

- `gateway` - Nginx, единая точка входа `http://localhost`.
- `user-service` - регистрация, вход, JWT, refresh, гостевые ссылки, роли и permissions.
- `main-service` - отделы, доски, колонки, задачи, комментарии, вложения.
- `notification-service` - уведомления пользователей.
- `user-db`, `main-db`, `notification-db` - отдельные PostgreSQL 15 базы.
- `services/shared/minitrack_common` - общий код: настройки, БД, JWT/RBAC, ошибки, internal HTTP client.

## Быстрый запуск

```bash
cp .env.example .env
docker compose -f docker-compose.dev.yml up --build
```

После запуска:

- Пользовательский интерфейс: `http://localhost`
- Gateway: `http://localhost`
- User Swagger: `http://localhost:8001/docs`
- Main Swagger: `http://localhost:8002/docs`
- Notification Swagger: `http://localhost:8003/docs`

Дефолтный пользователь создается автоматически:

```text
email: admin@minitrack.dev
password: admin123
```

## Production-like режим

```bash
cp .env.example .env
docker compose up --build -d
```

## Docker Swarm / Stack

Для проверки горизонтального масштабирования и горячих обновлений добавлен `docker-stack.yml`.

```powershell
docker swarm init
.\deploy\build-images.ps1 -Version latest
docker stack deploy --resolve-image never -c docker-stack.yml minitrack
```

Подробности: [deploy/README.md](deploy/README.md) и [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Rolling update одного сервиса:

```bash
docker compose up -d --build --no-deps --scale main-service=2 main-service
docker compose up -d --no-deps --scale main-service=1 main-service
```

## RBAC

Permissions кладутся в JWT при логине. Поэтому `main-service` и `notification-service` проверяют права локально, без прямого доступа к БД `user-service`.

Роли:

- `guest`
- `developer`
- `team_lead`
- `dept_manager`
- `admin`

Ключевые permissions реализованы в `services/shared/minitrack_common/permissions.py`.

## Основные маршруты

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `GET /auth/token`
- `POST /auth/guest`
- `GET|PUT|DELETE /users/{id}`
- `GET|POST /departments/`
- `PUT /departments/{id}/add-user`
- `PUT /departments/{id}/add-board`
- `GET|POST /boards/`
- `PUT|DELETE /boards/{id}`
- `PUT /boards/{id}/archive`
- `PUT /boards/{id}/restore`
- `POST /boards/{id}/clone`
- `GET|POST /columns/`
- `PUT|DELETE /columns/{id}`
- `POST /tasks/`
- `GET|PUT|DELETE /tasks/{id}`
- `PUT /tasks/{id}/assign`
- `POST /tasks/{id}/attach`
- `DELETE /tasks/{id}/attach?fileId=1`
- `POST|PUT /comments/`
- `GET|DELETE /comments/{id}`
- `GET /notifications/?userId=1&page=1&limit=50`
- `PUT /notifications/mark-as-read`

## Статусная модель задач

Статус задачи определяется колонкой. Запрещенные переходы проверяются в `main-service`:

- `Backlog -> Review`
- `Review -> Backlog`
- `Done -> In Progress`

Переход в `On Hold` требует поле `holdReason`.
