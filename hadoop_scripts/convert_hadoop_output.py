#!/usr/bin/env python3
"""
Convert Hadoop reducer output (location\tparameter\tavg\tmax\tmin per line)
into a summary CSV `summary_stats.csv` with columns: parameter,avg_value,max_value,min_value
and build a Bloom filter of locations saved to `locations_bloom.pkl`.

Usage:
    python convert_hadoop_output.py path_to_reducer_output.txt

This script is intentionally dependency-free and implements a small Bloom filter.
"""
import sys
import csv
import math
import pickle
import hashlib
from collections import defaultdict

class SimpleBloomFilter:
    def __init__(self, size, hash_count):
        self.size = size
        self.hash_count = hash_count
        self.bitarray = bytearray(math.ceil(size/8))

    def _hashes(self, item):
        # use hashlib.sha256 with different salts
        for i in range(self.hash_count):
            h = hashlib.sha256(f"{item}-{i}".encode('utf-8')).hexdigest()
            yield int(h, 16) % self.size

    def add(self, item):
        for idx in self._hashes(item):
            self.bitarray[idx // 8] |= (1 << (idx % 8))

    def __contains__(self, item):
        return all((self.bitarray[idx // 8] & (1 << (idx % 8))) for idx in self._hashes(item))

    def dump(self, filename):
        with open(filename, 'wb') as f:
            pickle.dump({'size': self.size, 'hash_count': self.hash_count, 'bits': bytes(self.bitarray)}, f)

    @classmethod
    def load(cls, filename):
        with open(filename, 'rb') as f:
            data = pickle.load(f)
        obj = cls(data['size'], data['hash_count'])
        obj.bitarray = bytearray(data['bits'])
        return obj


def convert(reducer_output_path, out_csv='summary_stats.csv', bloom_out='locations_bloom.pkl'):
    # expected reducer output: location\tparameter\tavg\tmax\tmin
    per_param = defaultdict(list)  # parameter -> list of avg
    per_location_rows = []  # keep per-location rows for detailed view
    locations = set()

    with open(reducer_output_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split('\t')
            if len(parts) < 5:
                # skip malformed lines
                continue
            location, parameter, avg_s, max_s, min_s = parts[0], parts[1], parts[2], parts[3], parts[4]
            try:
                avg = float(avg_s)
                max_v = float(max_s)
                min_v = float(min_s)
            except ValueError:
                continue
            per_param[parameter].append({'avg': avg, 'max': max_v, 'min': min_v})
            per_location_rows.append({'location': location, 'parameter': parameter, 'avg_value': round(avg,2), 'max_value': round(max_v,2), 'min_value': round(min_v,2)})
            locations.add(location)

    # aggregate per parameter
    rows = []
    for parameter, vals in per_param.items():
        # compute mean of avg, max of max, min of min
        avg_value = sum(v['avg'] for v in vals) / len(vals)
        max_value = max(v['max'] for v in vals)
        min_value = min(v['min'] for v in vals)
        rows.append({'parameter': parameter, 'avg_value': round(avg_value, 2), 'max_value': round(max_value, 2), 'min_value': round(min_value, 2)})

    # write CSV
    with open(out_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=['parameter', 'avg_value', 'max_value', 'min_value'])
        writer.writeheader()
        for r in sorted(rows, key=lambda x: x['parameter']):
            writer.writerow(r)

    # write per-location CSV for Streamlit detailed view
    per_loc_csv = 'per_location_stats.csv'
    with open(per_loc_csv, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=['location','parameter','avg_value','max_value','min_value'])
        writer.writeheader()
        for r in sorted(per_location_rows, key=lambda x: (x['location'], x['parameter'])):
            writer.writerow(r)

    # build Bloom filter
    # choose size = n * 10 bits and hash_count = max(3, int(ln2 * size/n)) roughly
    n = max(1, len(locations))
    size = max(64, n * 10)
    hash_count = max(3, int((size / n) * 0.7))
    bf = SimpleBloomFilter(size=size, hash_count=hash_count)
    for loc in locations:
        bf.add(loc)
    bf.dump(bloom_out)

    print(f"Wrote {out_csv} with {len(rows)} parameters and Bloom filter for {n} locations -> {bloom_out}")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python convert_hadoop_output.py path_to_reducer_output.txt")
        sys.exit(2)
    convert(sys.argv[1])
