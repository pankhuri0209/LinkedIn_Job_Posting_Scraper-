"""Standalone script to validate LinkedIn login automation."""
from __future__ import annotations

import os
import sys
import time

from dotenv import load_dotenv

from src.scraper import LinkedInScraper


load_dotenv()


def test_login() -> bool:
    print("=" * 60)
    print("LinkedIn Login Test")
    print("=" * 60)

    email = os.getenv("LINKEDIN_EMAIL")
    password = os.getenv("LINKEDIN_PASSWORD")

    if not email or not password:
        print("❌ LINKEDIN_EMAIL / LINKEDIN_PASSWORD missing from .env")
        return False

    print(f"📧 Email: {email}")
    print(f"🔑 Password length: {len(password)} characters")

    try:
        scraper = LinkedInScraper()
    except Exception as exc:
        print(f"❌ Unable to initialize scraper: {exc}")
        return False

    try:
        success = scraper.login(email, password)
        if success:
            print("\n" + "=" * 60)
            print("✅ LOGIN TEST PASSED")
            print("=" * 60)
            print("Keeping browser open for 10 seconds...")
            time.sleep(10)
            return True
        print("\n" + "=" * 60)
        print("❌ LOGIN TEST FAILED")
        print("=" * 60)
        print("Check credentials, LinkedIn verification, or network restrictions.")
        return False
    except Exception as exc:
        print(f"❌ Exception during login: {exc}")
        return False
    finally:
        input("\nPress ENTER to close browser...")
        scraper.shutdown()


def main() -> int:
    success = test_login()
    return 0 if success else 1


if __name__ == "__main__":
    os.makedirs("logs", exist_ok=True)
    raise SystemExit(main())
