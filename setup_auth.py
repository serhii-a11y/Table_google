"""
setup_auth.py — Запустить ОДИН РАЗ локально перед использованием на GitHub Actions.

Что делает:
  1. Открывает браузер для входа в Google
  2. Сохраняет токен в data/token.json
  3. Выводит base64-строку для добавления в GitHub Secret OAUTH_TOKEN

Запуск:
    python setup_auth.py
"""

import base64
import json
from pathlib import Path


def main():
    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.oauth2.credentials import Credentials
    except ImportError:
        print("Сначала установите зависимости: pip install -r requirements.txt")
        return

    SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    secret_file = "client_secret.json"
    token_path = Path("data/token.json")
    token_path.parent.mkdir(parents=True, exist_ok=True)

    if not Path(secret_file).exists():
        print(f"❌ Файл '{secret_file}' не найден.")
        print("   Скачайте его из Google Cloud Console:")
        print("   APIs & Services → Credentials → OAuth 2.0 Client IDs → Download JSON")
        return

    print("🌐 Открываю браузер для входа в Google...")
    flow = InstalledAppFlow.from_client_secrets_file(secret_file, SCOPES)
    creds = flow.run_local_server(port=0)

    # Save locally
    token_path.write_text(creds.to_json())
    print(f"✅ Токен сохранён локально: {token_path}")

    # Print base64 for GitHub Secret
    b64 = base64.b64encode(creds.to_json().encode()).decode()
    print("\n" + "="*60)
    print("📋 Добавьте это значение в GitHub Secret OAUTH_TOKEN:")
    print("="*60)
    print(b64)
    print("="*60)
    print("\nГде добавить:")
    print("  GitHub репозиторий → Settings → Secrets and variables")
    print("  → Actions → New repository secret")
    print("  Name:  OAUTH_TOKEN")
    print("  Value: (вставьте строку выше)")


if __name__ == "__main__":
    main()
