"""
scraper.py — Google Sheets reader via OAuth2.

How it works:
  1. Local first run:  python setup_auth.py  → opens browser → saves encrypted token
  2. GitHub Actions:   token loaded from OAUTH_TOKEN secret (base64-encoded)
"""

import os
import re
import base64
import json
from datetime import datetime
from pathlib import Path

import yaml


def _load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _parse_spreadsheet_id(value: str) -> str:
    match = re.search(r"/spreadsheets/d/([a-zA-Z0-9_-]+)", value)
    return match.group(1) if match else value.strip()


def _get_sheets_service(client_secret_file: str, token_cache: str):
    """
    Authenticate via OAuth2.
    In GitHub Actions: token is injected from OAUTH_TOKEN env var (base64).
    Locally: browser login on first run, token cached to file.
    """
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except ImportError:
        raise ImportError(
            "Установите зависимости:\n"
            "pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client"
        )

    SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    token_path = Path(token_cache)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    creds = None

    # ── GitHub Actions: load token from env var (base64-encoded JSON) ──
    env_token = os.environ.get("OAUTH_TOKEN")
    if env_token:
        print("  → Токен загружен из переменной окружения OAUTH_TOKEN")
        token_json = base64.b64decode(env_token).decode("utf-8")
        creds = Credentials.from_authorized_user_info(json.loads(token_json), SCOPES)

    # ── Local: load cached token from file ─────────────────────────────
    elif token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        print(f"  → Токен загружен из {token_path}")

    # ── Refresh if expired ─────────────────────────────────────────────
    if creds and creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request
        creds.refresh(Request())
        print("  ✓ Токен обновлён автоматически")
        # Save refreshed token back to file (local) or print new base64 (CI)
        if env_token:
            new_b64 = base64.b64encode(creds.to_json().encode()).decode()
            print(f"\n  ⚠  Токен обновлён — замените секрет OAUTH_TOKEN в GitHub на:\n  {new_b64}\n")
        else:
            token_path.write_text(creds.to_json())

    # ── First run: browser login ───────────────────────────────────────
    elif not creds or not creds.valid:
        if env_token:
            raise RuntimeError(
                "Токен из OAUTH_TOKEN недействителен. "
                "Запустите python setup_auth.py локально и обновите секрет."
            )
        from google_auth_oauthlib.flow import InstalledAppFlow
        print("  → Открываю браузер для входа в Google...")
        flow = InstalledAppFlow.from_client_secrets_file(client_secret_file, SCOPES)
        creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())
        print(f"  ✓ Токен сохранён: {token_path}")

        # Print base64 so user can add it as GitHub secret right away
        b64 = base64.b64encode(creds.to_json().encode()).decode()
        print(f"\n  📋 Скопируйте это значение в GitHub Secret OAUTH_TOKEN:\n  {b64}\n")

    from googleapiclient.discovery import build
    return build("sheets", "v4", credentials=creds)


def _values_to_dicts(values: list) -> list:
    if not values or len(values) < 2:
        return []
    headers = [str(h).strip() for h in values[0]]
    rows = []
    for row in values[1:]:
        padded = list(row) + [""] * (len(headers) - len(row))
        rows.append(dict(zip(headers, padded)))
    return rows


# ─────────────────────────────────────────────────────────────

class WebScraper:
    def __init__(self, config_path: str = "config.yaml", headless: bool = True):
        self.cfg = _load_config(config_path)
        self.service = None

    def close(self):
        pass

    def run(self) -> dict:
        gs = self.cfg["google_sheets"]
        raw_id = os.environ.get("SPREADSHEET_ID") or gs.get("spreadsheet_id", "")
        spreadsheet_id = _parse_spreadsheet_id(raw_id)

        self.service = _get_sheets_service(
            client_secret_file=gs.get("client_secret_file", "client_secret.json"),
            token_cache=gs.get("token_cache", "data/token.json"),
        )

        key_col = self.cfg.get("scraping", {}).get("row_key_column")
        all_rows = []

        for sheet in gs.get("sheets", []):
            tab_name = sheet["name"]
            print(f"  → Читаю вкладку: '{tab_name}'")

            result = (
                self.service.spreadsheets()
                .values()
                .get(spreadsheetId=spreadsheet_id, range=tab_name)
                .execute()
            )
            rows = _values_to_dicts(result.get("values", []))

            include = sheet.get("include_columns")
            exclude = set(sheet.get("exclude_columns", []))

            for i, row in enumerate(rows):
                record = {"_table": tab_name}
                for k, v in row.items():
                    if include and k not in include:
                        continue
                    if k in exclude:
                        continue
                    record[k] = v

                if key_col and key_col in record:
                    record["_key"] = f"{tab_name}::{record[key_col]}"
                else:
                    record["_key"] = f"{tab_name}::{i}"

                all_rows.append(record)

            print(f"  ✓ '{tab_name}': {len(rows)} строк")

        return {
            "scraped_at": datetime.now().isoformat(),
            "site": gs.get("title", "Google Sheets"),
            "url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}",
            "rows": all_rows,
        }
