"""End-to-end browser QA for the redesigned app.

Runs with Chrome for Testing (portable, already installed by scripts/qa_setup.sh)
and exercises registration, task CRUD/filters/search, timer lifecycle, automatic
breaks, password recovery, settings, deletion and responsive layouts.
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import ElementClickInterceptedException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE = "http://127.0.0.1:5173"
CHROME = os.environ.get(
    "CHROME_BINARY",
    "/tmp/chrome-testing/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing",
)
DRIVER = os.environ.get(
    "CHROMEDRIVER", "/tmp/chrome-testing/chromedriver-mac-arm64/chromedriver"
)
OUT = Path("artifacts/screenshots")
OUT.mkdir(parents=True, exist_ok=True)
STAMP = str(int(time.time()))
EMAIL = f"e2e.{STAMP}@example.com"
PASSWORD = "FocusPass123"
RESET_PASSWORD = "FocusPass456"
FINAL_PASSWORD = "FocusPass789"
NAME = "Анна Тестова"

results: list[tuple[str, bool, str]] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    results.append((name, bool(condition), detail))
    print(("PASS" if condition else "FAIL"), name, detail)


def make_driver() -> webdriver.Chrome:
    options = Options()
    options.binary_location = CHROME
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--hide-scrollbars")
    options.add_argument("--window-size=1440,1000")
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    return webdriver.Chrome(service=Service(DRIVER), options=options)


driver = make_driver()
wait = WebDriverWait(driver, 15)


def go(path: str) -> None:
    driver.get(BASE + path)
    wait.until(EC.presence_of_element_located((By.ID, "root")))


def find(selector: str):
    return wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))


def safe_click(element) -> None:
    driver.execute_script("arguments[0].scrollIntoView({block:'center'})", element)
    try:
        element.click()
    except ElementClickInterceptedException:
        print(
            "INFO intercepted click:",
            element.get_attribute("outerHTML")[:260],
            driver.execute_script("return [scrollX, scrollY, innerWidth, innerHeight]"),
        )
        driver.execute_script("arguments[0].click()", element)


def click(selector: str):
    element = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
    safe_click(element)
    return element


def click_text(text: str, tag: str = "button") -> None:
    element = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, f"//{tag}[normalize-space(.)='{text}' or contains(., '{text}')]")
        )
    )
    safe_click(element)


def fill(selector: str, value: str) -> None:
    element = find(selector)
    element.clear()
    element.send_keys(value)


def set_date(selector: str, value: str) -> None:
    element = find(selector)
    driver.execute_script(
        """
        const el = arguments[0];
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
        setter.call(el, arguments[1]);
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        value,
    )


def shot(name: str, full: bool = False) -> None:
    if full:
        metrics = driver.execute_cdp_cmd("Page.getLayoutMetrics", {})
        width = driver.execute_script("return innerWidth")
        height = min(4000, metrics["cssContentSize"]["height"])
        png = driver.execute_cdp_cmd(
            "Page.captureScreenshot",
            {
                "format": "png",
                "captureBeyondViewport": True,
                "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": 1},
            },
        )
        (OUT / f"{name}.png").write_bytes(base64.b64decode(png["data"]))
    else:
        driver.save_screenshot(str(OUT / f"{name}.png"))


def body_text() -> str:
    return driver.find_element(By.TAG_NAME, "body").text


def wait_text(text: str, timeout: int = 15) -> None:
    WebDriverWait(driver, timeout).until(lambda d: text in d.find_element(By.TAG_NAME, "body").text)


def set_viewport(width: int, height: int = 900, mobile: bool | None = None) -> None:
    driver.execute_cdp_cmd(
        "Emulation.setDeviceMetricsOverride",
        {
            "width": width,
            "height": height,
            "deviceScaleFactor": 1,
            "mobile": width < 600 if mobile is None else mobile,
            "screenWidth": width,
            "screenHeight": height,
        },
    )


def overflow() -> dict:
    return driver.execute_script(
        "return {iw: innerWidth, sw: document.documentElement.scrollWidth, "
        "sh: document.documentElement.scrollHeight}"
    )


try:
    # ---------------------------------------------------------------- register
    go("/register")
    fill('[data-testid="register-name"]', "Анна")
    fill('[data-testid="register-email"]', EMAIL)
    fill('[data-testid="register-password"]', PASSWORD)
    fill('[data-testid="register-confirm"]', PASSWORD)
    shot("e2e-01-register")
    click('[data-testid="register-submit"]')
    wait.until(EC.url_matches(r"/$"))
    wait_text("Мои задачи")
    check("register + auto-login", True, EMAIL)

    # ------------------------------------------------------------- create task
    click('[data-testid="task-add"]')
    fill('[data-testid="task-title-input"]', "  Подготовить   доклад  ")
    set_date('[data-testid="task-due-input"]', "2026-11-22")
    shot("e2e-02-task-modal")
    click('[data-testid="task-save"]')
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="task-title-input"]')))
    wait_text("Подготовить доклад")
    check(
        "create task normalizes title and due date",
        "Подготовить доклад" in body_text() and "До 22 ноября" in body_text(),
    )
    check("new task auto-selected for focus", "Выбрана для фокуса" in body_text())

    # --------------------------------------------------------------- edit task
    click('[data-testid="task-edit"]')
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="task-title-input"]')))
    fill('[data-testid="task-title-input"]', "Подготовить доклад к созвону")
    click('[data-testid="task-save"]')
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="task-title-input"]')))
    wait_text("Подготовить доклад к созвону")
    check("edit task", "Подготовить доклад к созвону" in body_text())

    # ----------------------------------------------------------- complete task
    click('[data-testid="task-toggle"]')
    wait_text("1 задача")
    check("complete task updates stats", "1 задача" in body_text())
    check("completed row has is-done class", "is-done" in driver.find_element(By.CSS_SELECTOR, '[data-testid="task-row"]').get_attribute("class"))

    # --------------------------------------------------------------- filters
    click_text("Готово")
    time.sleep(0.4)
    check("completed filter shows task", "Подготовить доклад к созвону" in body_text())
    click_text("В работе")
    time.sleep(0.5)
    check("active filter empty state", "Всё сделано" in body_text())
    click_text("Все")
    time.sleep(0.5)

    # ---------------------------------------------------------------- search
    fill('[data-testid="task-search"]', "доклад")
    time.sleep(0.7)
    check("search finds task", "Подготовить доклад к созвону" in body_text())
    fill('[data-testid="task-search"]', "несуществующее")
    time.sleep(0.7)
    check("search empty state", "Ничего не найдено" in body_text())
    click('.task-search__clear')
    time.sleep(0.6)

    # ------------------------------------------------------------ delete task
    click('[data-testid="task-delete"]')
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".modal")))
    shot("e2e-03-delete-confirm")
    click('[data-testid="confirm-submit"]')
    time.sleep(1)
    check("delete task", "Пока ни одной задачи" in body_text())

    # ------------------------------------------------------------- timer flow
    click('[data-testid="task-add"]')
    fill('[data-testid="task-title-input"]', "Написать конспект")
    click('[data-testid="task-save"]')
    wait.until(EC.invisibility_of_element_located((By.CSS_SELECTOR, '[data-testid="task-title-input"]')))
    time.sleep(0.6)
    click('[data-testid="timer-start"]')
    time.sleep(2.2)
    timer_text = find('[data-testid="timer-value"]').text
    check("timer starts and counts down", timer_text != "25:00", timer_text)
    click('[data-testid="timer-pause"]')
    wait_text("Продолжить")
    check("timer pauses", "Продолжить" in body_text())
    click('[data-testid="timer-resume"]')
    time.sleep(1)
    click('button[aria-label="Завершить сессию"]')
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".modal")))
    click('[data-testid="confirm-submit"]')
    wait_text("Начать фокус")
    check("timer cancel leaves idle state", "Начать фокус" in body_text())

    # ------------------------------------- automatic break via real 5s session
    session = driver.execute_async_script(
        """
        const done = arguments[arguments.length - 1];
        (async () => {
          const token = localStorage.getItem('focus.token');
          const headers = {Authorization: `Bearer ${token}`, 'Content-Type': 'application/json'};
          const tasks = await fetch('/api/tasks?status=active', {headers}).then(r => r.json());
          const response = await fetch('/api/sessions/start', {
            method: 'POST', headers,
            body: JSON.stringify({mode: 'focus', task_id: tasks[0]?.id ?? null, planned_seconds: 5}),
          });
          done({status: response.status, body: await response.json()});
        })().catch(error => done({error: String(error)}));
        """
    )
    check("short focus session created", session.get("status") == 201, str(session)[:120])
    WebDriverWait(driver, 15).until(
        lambda d: "Перерыв запущен автоматически" in d.find_element(By.TAG_NAME, "body").text
    )
    break_state = driver.find_element(By.CSS_SELECTOR, ".focus-panel").get_attribute("class")
    check("focus auto-starts break", "focus-panel--break" in break_state)
    check("break timer shows 05:00", "05:00" in body_text())
    shot("e2e-04-auto-break")
    click('button[aria-label="Завершить сессию"]')
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".modal")))
    click('[data-testid="confirm-submit"]')
    wait_text("Начать фокус")

    go("/stats")
    wait.until(EC.presence_of_element_located((By.TAG_NAME, "h1")))
    time.sleep(0.8)
    check("completed focus counted in stats", "1 сессия" in body_text(), "stats page")
    shot("e2e-05-stats")

    # ----------------------------------------------------------- logout/login
    click(".user-button")
    click_text("Выйти")
    wait.until(EC.url_contains("/login"))
    fill('[data-testid="login-email"]', EMAIL)
    fill('[data-testid="login-password"]', "WrongPassword1")
    click('[data-testid="login-submit"]')
    wait_text("Не удалось войти")
    check("wrong password shows inline error", "Неверный email или пароль" in body_text())
    shot("e2e-06-login-error")
    fill('[data-testid="login-password"]', PASSWORD)
    click('[data-testid="login-submit"]')
    wait.until(EC.url_matches(r"/$"))
    check("login after error", "Мои задачи" in body_text())

    # -------------------------------------------------------- password reset
    click(".user-button")
    click_text("Выйти")
    wait.until(EC.url_contains("/login"))
    go("/forgot")
    fill('[data-testid="forgot-email"]', EMAIL)
    click('[data-testid="forgot-submit"]')
    wait_text("Проверьте почту")
    debug_link = find(".dev-link").get_attribute("href")
    check("forgot password produces dev link", "token=" in debug_link)
    driver.get(debug_link.replace("http://localhost:5173", BASE))
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, '[data-testid="reset-password"]')))
    fill('[data-testid="reset-password"]', RESET_PASSWORD)
    fill('[data-testid="reset-confirm"]', RESET_PASSWORD)
    click('[data-testid="reset-submit"]')
    wait_text("Пароль обновлён")
    check("password reset success screen", True)
    click_text("Войти", "a")
    wait.until(EC.url_contains("/login"))
    fill('[data-testid="login-email"]', EMAIL)
    fill('[data-testid="login-password"]', RESET_PASSWORD)
    click('[data-testid="login-submit"]')
    wait.until(EC.url_matches(r"/$"))
    check("login with reset password", "Мои задачи" in body_text())

    # -------------------------------------------------------------- settings
    go("/settings")
    fill('[data-testid="settings-name"]', NAME)
    click('[data-testid="settings-save-name"]')
    wait_text("Профиль обновлён")
    check(
        "profile name updated",
        NAME in driver.find_element(By.CSS_SELECTOR, ".profile-line").text,
        driver.find_element(By.CSS_SELECTOR, ".profile-line").text,
    )
    fill("#current-password", RESET_PASSWORD)
    fill('[data-testid="settings-new-password"]', FINAL_PASSWORD)
    fill("#confirm-password", FINAL_PASSWORD)
    click('[data-testid="settings-save-password"]')
    wait_text("Пароль обновлён")
    check("password changed from settings", True)

    # ------------------------------------------------------------ responsive
    for width, height in ((1440, 1000), (1024, 900), (768, 900), (390, 844)):
        set_viewport(width, height)
        for path in ("/", "/stats", "/settings"):
            go(path)
            time.sleep(0.7)
            info = overflow()
            check(
                f"no horizontal overflow {width}px {path}",
                info["sw"] <= info["iw"] + 1,
                f"inner={info['iw']} scroll={info['sw']}",
            )
        if width in (768, 390):
            go("/")
            time.sleep(0.8)
            shot(f"e2e-07-dashboard-{width}", full=True)
            go("/stats")
            time.sleep(0.8)
            shot(f"e2e-08-stats-{width}", full=True)
            go("/login")
            time.sleep(0.5)
            shot(f"e2e-09-login-{width}", full=True)

    # ---------------------------------------------------------- mobile nav
    set_viewport(390, 844)
    go("/")
    time.sleep(0.7)
    check(
        "mobile bottom nav visible",
        driver.find_element(By.CSS_SELECTOR, ".mobile-nav").is_displayed(),
    )
    check(
        "desktop nav hidden on mobile",
        not driver.find_element(By.CSS_SELECTOR, ".app-nav").is_displayed(),
    )

    # --------------------------------------------------------- console logs
    set_viewport(1440, 1000)
    go("/")
    time.sleep(0.8)
    logs = driver.get_log("browser")
    severe = [
        entry
        for entry in logs
        if entry["level"] == "SEVERE"
        and "status of 401" not in entry["message"]
        and "favicon" not in entry["message"].lower()
    ]
    check("no severe console errors", not severe, json.dumps(severe[:3], ensure_ascii=False))

    # ---------------------------------------------------------- delete account
    go("/settings")
    click_text("Удалить аккаунт")
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".modal")))
    fill("#delete-password", FINAL_PASSWORD)
    shot("e2e-10-delete-account")
    click('[data-testid="confirm-submit"]')
    wait.until(EC.url_contains("/login"))
    check("account deletion signs out", True)
    go("/login")
    fill('[data-testid="login-email"]', EMAIL)
    fill('[data-testid="login-password"]', FINAL_PASSWORD)
    click('[data-testid="login-submit"]')
    wait_text("Не удалось войти")
    check("deleted account cannot log in", "Неверный email или пароль" in body_text())

except Exception as exc:  # noqa: BLE001 - QA harness must report the real failure
    import traceback

    traceback.print_exc()
    check("E2E run completed without exceptions", False, repr(exc))

finally:
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"\n=== E2E RESULT: {passed}/{total} checks passed ===")
    failures = [item for item in results if not item[1]]
    if failures:
        print("FAILURES:")
        for name, _, detail in failures:
            print("-", name, detail)
    driver.quit()
    if failures:
        raise SystemExit(1)
