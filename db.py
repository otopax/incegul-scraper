import sqlite3
from typing import Dict, Any
from config import CFG
from utils import ensure_dirs

DDL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS scrape_runs (
  run_id TEXT PRIMARY KEY,
  started_at TEXT,
  finished_at TEXT,
  keyword TEXT,
  status TEXT,
  total_rows INTEGER,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS products (
  product_key TEXT PRIMARY KEY,
  urun_kodu TEXT,
  adi TEXT,
  aciklama TEXT,
  uretici TEXT,
  birim TEXT,
  oemler TEXT,
  source TEXT,
  updated_at TEXT
);

CREATE TABLE IF NOT EXISTS offers (
  offer_key TEXT PRIMARY KEY,
  product_key TEXT NOT NULL,
  depo_kodu TEXT,
  stok_durumu TEXT,
  fiyat_kdv_dahil REAL,
  kampanya TEXT,
  updated_at TEXT,
  FOREIGN KEY(product_key) REFERENCES products(product_key)
);

CREATE TABLE IF NOT EXISTS oem_codes (
  oem_key TEXT PRIMARY KEY,
  product_key TEXT NOT NULL,
  oem_code TEXT,
  brand TEXT,
  updated_at TEXT,
  FOREIGN KEY(product_key) REFERENCES products(product_key)
);

CREATE TABLE IF NOT EXISTS vehicle_compatibility (
  compat_key TEXT PRIMARY KEY,
  product_key TEXT NOT NULL,
  brand TEXT,
  model TEXT,
  tip TEXT,
  year TEXT,
  kw TEXT,
  ps TEXT,
  cc TEXT,
  updated_at TEXT,
  FOREIGN KEY(product_key) REFERENCES products(product_key)
);

CREATE TABLE IF NOT EXISTS images (
  image_key TEXT PRIMARY KEY,
  product_key TEXT NOT NULL,
  image_url TEXT,
  local_path TEXT,
  updated_at TEXT,
  FOREIGN KEY(product_key) REFERENCES products(product_key)
);

CREATE TABLE IF NOT EXISTS warehouses (
  warehouse_code TEXT PRIMARY KEY,
  warehouse_name TEXT
);
"""

def connect() -> sqlite3.Connection:
  ensure_dirs()
  conn = sqlite3.connect(CFG.db_path)
  conn.execute("PRAGMA foreign_keys=ON;")
  return conn

def init_db():
  conn = connect()
  conn.executescript(DDL)
  conn.commit()
  conn.close()

def upsert_product(conn: sqlite3.Connection, row: Dict[str, Any]):
  conn.execute("""
  INSERT INTO products(product_key, urun_kodu, adi, aciklama, uretici, birim, oemler, source, updated_at)
  VALUES(?,?,?,?,?,?,?,?,?)
  ON CONFLICT(product_key) DO UPDATE SET
    adi=excluded.adi,
    aciklama=excluded.aciklama,
    birim=excluded.birim,
    oemler=excluded.oemler,
    source=excluded.source,
    updated_at=excluded.updated_at
  """, (
    row["product_key"],
    row.get("urun_kodu",""),
    row.get("adi",""),
    row.get("aciklama",""),
    row.get("uretici",""),
    row.get("birim",""),
    row.get("oemler",""),
    row.get("source","incegul"),
    row.get("updated_at","")
  ))

def upsert_offer(conn: sqlite3.Connection, row: Dict[str, Any]):
  conn.execute("""
  INSERT INTO offers(offer_key, product_key, depo_kodu, stok_durumu, fiyat_kdv_dahil, kampanya, updated_at)
  VALUES(?,?,?,?,?,?,?)
  ON CONFLICT(offer_key) DO UPDATE SET
    stok_durumu=excluded.stok_durumu,
    fiyat_kdv_dahil=excluded.fiyat_kdv_dahil,
    kampanya=excluded.kampanya,
    updated_at=excluded.updated_at
  """, (
    row["offer_key"],
    row["product_key"],
    row.get("depo_kodu",""),
    row.get("stok_durumu",""),
    row.get("fiyat_kdv_dahil",0.0),
    row.get("kampanya",""),
    row.get("updated_at","")
  ))

def upsert_oem(conn: sqlite3.Connection, row: Dict[str, Any]):
  conn.execute("""
  INSERT INTO oem_codes(oem_key, product_key, oem_code, brand, updated_at)
  VALUES(?,?,?,?,?)
  ON CONFLICT(oem_key) DO UPDATE SET
    oem_code=excluded.oem_code,
    brand=excluded.brand,
    updated_at=excluded.updated_at
  """, (
    row["oem_key"],
    row["product_key"],
    row.get("oem_code",""),
    row.get("brand",""),
    row.get("updated_at","")
  ))

def upsert_vehicle(conn: sqlite3.Connection, row: Dict[str, Any]):
  conn.execute("""
  INSERT INTO vehicle_compatibility(compat_key, product_key, brand, model, tip, year, kw, ps, cc, updated_at)
  VALUES(?,?,?,?,?,?,?,?,?,?)
  ON CONFLICT(compat_key) DO UPDATE SET
    brand=excluded.brand,
    model=excluded.model,
    tip=excluded.tip,
    year=excluded.year,
    kw=excluded.kw,
    ps=excluded.ps,
    cc=excluded.cc,
    updated_at=excluded.updated_at
  """, (
    row["compat_key"],
    row["product_key"],
    row.get("brand",""),
    row.get("model",""),
    row.get("tip",""),
    row.get("year",""),
    row.get("kw",""),
    row.get("ps",""),
    row.get("cc",""),
    row.get("updated_at","")
  ))

def upsert_image(conn: sqlite3.Connection, row: Dict[str, Any]):
  conn.execute("""
  INSERT INTO images(image_key, product_key, image_url, local_path, updated_at)
  VALUES(?,?,?,?,?)
  ON CONFLICT(image_key) DO UPDATE SET
    local_path=excluded.local_path,
    updated_at=excluded.updated_at
  """, (
    row["image_key"],
    row["product_key"],
    row.get("image_url",""),
    row.get("local_path",""),
    row.get("updated_at","")
  ))

def insert_run(conn: sqlite3.Connection, run_id: str, started_at: str, keyword: str):
  conn.execute("""
  INSERT INTO scrape_runs(run_id, started_at, keyword, status, total_rows, notes)
  VALUES(?,?,?,?,?,?)
  """, (run_id, started_at, keyword, "STARTED", 0, ""))

def finish_run(conn: sqlite3.Connection, run_id: str, finished_at: str, status: str, total_rows: int, notes: str = ""):
  conn.execute("""
  UPDATE scrape_runs
  SET finished_at=?, status=?, total_rows=?, notes=?
  WHERE run_id=?
  """, (finished_at, status, total_rows, notes, run_id))