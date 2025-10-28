#!/usr/bin/env python3

import sys
from collections import defaultdict

# Air quality reducer
def reduce_air_quality():
    current_location = None
    stats = defaultdict(list)

    for line in sys.stdin:
        # Remove whitespace and split the line
        location, parameter, value = line.strip().split('\t')
        value = float(value)

        if current_location != location:
            if current_location:
                # Output results for previous location
                output_results(current_location, stats)
                stats.clear()
            current_location = location

        stats[parameter].append(value)

    # Output results for the last location
    if current_location:
        output_results(current_location, stats)

def output_results(location, stats):
    for parameter, values in stats.items():
        avg = sum(values) / len(values)
        max_val = max(values)
        min_val = min(values)
        print(f'{location}\t{parameter}\t{avg:.2f}\t{max_val:.2f}\t{min_val:.2f}')