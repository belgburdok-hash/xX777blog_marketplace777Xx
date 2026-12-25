# Блог маркетплейса

Django + DRF, PostgreSQL 17 с pgvector, RabbitMQ, Celery, Mailpit и локальный Ollama.
Это API для фронтенда. Веб-интерфейсы для проверки — Swagger, Django Admin и Mailpit.

## Запуск для ревью

Нужны Docker Desktop с Linux-контейнерами и свободные порты 5432, 8000, 8025.
Работай из корня ветки dev. На новой машине скопируй шаблон один раз.

```powershell
Copy-Item .env.example .env
py -c "import secrets; print(secrets.token_hex(32))"
```

Заполни POSTGRES_PASSWORD, SECRET_KEY и RABBIT_PASSWORD разными случайными
значениями (вызови генератор трижды или воспользуйся менеджером паролей).
Для RabbitMQ используй hex без специальных символов URL.
Если том БД уже существует, оставь его прежний пароль. Изменение .env само
по себе не меняет пароль в существующей базе. Не публикуй .env.

```powershell
docker compose --profile ai up -d --build --wait
docker compose --profile ai ps -a
docker compose exec web python manage.py createsuperuser
```

На первом старте скачиваются образы и модели. Успешный статус models — Exited (0).
Миграции и collectstatic выполняет web. Для запуска без моделей подходит
`docker compose up -d --build`. Задачи индексации ждут в очереди embeddings.
Остановка всех сервисов с сохранением томов — `docker compose --profile ai down`.

- [Swagger](http://127.0.0.1:8000/api/docs/) и [OpenAPI](http://127.0.0.1:8000/api/schema/)
- [Админка](http://127.0.0.1:8000/admin/) использует отдельную сессию
- [Mailpit](http://127.0.0.1:8025/) перехватывает локальные письма
- [Готовность и доступ к БД](http://127.0.0.1:8000/api/ready/)

## Сценарий проверки

В Swagger используй Try it out и Execute. Все адреса ниже относительно /api/.
В Postman включи cookies, начни с GET auth/csrf/ и передавай значение csrf
в X-CSRFToken для изменяющих запросов. После входа используй обновлённый csrf
из ответа. Не переключайся между localhost и 127.0.0.1 в одной сессии.

1. POST auth/register/ с JSON `{"username":"coach","email":"coach@example.org","password":"<свой длинный пароль>"}`.
   Проверь письмо в Mailpit. POST auth/login/ с username и password выдаёт HttpOnly cookie access на час.
2. POST categories/ с `{"name":"Тренировки"}`. Запомни id из ответа.
3. POST articles/ как multipart/form-data. Передай title, body, category_id,
   image (JPEG, PNG или WebP до 5 МБ), is_published=false. Автор определяется по JWT.
   Body — текст, допускается Markdown с таблицами и ссылками на иллюстрации.
   Безопасный рендеринг и подсветка совпадений выполняются на клиенте.
4. GET articles/mine/ включает свои черновики. Проверь в приватном окне,
   что GET articles/{id}/ для черновика даёт 404.
5. PATCH articles/{id}/ с `{"is_published":true}`. PUT требует все обязательные поля и обложку.
   GET articles/?category_id=1&search=жим&page_number=1&page_size=5
   фильтрует опубликованные материалы. Подставь настоящий ID категории.
   По умолчанию 10 строк, предел 50. Старый параметр page поддерживается.
   preview содержит первые 180 символов. previous_id и next_id ведут к соседям
   общей ленты по времени создания. GET categories/ возвращает все категории.
6. Дождись обработки статьи (docker compose --profile ai logs indexer).
   POST ask/ с `{"question":"Что сказано о жиме?"}` возвращает answer и sources.
   Для переиндексации старых записей — `docker compose exec web python manage.py reindex`.
7. DELETE articles/{id}/ оставляет запись с deleted_at и убирает её из выдачи,
   админки, медиа и поиска. Любой вошедший пользователь может стать автором
   и создать категорию. Изменять и удалять через API можно только свои материалы.
8. POST auth/logout/ очищает cookie. До истечения срока копия JWT остаётся
   действительной. POST auth/forgot/ принимает username и email, возвращает 202.
   POST auth/reset/ принимает uid и token из письма и новый password.
   Смена пароля делает предыдущие JWT недействительными.

## Внутреннее устройство

- src/config/env.py читает окружение через Pydantic Settings. В Compose адрес БД — db.
- blog/auth.py проверяет подпись и срок JWT в middleware. authentication.py
  передаёт пользователя в DRF и проверяет CSRF.
- urls → views и serializers → services → repositories и ORM.
- При сохранении старые фрагменты удаляются. После commit Celery получает
  id, версию и текст. Воркер проверяет версию перед записью. all-minilm
  кодирует фрагменты по 800 символов с перекрытием 160. Для вопроса pgvector
  выбирает четыре ближайших фрагмента опубликованных статей по косинусному
  расстоянию. qwen2.5:0.5b формирует ответ. Маленькие модели выбраны для CPU,
  качество на русском ограничено. Сверяй ответы с источниками.
- Обложки живут в томе media. Используются мягкое удаление в одной таблице
  и локальное хранилище вместо опциональных отдельного архива и S3.
- Настройки рассчитаны на локальное ревью. Для внешней почты замени SMTP_HOST,
  SMTP_PORT в Compose и укажи SMTP_USER, SMTP_PASSWORD, SMTP_TLS, SENDER.
  Для публикации нужны HTTPS, SECURE_COOKIES=true, ALLOWED_HOSTS, SITE_URL
  и закрытый доступ к служебным интерфейсам. При недоступности брокера после
  commit задача может не попасть в очередь. Ошибки доставки задач фиксируются в логах.

## Проверки с Python 3.14 и uv

Оставь PostgreSQL запущенным. Тесты создают отдельную тестовую БД.
Внешние вызовы моделей заменены контролируемыми ответами.

```powershell
py -m uv sync --frozen
py -m uv run pytest -q
py -m uv run python src/manage.py makemigrations --check
py -m uv run ruff check src test
py -m uv run ruff format --check src test
py -m uv run mypy src
py -m uv run pre-commit install
```

В Linux с make и uv выполни make check. GitHub Actions запускает проверки при push и PR.

## Как проследить запрос

Например, автор меняет заголовок через `PATCH /api/articles/7/`.

1. В `src/blog/middleware/jwt.py` проверяется cookie. Публичные статьи можно читать как гость. Для изменения нужна действующая учётная запись и CSRF-токен.
2. В `src/blog/views/articles.py` обработчик находит статью среди записей автора. Сериализатор в `serializers/articles.py` проверяет присланные поля.
3. В `services/articles.py` метод `ArticleService.update` открывает транзакцию. Через `repositories/articles.py` он заново читает строку с блокировкой и меняет только переданные поля.
4. После фиксации изменений можно отправлять фоновые задачи. В `tasks.py` находятся задачи Celery, в `services/ai.py` — работа с индексом и ответами по статьям.

Проверки HTTP лежат в `test/api/`, отдельные проверки логики — в `test/unit/`. Для проверки готовности приложения и подключения к БД используй `GET /api/ready/`.

### Обновление существующей базы

Первые две миграции получили понятные имена. Django узнаёт старые имена через `replaces`. При запуске web выполняется `migrate`, поэтому пересоздавать том PostgreSQL не нужно.
