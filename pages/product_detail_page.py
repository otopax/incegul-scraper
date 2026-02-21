from playwright.sync_api import Page
from logger import LOG
from utils import snap, safe_text, normalize_url, extract_oem_candidates
from config import CFG
import re
from datetime import datetime


class ProductDetailPage:
    def __init__(self, page: Page):
        self.page = page

    def extract_data(self, product_id: str, base_url: str):
        """Açık olan modal'dan ürün detaylarını çek"""
        LOG.info("Ürün detayı çekiliyor, product_id: %s", product_id)

        data = {
            "urun_kodu": "",
            "adi": "",
            "aciklama": "",
            "uretici": "",
            "birim": "",
            "oem_list": [],
            "vehicle_list": [],
            "images": []
        }

        try:
            # Modal içeriğinin yüklenmesi için kısa bekle
            self.page.wait_for_timeout(2000)

            # ------------------- TEMEL BİLGİLER -------------------
            # Ürün kodu – genellikle modal başlığında veya bir yerde
            code_el = self.page.locator('#modal-product-detail .modal-title, #modal-product-detail .product-code, #modal-product-detail .code').first
            if code_el.count() > 0:
                data["urun_kodu"] = safe_text(code_el)

            # Ürün adı
            name_el = self.page.locator('#modal-product-detail .product-name, #modal-product-detail .name').first
            if name_el.count() > 0:
                data["adi"] = safe_text(name_el)

            # Açıklama (EnglishName)
            desc_el = self.page.locator('#modal-product-detail .description, #modal-product-detail .aciklama').first
            if desc_el.count() > 0:
                data["aciklama"] = safe_text(desc_el)

            # Üretici
            man_el = self.page.locator('#modal-product-detail .manufacturer, #modal-product-detail .uretici').first
            if man_el.count() > 0:
                data["uretici"] = safe_text(man_el)

            # Birim
            unit_el = self.page.locator('#modal-product-detail .unit, #modal-product-detail .birim').first
            if unit_el.count() > 0:
                data["birim"] = safe_text(unit_el)

            # ------------------- OEM NUMARALARI -------------------
            # "OE-Numaralari" başlıklı bölümü bul
            oem_section = self.page.locator('#modal-product-detail:has-text("OE-Numaralari")').first
            if oem_section.count() > 0:
                # OEM listesi genellikle bir tablo veya liste içinde
                oem_rows = oem_section.locator('tr, .oem-item').all()
                for row in oem_rows:
                    # Her satırda marka ve kod ayrı sütunlar/spanler olabilir
                    brand_el = row.locator('.brand, td:first-child').first
                    code_el = row.locator('.code, td:last-child').first
                    if brand_el.count() > 0 and code_el.count() > 0:
                        brand = safe_text(brand_el)
                        code = safe_text(code_el)
                        if brand and code:
                            data["oem_list"].append({"brand": brand, "code": code})

            # Alternatif: Eğer yukarıdaki çalışmazsa, sayfadaki tüm OEM benzeri metinleri dene
            if not data["oem_list"]:
                # Sayfadaki tüm metinleri al ve OEM candidate'larını çıkar
                all_text = self.page.locator('#modal-product-detail').inner_text()
                candidates = extract_oem_candidates(all_text)
                # Her birini markasız olarak ekle
                for cand in candidates:
                    data["oem_list"].append({"brand": "", "code": cand})

            # ------------------- ARAÇ UYUMLULUK -------------------
            # "Araçlar" başlıklı bölüm
            vehicle_section = self.page.locator('#modal-product-detail:has-text("Araçlar")').first
            if vehicle_section.count() > 0:
                # Tablo varsa
                vehicle_rows = vehicle_section.locator('table tbody tr').all()
                for row in vehicle_rows:
                    cols = row.locator('td').all()
                    if len(cols) >= 4:
                        vehicle = {
                            "brand": safe_text(cols[0]) if len(cols) > 0 else "",
                            "model": safe_text(cols[1]) if len(cols) > 1 else "",
                            "tip": safe_text(cols[2]) if len(cols) > 2 else "",
                            "year": safe_text(cols[3]) if len(cols) > 3 else "",
                            "kw": safe_text(cols[4]) if len(cols) > 4 else "",
                            "ps": safe_text(cols[5]) if len(cols) > 5 else "",
                            "cc": safe_text(cols[6]) if len(cols) > 6 else "",
                        }
                        data["vehicle_list"].append(vehicle)

            # ------------------- GÖRSELLER -------------------
            # Modal içindeki resimler (carousel veya direkt img)
            img_elements = self.page.locator('#modal-product-detail .carousel-inner img, #modal-product-detail .product-images img, #modal-product-detail img[ng-src]').all()
            for img in img_elements:
                src = img.get_attribute("src") or img.get_attribute("ng-src")
                if src:
                    full_url = normalize_url(base_url, src)
                    if full_url not in data["images"]:
                        data["images"].append(full_url)

            snap(self.page, f"detail_{product_id}")
            LOG.info("Detay çekildi: OEM %d, Araç %d, Görsel %d", len(data['oem_list']), len(data['vehicle_list']), len(data['images']))

        except Exception as e:
            LOG.warning("Detay verisi çekilirken hata: %s", e)

        return data

    def close_modal(self):
        """Modalı kapat (kapat butonu veya boşluğa tıkla)"""
        LOG.info("Modal kapatılıyor...")
        try:
            # Önce kapat butonunu dene
            close_btn = self.page.locator('#modal-product-detail .close, #modal-product-detail button.close').first
            if close_btn.count() > 0:
                close_btn.click()
                LOG.info("Kapat butonuna tıklandı.")
            else:
                # Boşluğa tıkla (modal dışı)
                self.page.locator('body').click(position={'x': 10, 'y': 10})
                LOG.info("Boşluğa tıklandı.")
                # ESC tuşu
                self.page.keyboard.press("Escape")
                LOG.info("ESC tuşuna basıldı.")

            # Modalın kaybolmasını bekle
            self.page.wait_for_selector('#modal-product-detail', state='hidden', timeout=5000)
            LOG.info("Modal kapandı.")
        except Exception as e:
            LOG.warning("Modal kapatılırken hata: %s", e)
        self.page.wait_for_timeout(1000)