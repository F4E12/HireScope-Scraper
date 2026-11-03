import json
import os
import statistics


def split_sources(labels, durations, shard_count):
    """
    Membagi daftar situs ke beberapa shard dengan total waktu yang seimbang.

    Situs terlama dibagikan lebih dulu, masing-masing ke shard yang total
    waktunya paling kecil (longest processing time first). Situs tanpa riwayat
    waktu dianggap selama median situs yang sudah tercatat.

    Args:
        labels (list[str]): Nama situs, sesuai urutan di main.SOURCES.
        durations (dict[str, float]): Lama scraping tiap situs pada run terakhir (detik).
        shard_count (int): Jumlah shard (container) yang tersedia.

    Returns:
        list[list[str]]: Satu list situs per shard; urutan situs dalam shard
        mengikuti urutan di labels.
    """
    shard_count = max(1, shard_count)
    known = [durations[label] for label in labels if durations.get(label)]
    default = statistics.median(known) if known else 1

    def cost(label):
        return durations.get(label) or default

    position = {label: index for index, label in enumerate(labels)}
    ordered = sorted(labels, key=lambda label: (-cost(label), position[label]))
    costs = [cost(label) for label in ordered]

    # Greedy first: always good, and the bound the exact search has to beat.
    assignment = []
    totals = [0.0] * shard_count
    for c in costs:
        lightest = min(range(shard_count), key=lambda index: (totals[index], index))
        assignment.append(lightest)
        totals[lightest] += c

    if len(costs) <= MAX_EXACT_SOURCES:
        assignment = _best_assignment(costs, shard_count, assignment, max(totals))

    shards = [[] for _ in range(shard_count)]
    for label, shard in zip(ordered, assignment):
        shards[shard].append(label)
    return [sorted(shard, key=position.get) for shard in shards]


# Up to this many sites the split is searched exhaustively; the greedy split can
# leave one shard several minutes longer than the others.
MAX_EXACT_SOURCES = 16


def _best_assignment(costs, shard_count, assignment, bound):
    """Branch-and-bound search for the split with the shortest slowest shard."""
    best = {"makespan": bound, "assignment": list(assignment)}
    totals = [0.0] * shard_count
    current = [0] * len(costs)

    def place(index):
        if index == len(costs):
            makespan = max(totals)
            if makespan < best["makespan"]:
                best.update(makespan=makespan, assignment=list(current))
            return
        tried = set()
        for shard in range(shard_count):
            # Shards with equal totals are interchangeable; trying one is enough.
            if totals[shard] in tried or totals[shard] + costs[index] >= best["makespan"]:
                continue
            tried.add(totals[shard])
            totals[shard] += costs[index]
            current[index] = shard
            place(index + 1)
            totals[shard] -= costs[index]

    place(0)
    return best["assignment"]


def load_durations(path):
    """Membaca lama scraping per situs dari run sebelumnya; kosong bila belum ada."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, ValueError):
        return {}
    return {k: v for k, v in data.items() if isinstance(v, (int, float)) and v > 0}


def save_durations(path, durations, previous=None):
    """Menyimpan lama scraping per situs; situs yang tidak berjalan kali ini tetap disimpan."""
    merged = dict(previous or {})
    merged.update({k: v for k, v in durations.items() if v > 0})
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2)
    os.replace(tmp_path, path)
    return merged
