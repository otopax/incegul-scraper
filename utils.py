import os
import re
import time
import hashlib
from urllib.parse import urljoin

from logger import LOG


def ensure_dirs():
    os.makedirs("data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)
    os.makedirs("artifacts", exist_ok=True)
    os.makedirs("artifacts/screenshots", exist_ok=True)
    os.makedirs("artifacts/images", exist_ok=True)


def wait_ms(ms: int):
    time.sleep(ms / 1000.0)


def sha1(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8", errors="ignore")).hexdigest()


def safe_text(locator) -> str:
    try:
        if locator is None:
            return ""
        if locator.count() == 0:
            return ""
        t = locator.first.inner_text()
        return (t or "").strip()
    except:
        try:
            t = locator.inner_text()
            return (t or "").strip()
        except:
            return ""


def snap(page, name: str):
    ensure_dirs()
    try:
        page.screenshot(path=f"artifacts/screenshots/{name}.png", full_page=True)
    except Exception as e:
        LOG.warning("screenshot failed: %s", e)


def slugify(text: str) -> str:
    text = (text or "").strip().lower()
    text = re.sub(r"[^\w\s-]", " ", text, flags=re.UNICODE)
    text = re.sub(r"[\s_-]+", "-", text, flags=re.UNICODE)
    text = re.sub(r"^-+|-+$", "", text)
    return text[:160]


def normalize_url(base: str, u: str) -> str:
    u = (u or "").strip()
    if not u:
        return ""
    if u.startswith("http://") or u.startswith("https://"):
        return u
    if u.startswith("//"):
        return "https:" + u
    return urljoin(base, u)


def extract_oem_candidates(text: str):
    if not text:
        return []

    pat_spaced = re.compile(r"\b[0-9A-Z]{2,3}\s+[0-9A-Z]{2,3}\s+[0-9A-Z]{2,3}\s*[0-9A-Z]?\b")
    pat_compact = re.compile(r"\b[0-9A-Z]{6,18}\b")

    out = []

    for m in pat_spaced.findall(text.upper()):
        cand = re.sub(r"\s+", "", m)
        if 6 <= len(cand) <= 18:
            out.append(cand)

    for m in pat_compact.findall(text.upper()):
        if 6 <= len(m) <= 18:
            if m in {"TECDOC", "CROSSNUMARALARI", "OENUMARALARI"}:
                continue
            out.append(m)

    uniq = []
    seen = set()
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq