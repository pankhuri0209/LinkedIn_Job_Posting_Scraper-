"""Utility to inspect LinkedIn login page fields for debugging."""
from __future__ import annotations

import time

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By


def debug_login_page() -> None:
    print("🔍 Launching browser to inspect LinkedIn login page...")
    driver = uc.Chrome()
    try:
        driver.get("https://www.linkedin.com/login")
        time.sleep(5)

        print(f"\n📄 Page Title: {driver.title}")
        print(f"📍 URL: {driver.current_url}")

        print("\n🔍 Input fields detected:")
        inputs = driver.find_elements(By.TAG_NAME, "input")
        for idx, element in enumerate(inputs, start=1):
            print(f"Input {idx} -> id={element.get_attribute('id')} name={element.get_attribute('name')} type={element.get_attribute('type')}")

        print("\n🔍 Buttons detected:")
        buttons = driver.find_elements(By.TAG_NAME, "button")
        for idx, element in enumerate(buttons, start=1):
            text = element.text.replace("\n", " ")
            print(f"Button {idx} -> id={element.get_attribute('id')} type={element.get_attribute('type')} class={element.get_attribute('class')} text='{text}'")

        input("\nPress ENTER to close browser after inspection...")
    finally:
        driver.quit()


if __name__ == "__main__":
    debug_login_page()
