"""
Wake-up script voor een Streamlit Community Cloud app.

- Opent de app in een headless Chromium browser.
- Als de app slaapt, klikt het op de wake-up knop.
- Wacht tot de app volledig geladen is (of geeft een duidelijke status).
"""

import os
import sys
import time

from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout


STREAMLIT_URL = os.environ.get(
    "STREAMLIT_URL",
    "https://marktaandeel-zv-2027-apppy-ung7v6ygeznqekwoucrms6.streamlit.app/",
)

# Selectors voor de wake-up-knop. Streamlit gebruikt verschillende teksten
# in verschillende versies. We proberen ze één voor één.
WAKE_BUTTON_SELECTORS = [
    'button:has-text("Yes, get this app back up!")',
    'button:has-text("Yes, get this app back up")',
    'button:has-text("Get this app back up")',
    'button:has-text("Wake up")',
    'button:has-text("Run app")',
    'a:has-text("Yes, get this app back up!")',
]

# Tekst die verschijnt als de app slaapt
SLEEPING_TEXTS = [
    "This app has gone to sleep",
    "Zzzz",
    "app is sleeping",
]


def log(msg: str) -> None:
    print(f"[wake_streamlit] {msg}", flush=True)


def page_is_sleeping(page) -> bool:
    """Controleer of de pagina de 'app slaapt' melding toont."""
    try:
        content = page.content()
        return any(t in content for t in SLEEPING_TEXTS)
    except Exception:
        return False


def try_click_wake_button(page) -> bool:
    """Probeer de wake-up knop te vinden en te klikken."""
    for selector in WAKE_BUTTON_SELECTORS:
        try:
            btn = page.locator(selector).first
            if btn.is_visible(timeout=1000):
                log(f"Wake-up knop gevonden: {selector}")
                btn.click(timeout=5000)
                return True
        except Exception:
            continue
    return False


def wait_for_app_loaded(page, max_seconds: int = 90) -> bool:
    """Wacht tot de app geladen is: geen wake-melding en de Streamlit UI aanwezig."""
    deadline = time.time() + max_seconds
    while time.time() < deadline:
        try:
            # Als de app slaapt, is er nog een wake-boodschap
            if page_is_sleeping(page):
                log("App slaapt nog, wachten...")
                page.wait_for_timeout(2000)
                continue

            # Zoek naar Streamlit UI-elementen. Streamlit rendert een
            # div met data-testid="stAppViewContainer" als de app draait.
            loaded = page.locator('div[data-testid="stAppViewContainer"]').count()
            if loaded > 0:
                log("App is geladen (stAppViewContainer gevonden).")
                return True

            # Soms is de container er nog niet, maar wel de header
            header = page.locator('header[data-testid="stHeader"]').count()
            if header > 0:
                log("App is geladen (stHeader gevonden).")
                return True

            page.wait_for_timeout(2000)
        except Exception as e:
            log(f"Fout tijdens wachten: {e}")
            page.wait_for_timeout(2000)
    return False


def main() -> int:
    log(f"Start wake-up voor: {STREAMLIT_URL}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            ),
        )
        page = context.new_page()

        try:
            log("Navigeren naar app...")
            page.goto(STREAMLIT_URL, wait_until="domcontentloaded", timeout=60000)
        except PWTimeout:
            log("Timeout bij laden van de pagina. Mogelijk is de app traag.")
            browser.close()
            return 1

        page.wait_for_timeout(3000)

        if page_is_sleeping(page):
            log("App is in slaapstand. Wake-up knop proberen te klikken...")
            clicked = try_click_wake_button(page)
            if clicked:
                log("Wake-up knop geklikt. Wachten tot app geladen is...")
                ok = wait_for_app_loaded(page, max_seconds=120)
                if ok:
                    log("App is succesvol gewekt.")
                else:
                    log("App is niet binnen 120 seconden geladen.")
                    browser.close()
                    return 1
            else:
                log("Geen wake-up knop gevonden. Mogelijk verouderde selector.")
                browser.close()
                return 1
        else:
            log("App lijkt al wakker te zijn.")
            ok = wait_for_app_loaded(page, max_seconds=30)
            if ok:
                log("App is geladen.")
            else:
                log("App lijkt niet volledig geladen, maar geen wake-melding gevonden.")

        # Sluit browser af
        browser.close()
        log("Klaar.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
