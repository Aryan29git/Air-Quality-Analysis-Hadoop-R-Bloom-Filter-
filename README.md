# Air Quality Analysis Project

This project analyzes air quality data using Hadoop, R, and Bloom filters, with a Streamlit web interface for visualization.

## Project Structure

```
bda/
├── hadoop_scripts/
│   ├── air_quality_mapper.py
│   └── air_quality_reducer.py
├── r_scripts/
│   └── air_quality_analysis.R
├── streamlit_app/
│   └── app.py
└── requirements.txt
```

## Setup Instructions

1. Install Python dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Install R and required packages:
   ```R
   install.packages(c("dplyr", "ggplot2", "bloom"))
   ```

3. Ensure Hadoop is installed and configured on your system.

## Running the Project

1. Run the Hadoop MapReduce job:
   ```bash
   hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
   -mapper air_quality_mapper.py \
   -reducer air_quality_reducer.py \
   -input /path/to/input/data \
   -output /path/to/output
   ```

2. Run the R analysis script:
   ```R
   source("r_scripts/air_quality_analysis.R")
   results <- analyze_air_quality("path_to_hadoop_output")
   export_results(results)
   ```

3. Launch the Streamlit app:
   ```bash
   cd streamlit_app
   streamlit run app.py
   ```

Additional convenience script

1. After running the Hadoop streaming job (mapper+reducer) you will have a reducer output file (plain text) with lines of the form:
   location\tparameter\tavg\tmax\tmin

2. Use the converter to produce `summary_stats.csv` (used by the Streamlit app) and a Bloom filter file `locations_bloom.pkl`:
   ```bash
   python hadoop_scripts/convert_hadoop_output.py path/to/reducer_output.txt
   ```

3. The converter writes `summary_stats.csv` and `locations_bloom.pkl` to the project root. When you run the Streamlit app from `streamlit_app/`, the app will look for these files in the current folder and the project root (parent folder).

Notes on Bloom filters

- The Bloom filter is a space-efficient probabilistic structure. The converter builds a Bloom filter of all distinct locations found in the reducer output and saves it to `locations_bloom.pkl`.
- The Streamlit dashboard exposes a location lookup: if the Bloom filter says "present" the location is probably in the dataset (there is a small chance of a false positive); if it says "not present" then the location is definitely not in the dataset.

## Features

- Distributed processing of air quality data using Hadoop MapReduce
- Statistical analysis and visualization using R
- Memory-efficient data structure using Bloom filters
- Interactive web dashboard using Streamlit
- Comprehensive data visualization and analysis tools