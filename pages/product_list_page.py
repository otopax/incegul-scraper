from playwright.sync_api import Page
from logger import LOG
from utils import wait_ms, snap
from config import CFG
import re
from datetime import datetime
import db


class ProductListPage:
    def __init__(self, page: Page):
        self.page = page

    def search_general(self, keyword: str):
        """Genel arama kutusuna kelimeyi gir ve ara butonuna tıkla"""
        LOG.info("Genel arama yapılıyor: '%s'", keyword)
        search_input = self.page.locator("#txtGeneralSearch")
        search_input.fill(keyword)
        # Ara butonuna tıkla
        ara_btn = self.page.locator('a.btn-custom.tooltip-name i.fa-search').first
        if ara_btn.count() == 0:
            ara_btn = self.page.locator('button:has-text("Ara")').first
        if ara_btn.count() == 0:
            ara_btn = self.page.locator('input[type="submit"][value="Ara"]').first
        ara_btn.click()
        # Sonuçların gelmesini bekle
        self.page.wait_for_selector('table#pDataTable tbody tr', timeout=30000)
        snap(self.page, f"search_{keyword}")

    def extract_warehouses(self):
        """Tablo başlıklarından depo kodlarını çıkar"""
        LOG.info("Depo kodları alınıyor...")
        th_elements = self.page.locator('table.new-table thead tr th').all()
        warehouse_codes = []
        for th in th_elements:
            title = th.get_attribute("data-title")
            if title:
                title = title.strip()
            else:
                title = th.inner_text().strip()
            if title and title not in ["Sip.Mik", "Kodu", "Adı", "Açıklama", "Üretici", "Birim", "Görsel", "Kdv'li Net", "Kmp.", "İşlemler", "MRK", "07", "35", "16", "42", "FBR"]:
                warehouse_codes.append(title)
        LOG.info("Bulunan depo kodları: %s", warehouse_codes)

        conn = db.connect()
        now = datetime.now().isoformat()
        for code in warehouse_codes:
            conn.execute("""
                INSERT OR IGNORE INTO warehouses(warehouse_code, warehouse_name)
                VALUES(?, ?)
            """, (code, code))
        conn.commit()
        conn.close()
        return warehouse_codes

    def scroll_to_load_all(self, max_scrolls=10):
        """Sayfayı belirtilen sayıda kaydır, her kaydırma arasında 5 saniye bekle"""
        LOG.info(f"Sayfa kaydırılıyor (max {max_scrolls} kez, 5sn bekleme)...")
        for i in range(max_scrolls):
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            LOG.info(f"Kaydırma {i+1}/{max_scrolls} yapıldı, 5 saniye bekleniyor...")
            wait_ms(5000)
        snap(self.page, "after_scroll")

    def collect_product_codes(self):
        """Tablodaki tüm ürün kodlarını topla"""
        rows = self.page.locator('table#pDataTable tbody tr').all()
        codes = []
        for row in rows:
            code_td = row.locator('td[data-title="Kodu"]').first
            if code_td.count() > 0:
                code = code_td.inner_text().strip()
                if code:
                    codes.append(code)
        LOG.info(f"Toplanan ürün kodu sayısı: {len(codes)}")
        return codes

    def search_by_code(self, code: str):
        """Belirli bir ürün kodunu arama kutusuna yaz ve ara"""
        LOG.info(f"Ürün kodu aranıyor: '{code}'")
        search_input = self.page.locator("#txtGeneralSearch")
        search_input.fill(code)
        ara_btn = self.page.locator('a.btn-custom.tooltip-name i.fa-search').first
        if ara_btn.count() == 0:
            ara_btn = self.page.locator('button:has-text("Ara")').first
        ara_btn.click()
        # Sonuçların gelmesini bekle
        self.page.wait_for_selector('table#pDataTable tbody tr', timeout=30000)
        snap(self.page, f"search_{code}")

    def open_detail_by_code(self, code: str):
        """Arama sonucunda bulunan ürünün detayını aç (+ butonuna tıkla)"""
        # İlk satırdaki + butonuna tıkla
        detail_icon = self.page.locator('tr:first-child .detail-icon i, tr:first-child i[id^="ic"]').first
        if detail_icon.count() == 0:
            LOG.warning(f"{code} için detay ikonu bulunamadı")
            return False
        detail_icon.click()
        # Modalın açılmasını bekle
        try:
            self.page.wait_for_selector('#modal-product-detail', state='visible', timeout=10000)
            LOG.info("Modal açıldı.")
        except:
            LOG.warning("Modal açılmadı, devam ediliyor.")
        wait_ms(2000)
        return True

    def close_detail_modal(self):
        """Açık olan detay modalını kapat"""
        LOG.info("Modal kapatılıyor...")
        # Önce kapat butonunu dene
        close_btn = self.page.locator('#modal-product-detail .close, #modal-product-detail button.close').first
        if close_btn.count() > 0:
            close_btn.click()
            LOG.info("Kapat butonuna tıklandı.")
        else:
            # Alternatif: boşluğa tıkla
            self.page.locator('body').click(position={'x': 10, 'y': 10})
            LOG.info("Boşluğa tıklandı.")
            # ESC tuşu
            self.page.keyboard.press("Escape")
            LOG.info("ESC tuşuna basıldı.")
        
        # Modalın kapandığını kontrol et
        try:
            self.page.wait_for_selector('#modal-product-detail', state='hidden', timeout=10000)
            LOG.info("Modal kapandı.")
        except:
            LOG.warning("Modal kapanmadı, devam ediliyor.")
        
        wait_ms(2000)