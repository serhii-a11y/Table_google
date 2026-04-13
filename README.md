# 📊 Web Monitoring Agent — GitHub Actions + Google Sheets (OAuth2)

Агент ежедневно читает Google Таблицу через OAuth2, сравнивает данные
с предыдущим снапшотом и публикует HTML-отчёт в GitHub Actions Artifacts.

---

## 🗂 Структура

```
├── .github/workflows/monitor.yml  # расписание GitHub Actions
├── agent.py                        # точка входа
├── scraper.py                      # чтение Google Sheets
├── setup_auth.py                   # одноразовая авторизация (локально)
├── storage.py / comparator.py / reporter.py
├── config.yaml
└── requirements.txt
```

---

## 🚀 Настройка (один раз)

### Шаг 1 — Google Cloud Console

1. [console.cloud.google.com](https://console.cloud.google.com) → создайте проект
2. **APIs & Services → Enable APIs → Google Sheets API → Enable**
3. **Credentials → Create Credentials → OAuth client ID**
   - Application type: **Desktop app**
4. Скачайте JSON → переименуйте в `client_secret.json`
5. **OAuth consent screen** → добавьте свой email в **Test users**

### Шаг 2 — Авторизация локально (один раз)

```bash
pip install -r requirements.txt
python setup_auth.py
```

Откроется браузер → войдите в Google → скрипт выведет строку:

```
==============================
📋 Добавьте в GitHub Secret OAUTH_TOKEN:
==============================
eyJhY2Nlc3NfdG9rZW4iOiAi...  ← скопируйте всё
```

### Шаг 3 — Секреты в GitHub

**Settings → Secrets and variables → Actions → New repository secret:**

| Secret | Значение |
|---|---|
| `OAUTH_TOKEN` | строка из `setup_auth.py` (base64) |
| `SPREADSHEET_ID` | ID таблицы из URL |

### Шаг 4 — config.yaml

```yaml
google_sheets:
  sheets:
    - name: "Sheet1"   # точное название вкладки

scraping:
  row_key_column: "ID"  # колонка-ключ для сравнения строк
```

Закоммитьте все файлы в репозиторий (**без** `client_secret.json` и `data/token.json`).

---

## ▶️ Запуск

**Автоматически** — каждый день в 08:00 UTC (задаётся в `monitor.yml`).

**Вручную** — **Actions → Sheet Monitor → Run workflow** → выберите команду:
- `run` — собрать + сравнить
- `scrape` — только снапшот
- `compare` — только сравнение
- `report` — только отчёт

**Отчёт** → **Actions → последний запуск → Artifacts → monitor-report-N** → скачать ZIP.

---

## 🔄 Обновление токена

OAuth2 токены истекают примерно через 6 месяцев. Если агент перестал работать:

```bash
python setup_auth.py   # повторный вход в браузере
```

Скопируйте новую строку и обновите секрет `OAUTH_TOKEN` в GitHub.

---

## 🖥 Локальный запуск

```bash
python agent.py scrape   # первый снапшот (откроет браузер если нет токена)
python agent.py run      # второй снапшот + сравнение
python agent.py report   # открыть data/report.html
```
