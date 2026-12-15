## Часть проекта

- [ ] Part 1 — Platform, data & deploy
- [ ] Part 2 — Identity & access
- [ ] Part 3 — Tasks workspace
- [ ] Part 4 — Focus timer & realtime
- [ ] Part 5 — Statistics & history
- [ ] Part 6 — Account settings & UI kit
- [ ] Part 7 — App shell & design tokens
- [ ] Part 8 — Quality, docs & delivery

**Разработчик:** @…
**Пара частей:** Part N из 8 (вторая часть: Part M)
**Ветка:** `part-N-…` → `develop`

## Что сделано

<!-- Кратко: цель части и изменения. Ссылка на issue. -->

Closes #…

## Зависимости и порядок

- Зависит от PR: #…
- Блокирует PR: #…
- Затрагивает общие файлы: …

## Проверка

- [ ] `python -m pytest -q` — все тесты зелёные
- [ ] `cd frontend && npm run lint` — 0 ошибок
- [ ] `cd frontend && npm run build` — сборка успешна
- [ ] `alembic upgrade head` / `downgrade base` (если менялись модели)
- [ ] Ручной smoke: вход → задача → таймер → статистика → настройки
- [ ] Нет секретов, `.env` и локальных БД в diff
- [ ] Нет конфликтных маркеров, ветка rebased на `develop`

## Скриншоты / заметки

<!-- Для UI-изменений: 390 / 768 / 1440. Для API: пример запроса/ответа. -->
