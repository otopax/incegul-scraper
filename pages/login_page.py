from playwright.sync_api import Page
from config import CFG
from logger import LOG
from utils import snap


class LoginPage:
    def __init__(self, page: Page):
        self.page = page

    def goto(self):
        LOG.info("Giriş sayfasına gidiliyor: %s", CFG.base_url)
        self.page.goto(CFG.base_url, wait_until="domcontentloaded", timeout=60000)
        snap(self.page, "login_page")

    def login(self):
        LOG.info("Giriş yapılıyor...")
        self.page.locator("#CustomerCode").fill(CFG.customer_code)
        self.page.locator("#UserCode").fill(CFG.user_code)
        self.page.locator("#Password").fill(CFG.password)
        self.page.locator("#btnLogin").click()
        self.page.wait_for_selector("#ddCustomer", timeout=10000)
        LOG.info("Giriş başarılı.")
        snap(self.page, "after_login")