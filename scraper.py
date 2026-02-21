import uuid
from datetime import datetime
from playwright.sync_api import sync_playwright
from config import CFG
from logger import LOG
from auth_service import AuthService
from pages.login_page import LoginPage
from pages.product_list_page import ProductListPage
from pages.product_detail_page import ProductDetailPage
import db
from utils import sha1, wait_ms

# TEST İÇİN SADECE 2 KELİME
SEARCH_KEYWORDS = ["BOSCH", "MERCEDES"]

def run_scraper():
    run_id = str(uuid.uuid4())[:8]
    start_time = datetime.now().isoformat()
    LOG.info("=== Kazıma başlıyor, run_id: %s ===", run_id)

    db.init_db()
    processed_keys = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=CFG.headless,
            slow_mo=CFG.slow_mo
        )
        context = AuthService.new_context(browser)
        page = context.new_page()

        try:
            # Anasayfaya git
            login_page = LoginPage(page)
            login_page.goto()
            LOG.info("Anasayfa açıldı.")

            list_page = ProductListPage(page)

            # Önce ana aramaları yap ve tüm ürün kodlarını topla
            all_product_codes = set()
            for keyword in SEARCH_KEYWORDS:
                LOG.info("=== Ana arama: %s ===", keyword)
                try:
                    list_page.search_general(keyword)
                    # Depo kodlarını sadece ilkinde al
                    if keyword == SEARCH_KEYWORDS[0]:
                        warehouses = list_page.extract_warehouses()
                    # Kaydır (10 kez)
                    list_page.scroll_to_load_all(max_scrolls=10)
                    # Ürün kodlarını topla
                    codes = list_page.collect_product_codes()
                    all_product_codes.update(codes)
                    LOG.info(f"'{keyword}' için {len(codes)} kod bulundu.")
                except Exception as e:
                    LOG.error(f"Ana arama '{keyword}' başarısız: {e}")

            LOG.info(f"Toplam benzersiz ürün kodu sayısı: {len(all_product_codes)}")

            # Şimdi her bir kodu ayrı ayrı ara ve detaylarını çek
            for idx, code in enumerate(all_product_codes, 1):
                LOG.info(f"[{idx}/{len(all_product_codes)}] Kod işleniyor: {code}")

                try:
                    # Kodu ara
                    list_page.search_by_code(code)

                    # Detay modalını aç
                    if not list_page.open_detail_by_code(code):
                        continue

                    # Detay bilgilerini çek
                    detail_page = ProductDetailPage(page)
                    # product_id'si yoksa code'u kullan
                    detail_data = detail_page.extract_data(code, CFG.base_url)

                    # Ürün anahtarı oluştur (code + manufacturer)
                    product_key = sha1(f"{code}|{detail_data.get('uretici', '')}")

                    # Veritabanına kaydet
                    conn = db.connect()
                    try:
                        now = datetime.now().isoformat()
                        # Ürün
                        db.upsert_product(conn, {
                            "product_key": product_key,
                            "urun_kodu": code,
                            "adi": detail_data.get('adi', ''),
                            "aciklama": detail_data.get('aciklama', ''),
                            "uretici": detail_data.get('uretici', ''),
                            "birim": detail_data.get('birim', ''),
                            "oemler": ", ".join([f"{o['brand']}:{o['code']}" for o in detail_data.get('oem_list', [])]),
                            "source": "incegul",
                            "updated_at": now
                        })

                        # OEM'ler
                        for oem in detail_data.get('oem_list', []):
                            oem_key = sha1(f"{product_key}|{oem['code']}|{oem['brand']}")
                            db.upsert_oem(conn, {
                                "oem_key": oem_key,
                                "product_key": product_key,
                                "oem_code": oem['code'],
                                "brand": oem['brand'],
                                "updated_at": now
                            })

                        # Araç uyumluluk
                        for veh in detail_data.get('vehicle_list', []):
                            compat_key = sha1(f"{product_key}|{veh['brand']}|{veh['model']}|{veh['tip']}|{veh['year']}")
                            db.upsert_vehicle(conn, {
                                "compat_key": compat_key,
                                "product_key": product_key,
                                "brand": veh['brand'],
                                "model": veh['model'],
                                "tip": veh['tip'],
                                "year": veh['year'],
                                "kw": veh.get('kw', ''),
                                "ps": veh.get('ps', ''),
                                "cc": veh.get('cc', ''),
                                "updated_at": now
                            })

                        # Görseller
                        for img_url in detail_data.get('images', []):
                            image_key = sha1(f"{product_key}|{img_url}")
                            db.upsert_image(conn, {
                                "image_key": image_key,
                                "product_key": product_key,
                                "image_url": img_url,
                                "local_path": "",
                                "updated_at": now
                            })

                        conn.commit()
                        LOG.info(f"Ürün {code} kaydedildi.")
                    finally:
                        conn.close()

                    # Modalı kapat
                    list_page.close_detail_modal()

                except Exception as e:
                    LOG.error(f"Kod {code} işlenirken hata: {e}")
                    # Modal açık kaldıysa kapatmayı dene
                    try:
                        list_page.close_detail_modal()
                    except:
                        pass
                    continue

                # Her 5 koddan sonra biraz bekle (rate limit)
                if idx % 5 == 0:
                    wait_ms(3000)

            end_time = datetime.now().isoformat()
            conn = db.connect()
            db.finish_run(conn, run_id, end_time, "SUCCESS", len(all_product_codes), "")
            conn.close()
            LOG.info("=== Kazıma tamamlandı, toplam işlenen ürün: %d ===", len(all_product_codes))

        except Exception as e:
            LOG.error("Kazıma sırasında kritik hata: %s", e)
            end_time = datetime.now().isoformat()
            conn = db.connect()
            db.finish_run(conn, run_id, end_time, "FAILED", 0, str(e))
            conn.close()
            raise
        finally:
            browser.close()

if __name__ == "__main__":
    run_scraper()