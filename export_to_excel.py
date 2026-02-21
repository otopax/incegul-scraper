import sqlite3
import pandas as pd
from datetime import datetime
import os
from config import CFG
from logger import LOG

def export_to_excel():
    """Veritabanındaki tüm verileri Excel dosyasına aktar"""
    LOG.info("Excel export başlıyor...")
    
    if not os.path.exists(CFG.db_path):
        LOG.error("Veritabanı dosyası bulunamadı: %s", CFG.db_path)
        return
    
    conn = sqlite3.connect(CFG.db_path)
    
    # Ürünler
    df_products = pd.read_sql_query("SELECT * FROM products", conn)
    # Teklifler
    df_offers = pd.read_sql_query("SELECT * FROM offers", conn)
    # OEM kodları
    df_oem = pd.read_sql_query("SELECT * FROM oem_codes", conn)
    # Araç uyumluluk
    df_vehicle = pd.read_sql_query("SELECT * FROM vehicle_compatibility", conn)
    # Görseller
    df_images = pd.read_sql_query("SELECT * FROM images", conn)
    # Depolar
    df_warehouses = pd.read_sql_query("SELECT * FROM warehouses", conn)
    # Çalışma kayıtları
    df_runs = pd.read_sql_query("SELECT * FROM scrape_runs", conn)
    
    conn.close()
    
    # Excel dosya adı
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"incegul_export_{timestamp}.xlsx"
    
    # Excel yaz
    with pd.ExcelWriter(filename, engine='openpyxl') as writer:
        df_products.to_excel(writer, sheet_name='Ürünler', index=False)
        df_offers.to_excel(writer, sheet_name='Teklifler', index=False)
        df_oem.to_excel(writer, sheet_name='OEM Kodları', index=False)
        df_vehicle.to_excel(writer, sheet_name='Araç Uyumluluk', index=False)
        df_images.to_excel(writer, sheet_name='Görseller', index=False)
        df_warehouses.to_excel(writer, sheet_name='Depolar', index=False)
        df_runs.to_excel(writer, sheet_name='Çalışma Kayıtları', index=False)
    
    LOG.info("Export tamamlandı: %s", filename)
    print(f"Excel dosyası oluşturuldu: {filename}")

if __name__ == "__main__":
    export_to_excel()