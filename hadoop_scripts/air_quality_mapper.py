#!/usr/bin/env python3

import sys

# Air quality mapper
def map_air_quality():
    for line in sys.stdin:
        # Remove whitespace and split the line
        data = line.strip().split(',')
        
        try:
            if len(data) >= 4:  # Assuming format: date,location,parameter,value
                date, location, parameter, value = data[0], data[1], data[2], float(data[3])
                # Emit key-value pairs
                print(f'{location}\t{parameter}\t{value}')