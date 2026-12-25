# Анализатор журналов событий
CLI-приложение для построчного анализа логов (`timestamp | level | source | eventCode | message`, ISO 8601 UTC).

## Установка терминале
pip install -r requirements.txt

## Примеры запуска
1. Сводка в JSON c топом из 5 ошибок):
   python app.py --input logs_events_sample.log --top 5 --format json --output report.json
2. Фильтр по датам `[from, to)`, уровню и источнику:
   python app.py --input logs_events_sample.log --from 2026-09-01T00:00:00Z --to 2026-09-10T00:00:00Z --level ERROR --source payment-worker --top 3
3. Сохранение в CSV:
   python app.py --input logs_events_sample.log --format csv --output report.csv

## Тесты и HTML-отчёт
pytest --cov=app --cov-report=html:reports/cov --html=reports/tests.html --self-contained-html
- Отчёт по тестам: `reports/tests.html`
- Отчёт по покрытию строк: `reports/cov/index.html`