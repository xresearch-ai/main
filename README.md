## Команда
- Мизюлин Егор [@egormzln](https://t.me/egormzln)
- Косинов Михаил [@bruhhgg](https://t.me/bruhhgg)
- Паншин Сергей [@Serp04](https://t.me/bruhhgg)

## Тема
196. Поиск новых лекарственных мишеней и перепрофилирование существующих препаратов

## Куратор 
Герасимова Мария [@mariya_math](https://t.me/mariya_math)

## План
### Чекпоинт 1. Старт и планирование	
- Знакомство с командой
- Выбор темы проекта
- Обсуждение целей проекта и примерного функционала будущего приложения

### Чекпоинт 2. Данные и EDA
- Выбор датасета (Open Targets Platform, ChEMBL, ClinicalTrials.gov)
- Подготовить Jupyter notebook с разведочным анализом

### Чекпойнт 3. Первые ML-модели
- Выбор первой линейной модели
- Обучение линейной модели
- Валидация
- Выбор метрики оценки качества

### Чекпойнт 4. ML-сервис
- Реализация MVP на FastApi
- Тестирование работоспособности сервиса

### Чекпойнт 5. Улучшение ML-модели
- Поиск точек роста метрик
- Собрать дополнительные данные (при необходимости)
- Обучение нелинейных моделей

### Чекпойнт 6. Нейронные сети
- Выбор архитектуры модели
- Собрать дополнительные данные (при необходимости)
- Сравнить полученные результаты с ML подходами и сформулировать выводы

#### Чекпойнт 7. Финальные доработки
- Настраиваем воспроизводимость экспериментов, сохраняем лучшую модель, сохраняем артефакты и анализируем ошибки и устойчивость модели
- Презентация

### Cервис

#### Установка и окружение

Установите `uv` и Docker с Compose. Из корня репозитория подготовьте Python 3.12 и окружение.

```bash
uv python install 3.12
uv sync --locked
cp .env.example .env
uv run --locked python -c 'import secrets; print(secrets.token_hex(32))'
uv run --locked python -c 'import secrets; print(secrets.token_hex(32))'
```

Заполните `POSTGRES_PASSWORD` и `JWT_SECRET` в `.env` двумя разными сгенерированными значениями.
Обе переменные обязательны, JWT-секрет должен содержать минимум 32 байта. По умолчанию API
доступен на порту 8000, PostgreSQL на 55432. Можно передать настройки через окружение без `.env`.

#### Данные и модель

Для каталога, обучения и предсказаний нужны три файла в `data/dataset/`.

- `compounds.parquet`
- `proteins.parquet`
- `compound_protein.parquet`

Если готовых данных нет, установите исследовательские зависимости (`uv sync --locked --group research`),
откройте [01-data.ipynb](notebooks/01-data.ipynb) с рабочим каталогом `notebooks/`
и выполните ячейки по порядку.

Из корня репозитория один раз экспортируйте модель, если готовой совместимой модели нет.

```bash
uv run --locked python -m scripts.train_model
```

#### Запуск сервиса

```bash
docker compose up -d --build --wait
docker compose exec app alembic upgrade head
docker compose exec app alembic check
docker compose exec app python -m scripts.create_user --username admin
curl -i http://127.0.0.1:8000/health
```

Swagger UI: <http://127.0.0.1:8000/docs>

#### Примеры запросов

```bash
API=http://127.0.0.1:8000

curl -sS "$API/info"
curl -sS "$API/models"
curl -i "$API/health"
curl -sS "$API/compounds?limit=5&offset=0"
curl -sS "$API/targets?limit=5&offset=0"
curl -sS "$API/compounds?q=CHEMBL100"
curl -sS "$API/targets?q=ENSG00000000419"
```

Возьмите ID из `items` соответствующих каталогов. Молекула и мишень могут образовывать пару,
которая отсутствует в обучающем датасете. Например, для подготовленного датасета
с указанными выше ID выполните следующие запросы.

```bash
curl -sS "$API/forward" -H 'Content-Type: application/json' \
  -d '{"compound_id":"CHEMBL100","target_id":"ENSG00000000419"}'
curl -sS "$API/history?compound_id=CHEMBL100&target_id=ENSG00000000419&model_version=logreg-v1&limit=5&offset=0"
curl -sS "$API/history?predicted_label=1&date_from=2026-01-01T00:00:00Z"
curl -sS "$API/stats"
curl -sS "$API/stats?endpoint=/forward&method=POST"
```

`/forward` возвращает UUID, ID пары, версию модели, score, класс, threshold и время UTC.
История сортируется от новых записей к старым, при одинаковом времени по убыванию UUID.
Все переданные фильтры применяются одновременно, `total` показывает количество совпадений до пагинации.

Для входа и защищённых запросов введите пароль созданного пользователя. Следующий пример
передаёт его в JSON через stdin и сохраняет JWT в переменной оболочки.

```bash
TOKEN=$(uv run --locked python -c 'import getpass,json; print(json.dumps({"username":"admin","password":getpass.getpass("Password: ")}))' \
  | curl -fsS "$API/auth/token" -H 'Content-Type: application/json' --data-binary @- \
  | uv run --locked python -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
curl -sS "$API/auth/me" -H "Authorization: Bearer $TOKEN"
```

**Внимание.** `DELETE /history` удаляет всю историю предсказаний. Требуется JWT активного
пользователя. Статистика запросов сохраняется.

```bash
curl -sS -X DELETE "$API/history" -H "Authorization: Bearer $TOKEN"
unset TOKEN
```

### Статистика

Пример ответа на `GET /stats`.

```json
{
  "total_requests": 4,
  "successful_requests": 2,
  "failed_requests": 2,
  "latency_ms": {
    "mean": 25.0,
    "p50": 25.0,
    "p90": 37.0,
    "p95": 38.5,
    "p99": 39.7
  }
}
```

#### Запуск тестов

```bash
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
uv run --locked alembic heads
```
