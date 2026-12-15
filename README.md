# Фокус — задачи и помодоро

Спокойное рабочее пространство: список задач с дедлайнами, серверный
помодоро-таймер и статистика фокус-сессий. React + Vite на фронтенде,
FastAPI + SQLAlchemy на бэкенде, PostgreSQL как единственная база данных.

## Возможности

- Регистрация и вход по email, bcrypt-хеши, JWT, восстановление пароля
  по 6-значному коду из письма. Пока SMTP не подключён, код печатается
  в консоль сервера — на сайте он не показывается.
- Задачи: создание, редактирование, дедлайн, выполнение, удаление,
  удаление выполненных, фильтры «Все / В работе / Готово», поиск,
  сортировка по дате/дедлайну/названию.
- Помодоро: 1 / 1 / 1 минута (демо-режим для показа; классика 25 / 5 / 15),
  пауза и продолжение, отмена с подтверждением, автоматический перерыв,
  длинный перерыв после четвёртой сессии.
- Публичный таймер `/timer` без аккаунта (сессии не сохраняются) — как в
  исходном продукте; после входа те же сессии пишутся в PostgreSQL.
- Таймер хранится на сервере: переживает перезагрузку и закрытие вкладки,
  синхронизируется между устройствами и вкладками через WebSocket.
- Статистика: сессии и минуты за сегодня, серия активных дней, недельный
  график, время по задачам, история сессий (включая прерванные).
- Настройки: имя, смена пароля (инвалидирует другие сессии), браузерные
  уведомления, удаление аккаунта.
- Адаптивный интерфейс, состояния загрузки/пустоты/ошибок, клавиатурная
  доступность, тёмная auth-панель, единая дизайн-система.
- PostgreSQL: FK, каскады, CHECK-ограничения, индексы, частичный уникальный
  индекс «одна активная сессия на пользователя», Alembic-миграции.

## Стек

| Слой | Технологии |
| --- | --- |
| Frontend | React 19, React Router 7, Vite 8, CSS-переменные, без UI-библиотеки |
| Backend | Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2, psycopg 3, python-jose, passlib/bcrypt |
| БД | PostgreSQL 17/18 + Alembic |
| Realtime | WebSocket (`/ws`) |
| Деплой | Docker Compose: PostgreSQL + FastAPI + nginx (SPA) |

## Структура

```
app/
  main.py            FastAPI-приложение, middleware, WebSocket, SPA fallback
  config.py          настройки из окружения/.env
  database.py        engine, SessionLocal, Base
  models.py          User, Task, FocusSession, PasswordResetToken
  schemas/           Pydantic-схемы по доменам: auth, account, tasks, sessions, stats, common
  security.py        bcrypt, JWT, rate limiter
  deps.py            текущий пользователь, client IP
  routers/           auth, account, tasks, sessions, stats, health
  services/          бизнес-логика (auth, account, tasks, sessions, stats, email)
  ws.py              реестр соединений и broadcast
alembic/             миграции 0001, 0002
scripts/             import_legacy.py, QA-скрипты
tests/               pytest (28 тестов API/WS), файлы по доменам
frontend/src/        pages, components, hooks, context, api, styles
  styles/pages/      page-level CSS по экранам (tasks, focus, auth, stats, settings, guest)
docs/                AUDIT.md, DESIGN_SYSTEM.md, FIGMA.md, TESTING.md
TEAM_WORK_PLAN.md    разделение на 8 частей, ветки, PR и порядок интеграции
```

`main.py` в корне — тонкая обратная совместимость для `uvicorn main:app`.

## Быстрый запуск локально

Нужны PostgreSQL, Python 3.13, Node.js 22+.

1. Создайте роль и базы (если ещё нет):

   ```bash
   psql -d postgres -c "CREATE ROLE focus LOGIN PASSWORD 'focus-local';"
   createdb -O focus focus
   createdb -O focus focus_test
   ```

2. Настройте окружение:

   ```bash
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   # вставьте значение в SECRET_KEY
   ```

3. Запустите backend (сам применит миграции и создаст `.venv` при первом запуске):

   ```bash
   ./run.sh
   ```

   API: <http://127.0.0.1:8000>, документация: <http://127.0.0.1:8000/docs>.

4. Во втором терминале — frontend:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   Приложение: <http://localhost:5173>. Vite проксирует `/api` и `/ws` на
   `http://127.0.0.1:8000` (можно переопределить `BACKEND_URL`).

При первом открытии создайте аккаунт. Данные сохраняются в PostgreSQL.

### Production-сборка без Docker

```bash
cd frontend && npm ci && npm run build && cd ..
./run.sh   # FastAPI раздаст frontend/dist с того же origin
```

## Запуск через Docker Compose

```bash
cp .env.example .env
# обязательно задайте стойкий SECRET_KEY и POSTGRES_PASSWORD
docker compose up --build -d
```

- Приложение: <http://localhost:5173> (nginx + SPA)
- API: <http://localhost:8000> (только loopback)
- PostgreSQL: внутренняя сеть Compose, том `focus_pg_data`
- Backend при старте выполняет `alembic upgrade head`.

Пока SMTP не подключён, код восстановления пароля печатается в консоль:

```bash
docker compose logs -f backend | grep -A3 "КОД ВОССТАНОВЛЕНИЯ"
```

Либо задайте `RESET_CODE_STATIC` (в Compose это `123456`) — тогда код
всегда один и тот же и его удобно вводить на показе.

Остановка без потери данных: `docker compose stop`.
Полное удаление данных: `docker compose down -v` (том PostgreSQL).

## Переменные окружения

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `DATABASE_URL` | `postgresql+psycopg://focus:focus-local@127.0.0.1:5432/focus` | Подключение к PostgreSQL |
| `SECRET_KEY` | dev-значение | Подпись JWT; обязательно заменить |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Время жизни токена |
| `ENVIRONMENT` | `development` | Окружение |
| `RESET_CODE_STATIC` | — | Фиксированный 6-значный код сброса для демо (в Compose `123456`); пусто = случайный |
| `RESET_CODE_TTL_MINUTES` | `10` | Срок жизни кода сброса пароля |
| `RESET_CODE_MAX_ATTEMPTS` | `5` | Неверных вводов кода до блокировки |
| `FRONTEND_BASE_URL` | `http://localhost:5173` | Публичный адрес фронтенда (CORS) |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Разрешённые origin |
| `APP_TIMEZONE` | `Asia/Tomsk` | Часовой пояс статистики и серии |
| `RATE_LIMIT_ATTEMPTS` | `10` | Попыток логина/сброса за окно |
| `RATE_LIMIT_WINDOW_SECONDS` | `300` | Окно rate limit |
| `SMTP_HOST/PORT/USERNAME/PASSWORD/FROM` | — | Отправка писем сброса; без SMTP ссылка пишется в лог |
| `POSTGRES_PASSWORD` | `focus-local` | Пароль БД для Compose |
| `LOG_LEVEL` | `INFO` | Уровень логирования |

## Миграции

```bash
.venv/bin/alembic upgrade head       # применить
.venv/bin/alembic downgrade -1      # откатить одну
.venv/bin/alembic current            # текущая версия
```

- `0001_initial` — users, tasks, focus_sessions, password_reset_tokens,
  индексы, CHECK, каскады, partial unique active session.
- `0002_session_task_title` — снимок названия задачи в сессии, чтобы история
  сохранялась после удаления задачи.
- `0003_reset_code_attempts` — счётчик неверных вводов кода сброса пароля.

Проверено на отдельной БД: `upgrade head` → 5 таблиц, `downgrade base` → чисто.

### Импорт старых данных

Старые SQLite-файлы (`focus.db`, `focus 2.db`) не удаляются. Импорт:

```bash
.venv/bin/python -m scripts.import_legacy --sqlite "focus 2.db" --dry-run
.venv/bin/python -m scripts.import_legacy --sqlite "focus 2.db"
```

Скрипт идемпотентен, читает SQLite read-only, сохраняет bcrypt-хеши и
`legacy_username`. Пользователь может войти старым паролем, указав username.
MySQL-том Docker сохранён; при необходимости данные переносятся тем же
принципом (users/tasks) — структура описана в `docs/AUDIT.md`.

## API (кратко)

| Метод | Путь | Назначение |
| --- | --- | --- |
| POST | `/api/auth/register` | Регистрация, авто-вход |
| POST | `/api/auth/login` | Вход по email/username |
| GET/PATCH | `/api/auth/me` | Профиль |
| POST | `/api/auth/password` | Смена пароля |
| POST | `/api/auth/forgot-password` | Запрос сброса |
| POST | `/api/auth/reset-password` | Новый пароль по email + коду |
| DELETE | `/api/auth/account` | Удаление аккаунта |
| GET/POST | `/api/tasks` | Список с `status/q/sort`; создание |
| GET/PATCH/PUT/DELETE | `/api/tasks/{id}` | Задача; PUT без тела — toggle (совместимость) |
| DELETE | `/api/tasks/completed` | Удалить выполненные |
| GET | `/api/sessions/active` | Активная сессия + завершённая при reconciliation |
| POST | `/api/sessions/start` | Старт фокуса/перерыва |
| POST | `/api/sessions/{id}/pause\|resume\|complete\|cancel` | Управление |
| GET | `/api/sessions` | История |
| GET | `/api/stats` | Статистика |
| GET | `/api/health` | Healthcheck + БД |
| WS | `/ws` | События `tasks_changed`, `session_changed` |

Совместимость: `/api/register`, `/api/login` (OAuth2 form), `/api/me`,
`PUT /api/tasks/{id}` без тела.

## Тесты

```bash
# backend (использует focus_test)
.venv/bin/python -m pytest -q          # 28 passed

# frontend
cd frontend && npx eslint . && npm run build   # 0 errors, production build

# браузерный E2E (Chrome for Testing + Selenium, нужен запущенный стек)
.venv/bin/python scripts/qa_e2e.py     # 42/42 checks
```

Проверены регистрация/вход/сброс пароля, CRUD и фильтры задач, таймер,
авто-перерыв, статистика, настройки, удаление аккаунта, WebSocket,
адаптивность 390/768/1024/1440 и отсутствие console errors.
Подробные результаты, Docker-проверка и известные ограничения —
в [`docs/TESTING.md`](docs/TESTING.md).

## Безопасность

- Пароли — bcrypt; длина ограничена 72 байтами (ограничение bcrypt).
- JWT подписан HS256; `token_version` инвалидирует токены после смены/сброса
  пароля. Срок жизни — 24 часа.
- Все запросы к задачам/сессиям скоупятся по `user_id`; чужие id → 404.
- SQLAlchemy с параметризованными запросами; SQL-инъекции исключены.
- Rate limit на login/forgot (in-process; при нескольких воркерах нужен Redis).
- WebSocket проверяет origin и токен; CORS ограничен списком origin.
- Секреты только на сервере/.env; `.env` в `.gitignore`; CSP/security headers
  в nginx.
- Сброс пароля: одноразовый 6-значный код, HMAC-SHA256 с `SECRET_KEY` в БД,
  TTL 10 минут, лимит неверных попыток, инвалидация предыдущих кодов.
  Код никогда не возвращается в ответе API: он уходит письмом, а пока SMTP
  не настроен — печатается в консоль сервера.
- `RESET_CODE_STATIC` (в Compose `123456`) задаёт постоянный код для демо и
  отключает случайную генерацию. На реальном сервере переменную нужно убрать.

## Ограничения

- Email-доставка сброса требует SMTP; без него код пишется в лог сервера
  (`docker compose logs -f backend`) и на сайте не отображается.
- Нет подтверждения email и смены email.
- JWT хранится в `localStorage` (совместимость с исходным клиентом). Для
  максимальной защиты от XSS стоит перейти на httpOnly-cookie сессии.
- Rate limiter in-memory рассчитан на один процесс.
- Дата-инпуты используют нативный контрол браузера.

## Дизайн и Figma

- Figma-файл: <https://www.figma.com/design/J0x2caFQTzno3mkNgq7tK6/Untitled>
  (переименуйте «Untitled» в «Фокус — Time Manager / UI Kit»).
- Дизайн-система: [`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md).
- Аудит и решения: [`docs/AUDIT.md`](docs/AUDIT.md).
- Figma: [`docs/FIGMA.md`](docs/FIGMA.md) — страницы, секции, компоненты,
  переменные, ограничения Starter-плана и соответствие сайту.

Figma содержит Cover, Foundations (39 переменных, 10 текстовых стилей),
Components (Button/Badge/Field/Task Row/Timer Panel/Toast/Modal/Skeleton и др.),
Dashboard, Statistics, Settings, четыре auth-экрана, Mobile 390, Tablet 768,
Running/Paused/Break, modal overlay, login error и empty state.

> Figma Starter разрешает только 3 страницы на файл, поэтому разделы
> 00–07 собраны как три страницы + именованные секции. Это ограничение
> тарифа, а не пропущенная работа; для 8 физических страниц нужен Professional.

## Проверенный Docker-запуск

Стек собран и проверен: PostgreSQL 17, backend (миграции при старте),
nginx SPA. Все контейнеры healthy; через nginx проходят регистрация,
задачи, сессии, `/api/health` и WebSocket. Подробности — в
[`docs/TESTING.md`](docs/TESTING.md).
