# UC-12. Выпуск бета-главы

Запускаемый серверный срез ЛР-3: FastAPI → PublicationService → Release → SQLAlchemy → PostgreSQL/SQLite. Выпуск и ChapterReleased фиксируются одной транзакцией. Отправка писем и загрузка книг не реализованы в этом срезе.

## Быстрый запуск на Windows

Требуется Python 3.12. Открыть эту папку и запустить `run_demo.cmd`. При первом запуске нужны интернет и установка зависимостей. Скрипт использует локальную SQLite, создаёт демонстрационные записи и запускает API.

Альтернатива — команды в PowerShell из этой папки:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite+pysqlite:///./publisher.db"
.\.venv\Scripts\python.exe -m publisher.seed
.\.venv\Scripts\python.exe -m uvicorn publisher.api:create_app --factory --host 127.0.0.1 --port 8000
```

Открыть `http://127.0.0.1:8000/docs`. Остановка сервера — Ctrl+C. Повторный запуск seed не удаляет выпуски: если версия уже выпущена, повторный запрос вернёт 200.

## Первый запрос

В Swagger UI нажать Authorize и ввести `demo-publisher-token`. Выбрать POST `/api/books/{book_id}/chapter-versions/{version_id}/release`, нажать Try it out и указать:

| Параметр | Значение |
|---|---|
| book_id | 20000000-0000-0000-0000-000000000001 |
| version_id | 40000000-0000-0000-0000-000000000001 |

Первый запрос к новой базе: 201, created=true. Повтор: 200, created=false, прежний release_id. Статус recorded_in_outbox означает запись события, а не отправленное письмо.

## Демонстрационные данные

| Сценарий | Токен | book_id | version_id | Ожидается |
|---|---|---|---|---|
| Выпуск опубликованной версии | demo-publisher-token | 20000000-0000-0000-0000-000000000001 | 40000000-0000-0000-0000-000000000001 | 201, затем 200 |
| Автор пытается выпустить главу | demo-author-token | 20000000-0000-0000-0000-000000000001 | 40000000-0000-0000-0000-000000000001 | 403 |
| Неактивный издатель | demo-inactive-token | 20000000-0000-0000-0000-000000000001 | 40000000-0000-0000-0000-000000000001 | 403 |
| Черновик | demo-publisher-token | 20000000-0000-0000-0000-000000000001 | 40000000-0000-0000-0000-000000000002 | 409 not_ready |
| Готовая книга, не beta | demo-publisher-token | 20000000-0000-0000-0000-000000000002 | 40000000-0000-0000-0000-000000000003 | 409 not_beta |
| Версия не той книги | demo-publisher-token | 20000000-0000-0000-0000-000000000002 | 40000000-0000-0000-0000-000000000001 | 404 |

Эти токены являются публичными учебными значениями. Локальный сервер привязан к 127.0.0.1. Для промышленного запуска нужны отдельное управление секретами и HTTPS; этот демонстрационный режим не заявляет выполнение всех NFR платформы.

## Тесты

Запустить `run_tests.cmd` либо:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.lock.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Без TEST_DATABASE_URL собирается 23 теста: SQLite, memory и защита имени тестовой БД. Проверены commit/rollback, повторный и параллельный выпуск, отказы в доступе и ошибки предметной области. Возможное предупреждение TestClient о HTTP-библиотеке не является падением теста.

Для PostgreSQL создать отдельную пустую базу `publisher_test`, после чего указать её адрес:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://user:password@127.0.0.1:5432/publisher_test"
.\.venv\Scripts\python.exe -m pytest -q
Remove-Item Env:TEST_DATABASE_URL
```

Тесты пересоздают семь таблиц в указанной тестовой базе. Имена PostgreSQL-баз без окончания `_test` отклоняются до подключения. В выполненном прогоне PostgreSQL 17.12 участвовал вместе с SQLite и memory: всего 41 тест без падений и ошибок. Фактические результаты находятся в ../../docs/verification.

## PostgreSQL для демонстрационного API

При наличии Docker Compose:

```powershell
docker compose up --build
```

Открыть тот же адрес `http://127.0.0.1:8000/docs`. БД этой конфигурации сохраняется в именованном томе; повторный запуск не удаляет выпуски. Эта Compose-конфигурация подготовлена, но в рабочем окружении не запускалась. Сам API был проверен на настоящем PostgreSQL без Docker.

Можно также задать DATABASE_URL на существующую учебную PostgreSQL-базу и выполнить `python -m publisher.seed`, затем запустить Uvicorn теми же командами. Не использовать для демонстрации базу с нужными существующими таблицами: create_all не выполняет миграции.

## Файлы

- publisher/api.py — HTTP и точка сборки зависимостей.
- publisher/service.py — прикладной сценарий.
- publisher/domain.py — правила выпуска и объекты результата.
- publisher/policies.py — проверка полномочий.
- publisher/ports.py — узкие интерфейсы.
- publisher/events.py — OutboxWriter.
- publisher/repositories.py, publisher/uow.py — SQL и транзакция.
- publisher/db.py, schema.sql — ORM-модель и PostgreSQL DDL.
- publisher/seed.py — идемпотентная подготовка демоданных.
- tests/ — проверки API и общий контракт адаптеров.

Версии всех проверенных зависимостей зафиксированы в requirements.lock.txt. Виртуальная среда, исполняемые файлы PostgreSQL и демонстрационная БД в архив не включаются.
