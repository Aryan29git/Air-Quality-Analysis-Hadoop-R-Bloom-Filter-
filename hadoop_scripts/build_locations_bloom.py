#!/usr/bin/env python3
"""
Build a Bloom filter of locations from per_location_stats.csv and save `locations_bloom.pkl`.
Run from project root:
    python hadoop_scripts/build_locations_bloom.py
"""
import csv
import math
import pickle
import hashlib
import os

class SimpleBloomFilter:
    def __init__(self, size, hash_count):
        self.size = size
        self.hash_count = hash_count
        self.bitarray = bytearray(math.ceil(size/8))

    def _hashes(self, item):
        for i in range(self.hash_count):
            h = hashlib.sha256(f"{item}-{i}".encode('utf-8')).hexdigest()
            yield int(h, 16) % self.size

    def add(self, item):
        for idx in self._hashes(item):
            self.bitarray[idx // 8] |= (1 << (idx % 8))

    def dump_dict(self):
        return {'size': self.size, 'hash_count': self.hash_count, 'bits': bytes(self.bitarray)}


def build(perloc_csv='per_location_stats.csv', out='locations_bloom.pkl'):
    if not os.path.exists(perloc_csv):
        # try parent dir
        perloc_csv = os.path.join('..', perloc_csv)
        if not os.path.exists(perloc_csv):
            raise FileNotFoundError('per_location_stats.csv not found in project root or parent')

    locations = set()
    with open(perloc_csv, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            loc = r.get('location') or r.get('Location')
            if loc:
                locations.add(loc)

    n = max(1, len(locations))
    size = max(64, n * 10)
    hash_count = max(3, int((size / n) * 0.7))

    bf = SimpleBloomFilter(size=size, hash_count=hash_count)
    for loc in locations:
        bf.add(loc)

    # save dict with same shape as converter expects
    data = bf.dump_dict()
    with open(out, 'wb') as f:
        pickle.dump(data, f)

    print(f"Wrote Bloom filter for {len(locations)} locations -> {out} (size={size}, hash_count={hash_count})")


if __name__ == '__main__':
    build()
