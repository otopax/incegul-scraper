import os
from playwright.sync_api import sync_playwright, Browser
from config import CFG
from logger import LOG
from utils import ensure_dirs
from pages.login_page import LoginPage


class AuthService:

    @staticmethod
    def ensure_storage_state():
        ensure_dirs()

        if os.path.exists(CFG.storage_state):
            LOG.info("storageState mevcut, yeniden login yapılmayacak.")
            return

        LOG.info("storageState yok, ilk login yapılıyor...")

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=CFG.headless,
                    slow_mo=CFG.slow_mo
                )

                context = browser.new_context(
                    viewport={
                        "width": CFG.viewport_w,
                        "height": CFG.viewport_h
                    }
                )

                page = context.new_page()

                login_page = LoginPage(page)
                login_page.goto()
                login_page.login()

                context.storage_state(path=CFG.storage_state)
                LOG.info("storageState kaydedildi: %s", CFG.storage_state)

                browser.close()

        except Exception as e:
            LOG.error("Login başarısız oldu: %s", e)
            raise

    @staticmethod
    def new_context(browser: Browser):
        AuthService.ensure_storage_state()

        return browser.new_context(
            storage_state=CFG.storage_state,
            viewport={
                "width": CFG.viewport_w,
                "height": CFG.viewport_h
            },
            accept_downloads=True
        )