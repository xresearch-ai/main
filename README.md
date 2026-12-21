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

### Запуск проекта

```bash
docker compose up -d
```

### Данные и модель

Для предсказаний нужны `data/dataset/` и `artifacts/models/logreg-v1/`.
Эти каталоги не входят в Git. Если нет готовых данных, установите зависимости
командой `uv sync --locked --group research` и выполните [01-data.ipynb](notebooks/01-data.ipynb) из каталога `notebooks/`. В `data/dataset/` появятся `compounds.parquet`, `proteins.parquet` и `compound_protein.parquet`. Если нет готовой модели, один раз выполните `uv run --locked python -m scripts.train_model` из корня. При старте сервис модель не создается. Для авторизации, статистики и `/info` модель не нужна.

### Примеры запросов

```bash
API=http://127.0.0.1:8000

curl -sS "$API/info"
curl -i "$API/health"
curl -sS "$API/stats"
curl -sS "$API/stats?endpoint=/auth/me"
curl -sS "$API/stats?method=POST"
curl -sS "$API/stats?endpoint=/history&method=DELETE"
```

### Статистика

Пример ответа на `GET /stats`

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

### Запуск тестов

```bash
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy
uv run --locked pytest
```
