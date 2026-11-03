"""
Penantian berbasis kondisi sebagai pengganti jeda tetap (wait_for_timeout).

Setiap fungsi lanjut begitu kondisinya terpenuhi, dan bila tidak pernah
terpenuhi tetap lanjut setelah batas waktu, sama seperti jeda tetap dulu.
Jadi tidak pernah lebih lambat dari jeda lama, dan jauh lebih cepat bila
halaman sudah siap.
"""
import time

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

POLL_MS = 100


def wait_for_content(page, selector, timeout_ms=8000):
    """Lanjut begitu `selector` muncul. Mengembalikan False bila tidak muncul."""
    try:
        page.wait_for_selector(selector, timeout=timeout_ms)
        return True
    except PlaywrightTimeoutError:
        return False


def read_text(locator):
    """Teks elemen pertama, atau string kosong bila belum ada."""
    try:
        if locator.count() == 0:
            return ""
        return locator.first.inner_text(timeout=1000).strip()
    except Exception:
        return ""


def wait_for_text_change(page, locator, previous, timeout_ms=4000):
    """
    Untuk panel detail yang sudah tampil dan hanya berganti isi saat kartu
    lain diklik: lanjut begitu teks `locator` tidak lagi sama dengan `previous`.
    """
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        text = read_text(locator)
        if text and text != previous:
            return True
        page.wait_for_timeout(POLL_MS)
    return False


def wait_for_count_above(page, selector, previous, timeout_ms=8000):
    """Untuk tombol 'Load more': lanjut begitu jumlah elemen bertambah."""
    deadline = time.time() + timeout_ms / 1000
    while time.time() < deadline:
        if page.locator(selector).count() > previous:
            return True
        page.wait_for_timeout(POLL_MS)
    return False


def wait_for_list(page, selector, timeout_ms=15000, settle_ms=1000):
    """
    Untuk halaman daftar lowongan: tunggu kartu pertama muncul, lalu tunggu
    sampai jumlahnya berhenti bertambah selama `settle_ms`. Tanpa ini daftar
    yang masih dirender dihitung terlalu awal dan sebagian lowongan terlewat.
    Mengembalikan jumlah elemen yang ditemukan.
    """
    if not wait_for_content(page, selector, timeout_ms):
        return 0
    deadline = time.time() + timeout_ms / 1000
    count = page.locator(selector).count()
    stable_since = time.time()
    while time.time() < deadline:
        page.wait_for_timeout(POLL_MS * 2)
        current = page.locator(selector).count()
        if current != count:
            count, stable_since = current, time.time()
        elif (time.time() - stable_since) * 1000 >= settle_ms:
            break
    return count
