import random


def balance_sources(batches, rng=random):
    """
    Mencampur hasil tiap situs secara acak dan merata tanpa membuang data.

    Lowongan tiap situs diacak, lalu diambil satu per satu dari setiap situs
    dengan urutan situs yang diacak ulang di setiap putaran. Setiap bagian awal
    daftar berisi jumlah yang sama dari tiap situs, sampai situs terkecil habis.

    Args:
        batches (list[list[dict]]): Hasil scraping, satu list untuk setiap situs.
        rng: Sumber keacakan, bisa diganti agar hasil tes konsisten.

    Returns:
        list[dict]: Semua lowongan dalam urutan yang sudah seimbang.
    """
    remaining = [rng.sample(jobs, len(jobs)) for jobs in batches if jobs]
    balanced = []

    while remaining:
        rng.shuffle(remaining)
        for jobs in remaining:
            balanced.append(jobs.pop())
        remaining = [jobs for jobs in remaining if jobs]

    return balanced
