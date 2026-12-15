# Тестирование «Фокус»

Все проверки выполнялись на реально запущенном приложении и PostgreSQL.
Даты: 17 ноября 2026, Asia/Tomsk.

## Окружение

- macOS (Apple Silicon), Python 3.13.3, Node.js 24.1 / образ Node 22,
  PostgreSQL 18.6 локально, Docker 28.3.3, Chrome for Testing 157,
  Firefox 152 (использовался для первичной визуальной проверки).
- Backend: FastAPI + SQLAlchemy 2 + psycopg 3.
- Frontend: React 19 + Vite 8.
- Docker: PostgreSQL 17 + FastAPI + nginx.

## Backend / API — 28 тестов

```bash
.venv/bin/python -m pytest -q
# 28 passed, 94 warnings in 12.68s
```

Покрыто:

- регистрация, дубликат email, валидация email/пароля;
- вход по email и legacy-username, неверный пароль, неизвестный пользователь;
- защита эндпоинтов, `/api/me`, обновление профиля;
- смена пароля и инвалидация старого JWT;
- полный сброс пароля, повторное использование токена, смена пароля;
- удаление аккаунта и каскад данных;
- CRUD задач, нормализация названия, дедлайны, фильтры, поиск `%`/`_`,
  сортировки, массовое удаление выполненных, legacy-toggle без тела;
- изоляция пользователей (чужие задачи/сессии → 404);
- старт/пауза/продолжение/отмена сессии, запрет второй активной сессии;
- завершение до дедлайна → 409, завершение после дедлайна → статистика;
- авто-перерыв после 4 фокусов, длинный перерыв, break не влияет на фокус;
- reconciliation активной сессии после перезагрузки;
- серия дней, недельные бакеты, by-task, total;
- снимок названия задачи в истории после удаления задачи;
- WebSocket: проверка токена, `ready`, broadcast `tasks_changed`.

## Миграции

На отдельной БД `focus_migration_test`:

```bash
alembic upgrade head     # 0001 + 0002 → 5 таблиц (включая alembic_version)
alembic downgrade base   # остаётся только alembic_version
```

Проверено: upgrade/downgrade без ошибок, partial unique index и CHECK
создаются, `task_title_snapshot` добавляется и откатывается.

## Frontend

```bash
cd frontend
npx eslint .        # 0 errors / 0 warnings
npm run build       # 59 modules, JS 356.52 kB (106.79 kB gzip), CSS 43.59 kB
```

- Нет ошибок сборки, нет горизонтального скролла на 390/768/1024/1440.
- Проверены loading/empty/error/success состояния, модальные окна с focus
  trap и Esc, bottom sheet на мобильном, клавиатурные подписи.

## Браузерный E2E — 42/42

```bash
.venv/bin/python scripts/qa_e2e.py
# === E2E RESULT: 42/42 checks passed ===
```

Сценарии:

1. Регистрация и авто-вход.
2. Создание задачи, нормализация названия, дедлайн, авто-выбор для фокуса.
3. Редактирование задачи.
4. Выполнение задачи и обновление статистики.
5. Фильтры «Все / В работе / Готово».
6. Поиск и пустой результат поиска.
7. Удаление задачи с подтверждением.
8. Таймер: старт, обратный отсчёт, пауза, продолжение, отмена.
9. Реальная 5-секундная фокус-сессия через API → авто-перерыв 05:00,
   `focus-panel--break`, запись в статистику.
10. Выход, ошибка неверного пароля, повторный вход.
11. Восстановление пароля: dev-ссылка, reset, вход с новым паролем.
12. Профиль: смена имени, смена пароля.
13. Адаптивность: 1440/1024/768/390 для `/`, `/stats`, `/settings`,
    `innerWidth == scrollWidth`, нижняя навигация и скрытие desktop-nav.
14. Отсутствие SEVERE console errors.
15. Удаление аккаунта и проверка невозможности входа.
16. Публичный таймер `/timer` в production-сборке: h1, старт, обратный
    отсчёт 25:00 → 24:58, отсутствие console errors, без горизонтального
    скролла.

Примечание: в двух местах Selenium не смог кликнуть нативно из-за позиции
кнопки ниже viewport (координаты 979 px при innerHeight 800); тест использовал
JS-click fallback. Это ограничение координатного клика WebDriver, а не
дефект интерфейса: после прокрутки пользователь нажимает кнопку штатно.
Оба сценария прошли, ошибки не скрывались.

## Запуск браузерного E2E

`scripts/qa_e2e.py` использует Chrome for Testing и chromedriver, пути можно
задать через `CHROME_BINARY` и `CHROMEDRIVER`; по умолчанию ожидает
`/tmp/chrome-testing/...`. Альтернативно установите совместимый Chrome и
chromedriver и задайте переменные окружения.

## Визуальная проверка

Скриншоты: `artifacts/screenshots/final-*.png` и `artifacts/figma/*.png`.

- Desktop 1440: login, register, forgot, dashboard (idle/running/paused/break),
  task modal, stats, settings, error modal.
- Mobile 390 через CDP `Emulation.setDeviceMetricsOverride`:
  dashboard, tasks, stats, login; без горизонтального скролла.
- Tablet 768: dashboard.
- Figma-экспорт: cover, dashboard, statistics, settings, login, mobile.

## Docker Compose

```bash
docker compose up --build -d
```

Результат:

- `focus-todo-db-1` — PostgreSQL 17, healthy.
- `focus-todo-backend-1` — FastAPI, healthy, миграции применены при старте.
- `focus-todo-frontend-1` — nginx + SPA, healthy.
- `GET /api/health` через nginx и напрямую → `{"status":"ok","database":"ok"}`.
- Через nginx: регистрация → задача → `/stats` → старт/отмена сессии →
  WebSocket `ready` + `tasks_changed` → удаление аккаунта.
- Все три контейнера healthy; порты только на loopback.
- Production-сборка открыта в Chrome 157: `/login` отрендерился,
  `h1 = «С возвращением»`, viewport 1440, `scrollWidth == innerWidth`,
  favicon 200, **SEVERE console errors: 0**.
- Найден и исправлен дефект деплоя: `public/favicon.svg` копировался с
  правами 600 и nginx отдавал 403; после `chmod 644` и пересборки — 200.

## Импорт старых данных

```bash
.venv/bin/python -m scripts.import_legacy --sqlite "focus 2.db" --dry-run
.venv/bin/python -m scripts.import_legacy --sqlite "focus 2.db"
```

Импортирован пользователь `smoke_user_1`; bcrypt-хеш сохранён, задачи
отсутствовали. Повторный запуск идемпотентен.

## Остающиеся ограничения

- SMTP не настроен: reset-ссылка пишется в лог backend; при `DEV_MODE=true`
  возвращается в API для локальной проверки.
- Нет подтверждения/смены email.
- JWT хранится в localStorage (совместимость с исходным клиентом).
- Rate limiter in-memory рассчитан на один процесс.
- Figma Starter: 3 страницы, поэтому секции вместо 8 страниц.

## Проверка после подготовки командной структуры (19.11.2026)

Структурная подготовка не меняла поведение приложения. Повторная проверка:

```bash
.venv/bin/python -m pytest -q
# 28 passed

cd frontend && npx eslint . && npm run build
# 0 errors; 61 module; dist/assets/index-*.js 359.87 kB (107.54 kB gzip)

.venv/bin/python /tmp/qa_e2e_current.py   # копия scripts/qa_e2e.py с BASE=http://localhost:4175
# === E2E RESULT: 42/42 checks passed ===
```

E2E запускался на текущем коде: backend `127.0.0.1:8002`, Vite preview
`localhost:4175` с прокси на 8002. Для WebSocket в `CORS_ORIGINS` временно
добавлен `http://localhost:4175`. Проверены регистрация, задачи, таймер,
авто-перерыв, статистика, сброс пароля, настройки, удаление аккаунта,
адаптивность 390/768/1024/1440 и отсутствие SEVERE console errors.

Дополнительно:

- `alembic upgrade head` → `alembic downgrade base` на временной БД
  `focus_migration_check_*` — без ошибок; БД удалена после проверки.
- Визуальная регрессия после разделения `pages.css` на доменные файлы:
  0 отличающихся пикселей для login/stats/settings/guest/mobile; 148 px
  антиалиасинга в динамическом блоке статистики dashboard.
- `npm audit --omit=dev` — 0 vulnerabilities в production-зависимостях.
- Тесты разделены по доменам: `test_auth.py`, `test_account.py`,
  `test_health.py`, `test_tasks.py`, `test_sessions.py`, `test_stats.py`,
  `test_websocket.py`; общая инфраструктура — `conftest.py`.
