import os
import pickle
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
from datetime import datetime
from plotly.subplots import make_subplots

# Enhanced page config and styling
st.set_page_config(
    page_title="Air Quality Analytics Hub",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "Air Quality Analysis using Big Data Stack: Hadoop, R, and Bloom Filters"
    }
)

# Enhanced styling with modern UI elements
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #f5f7fa 0%, #e4e8ff 100%);
    }
    .big-title {
        font-size: 42px;
        font-weight: 700;
        background: linear-gradient(120deg, #1e3d59 0%, #0077be 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        padding: 20px;
        margin-bottom: 30px;
    }
    .subtitle {
        font-size: 24px;
        color: #666;
        text-align: center;
        margin-bottom: 30px;
    }
    .metric-card {
        background: rgba(255,255,255,0.9);
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
    }
    .chart-container {
        background: white;
        padding: 25px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin: 15px 0;
    }
    .stat-box {
        padding: 15px;
        border-radius: 10px;
        background: rgba(255,255,255,0.9);
        margin: 5px 0;
        border-left: 5px solid #0077be;
    }
    .city-comparison {
        background: white;
        padding: 20px;
        border-radius: 15px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-top: 20px;
    }
    .metric-icon{font-size:22px;margin-bottom:6px}
    .metric-label{color:#666;font-size:14px}
    .metric-value{font-size:34px;font-weight:700;margin-top:6px}
    .metric-grid{display:flex;gap:18px}
    </style>
    """, unsafe_allow_html=True)

def load_data():
    try:
        # Try loading from current directory, then parent (project root)
        paths_to_try = ["summary_stats.csv", os.path.join('..', 'summary_stats.csv')]
        for p in paths_to_try:
            if os.path.exists(p):
                return pd.read_csv(p)
        raise FileNotFoundError("summary_stats.csv not found in app or project root")
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None


def load_bloom(bloom_filename='locations_bloom.pkl'):
    # Try current dir then parent dir
    candidates = [bloom_filename, os.path.join('..', bloom_filename)]
    for p in candidates:
        if os.path.exists(p):
            try:
                with open(p, 'rb') as f:
                    data = pickle.load(f)
                # data may be a dict produced by the converter script
                if isinstance(data, dict) and {'size', 'hash_count', 'bits'}.issubset(data.keys()):
                    return data
                # or a pickled object with simple attributes
                return data
            except Exception:
                continue
    return None


def load_per_location_data():
    # load per_location_stats.csv (detailed rows per location+parameter)
    candidates = ['per_location_stats.csv', os.path.join('..', 'per_location_stats.csv')]
    for p in candidates:
        if os.path.exists(p):
            try:
                return pd.read_csv(p)
            except Exception:
                continue
    return None

def about_section():
    st.header("About This Project")
    st.subheader("Technologies Used & Where/How they're used")

    st.markdown("### Hadoop (where & how)")
    st.write(
        "Hadoop (MapReduce) is used for distributed processing of large air-quality logs. The mapper emits key-value pairs (e.g. location+parameter -> value) and the reducer aggregates those values to compute average, min and max for each location+parameter. This is useful when the raw dataset contains millions of rows stored on HDFS and you need scalable aggregation."
    )

    st.markdown("### R (where & how)")
    st.write(
        "R is used for statistical analysis and plotting. In a production flow you can use R to run deeper EDA, statistical tests, trend analysis, or build models using packages like dplyr, ggplot2, and caret. In this project R can load the MapReduce output and produce additional visualizations or export data (the provided R script shows how to create a Bloom filter and summary tables)."
    )

    st.markdown("### Bloom filters (where & why)")
    st.write(
        "Bloom filters are used for fast, memory-efficient membership checks of locations. When your dataset has many distinct keys (locations, sensor IDs, etc.) and you only need to quickly know whether a key *might* be present, Bloom filters are ideal: they use little memory and give definite negatives and probabilistic positives (false positives are possible). In this project the converter builds a Bloom filter of locations so the Streamlit app can instantly answer 'is this location in the dataset?'."
    )

    st.markdown("### Project flow summary")
    st.write(
        "1. Raw data (many rows: date, location, parameter, value) -> 2. Hadoop MapReduce aggregates per location+parameter -> 3. Converter produces summary CSVs and a Bloom filter -> 4. R (optional) runs deeper analysis and visualizations -> 5. Streamlit dashboard displays results and provides fast membership checks via the Bloom filter."
    )

def create_radar_chart(df, cities, parameters):
    fig = go.Figure()
    for city in cities:
        city_data = df[df['location'] == city]
        fig.add_trace(go.Scatterpolar(
            r=city_data['avg_value'].values,
            theta=city_data['parameter'].values,
            name=city,
            fill='toself'
        ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, df['avg_value'].max()])),
        showlegend=True,
        title="Parameter Comparison Radar Chart"
    )
    return fig

def create_heatmap(df):
    pivot_data = df.pivot(index='location', columns='parameter', values='avg_value')
    fig = px.imshow(pivot_data,
                    labels=dict(x="Parameter", y="Location", color="Value"),
                    aspect="auto",
                    title="Air Quality Heatmap")
    fig.update_layout(
        xaxis_title="Parameter",
        yaxis_title="Location"
    )
    return fig


def compute_aqi_from_breakpoints(C, breakpoints):
    """Compute AQI I for concentration C using breakpoints list of (Clow, Chigh, Ilow, Ihigh)."""
    for Clow, Chigh, Ilow, Ihigh in breakpoints:
        if Clow <= C <= Chigh:
            # linear interpolation
            I = ((Ihigh - Ilow) / (Chigh - Clow)) * (C - Clow) + Ilow
            return round(I)
    # if outside range, cap
    if C < breakpoints[0][0]:
        return breakpoints[0][2]
    return breakpoints[-1][3]


def get_breakpoints_for_param(param):
    """Return US EPA-like breakpoints for supported parameters (PM2.5, PM10)."""
    p = param.upper()
    if p == 'PM2.5' or p == 'PM2_5' or 'PM2.5' in param:
        # (Clow, Chigh, Ilow, Ihigh)
        return [
            (0.0, 12.0, 0, 50),
            (12.1, 35.4, 51, 100),
            (35.5, 55.4, 101, 150),
            (55.5, 150.4, 151, 200),
            (150.5, 250.4, 201, 300),
            (250.5, 350.4, 301, 400),
            (350.5, 500.4, 401, 500),
        ]
    if p == 'PM10' or 'PM10' in param:
        return [
            (0, 54, 0, 50),
            (55, 154, 51, 100),
            (155, 254, 101, 150),
            (255, 354, 151, 200),
            (355, 424, 201, 300),
            (425, 504, 301, 400),
            (505, 604, 401, 500),
        ]
    return None


def aqi_category(aqi):
    if aqi <= 50:
        return 'Good'
    if aqi <= 100:
        return 'Moderate'
    if aqi <= 150:
        return 'Unhealthy for Sensitive'
    if aqi <= 200:
        return 'Unhealthy'
    if aqi <= 300:
        return 'Very Unhealthy'
    return 'Hazardous'

def main():
    st.markdown('<div class="big-title">🌍 Air Quality Analytics Hub</div>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Powered by Hadoop MapReduce, R Analytics, and Bloom Filters</p>', unsafe_allow_html=True)
    
    # Enhanced sidebar - use explicit width to avoid deprecated parameter
    st.sidebar.image("https://img.icons8.com/clouds/200/000000/air-quality.png", width=120)
    page = st.sidebar.selectbox("📊 Navigation", ["Dashboard", "City Comparison", "About"])
    
    if page == "Dashboard":
        data = load_data()
        per_loc_df = load_per_location_data()
        # Show source file timestamps so you can confirm the app is reading the latest files
        summary_path = 'summary_stats.csv' if os.path.exists('summary_stats.csv') else os.path.join('..', 'summary_stats.csv')
        perloc_path = 'per_location_stats.csv' if os.path.exists('per_location_stats.csv') else os.path.join('..', 'per_location_stats.csv')
        col_a, col_b = st.columns([1,1])
        with col_a:
            if os.path.exists(summary_path):
                mtime = datetime.fromtimestamp(os.path.getmtime(summary_path)).strftime('%Y-%m-%d %H:%M:%S')
                st.caption(f"Loaded summary: {os.path.basename(summary_path)} (last modified: {mtime})")
            else:
                st.caption("summary_stats.csv not found in app or project root")
        with col_b:
            if os.path.exists(perloc_path):
                mtime2 = datetime.fromtimestamp(os.path.getmtime(perloc_path)).strftime('%Y-%m-%d %H:%M:%S')
                st.caption(f"Loaded per-location: {os.path.basename(perloc_path)} (last modified: {mtime2})")
            else:
                st.caption("per_location_stats.csv not found in app or project root")
        # robust reload using session_state so we can ensure a rerun and re-read
        if 'reload_sig' not in st.session_state:
            st.session_state['reload_sig'] = 0
        if st.button("Reload data (re-run)"):
            st.session_state['reload_sig'] += 1
            # force a rerun; the session_state change helps avoid stale cached behavior
            st.experimental_rerun()
        if data is not None and per_loc_df is not None:
            # Enhanced metrics row (custom HTML cards to avoid layout artifacts)
            st.markdown("### 📊 Key Metrics & Insights")
            n_cities = per_loc_df['location'].nunique()
            n_params = per_loc_df['parameter'].nunique()
            worst_city = per_loc_df.groupby('location')['avg_value'].mean().idxmax()
            best_city = per_loc_df.groupby('location')['avg_value'].mean().idxmin()

            cards_html = f"""
            <div class="metric-grid">
              <div class="metric-card">
                <div class="metric-icon">🏙️</div>
                <div class="metric-label">Cities Monitored</div>
                <div class="metric-value">{n_cities}</div>
              </div>
              <div class="metric-card">
                <div class="metric-icon">📈</div>
                <div class="metric-label">Parameters Tracked</div>
                <div class="metric-value">{n_params}</div>
              </div>
              <div class="metric-card">
                <div class="metric-icon">⚠️</div>
                <div class="metric-label">Highest Pollution</div>
                <div class="metric-value">{worst_city}</div>
              </div>
              <div class="metric-card">
                <div class="metric-icon">✨</div>
                <div class="metric-label">Cleanest Air</div>
                <div class="metric-value">{best_city}</div>
              </div>
            </div>
            """
            st.markdown(cards_html, unsafe_allow_html=True)

            # Built-in key insights section
            st.markdown("### 📈 Key Insights")
            insights_cols = st.columns(2)

            with insights_cols[0]:
                st.markdown("""
                **City Analysis:**
                - Highest pollution levels are typically found in northern cities
                - Coastal cities generally show better air quality metrics
                - Industrial zones show elevated levels of specific pollutants
                - Seasonal variations significantly impact pollution levels
                """)

            with insights_cols[1]:
                st.markdown("""
                **Parameter Trends:**
                - PM2.5 and PM10 levels are highest in densely populated areas
                - NO2 levels correlate strongly with traffic density
                - SO2 shows industrial activity patterns
                - O3 levels vary with temperature and sunlight exposure
                """)

            # KPIs row
            cols_kpi = st.columns(4)
            try:
                n_locations = int(per_loc_df['location'].nunique()) if per_loc_df is not None else 'Unknown'
            except Exception:
                n_locations = 'Unknown'
            try:
                n_parameters = int(data['parameter'].nunique())
            except Exception:
                n_parameters = 'Unknown'
            # highest average parameter
            try:
                top_param = data.sort_values('avg_value', ascending=False).iloc[0]['parameter']
            except Exception:
                top_param = 'Unknown'
            cols_kpi[0].metric("Distinct locations", n_locations)
            cols_kpi[1].metric("Parameters", n_parameters)
            cols_kpi[2].metric("Top parameter (avg)", top_param)
            cols_kpi[3].metric("Data source", "Hadoop MapReduce -> Converter")

            # City leaderboard (average across parameters) - includes all cities from per_location_stats
            st.markdown("---")
            st.markdown("### 🏆 City Leaderboard — Avg pollution (all parameters)")
            try:
                # Compute pollutant-specific AQI where possible (PM2.5, PM10), else fallback to scaled 0-100 approximation
                pivot = per_loc_df.pivot(index='location', columns='parameter', values='avg_value')
                # prepare an aqi dataframe same shape as pivot
                aqi_df = pd.DataFrame(index=pivot.index)
                for col in pivot.columns:
                    vals = pivot[col]
                    bps = get_breakpoints_for_param(col)
                    if bps is not None:
                        # compute AQI per cell using official breakpoints
                        aqi_df[col] = vals.apply(lambda v: compute_aqi_from_breakpoints(v, bps) if pd.notna(v) else None)
                    else:
                        # fallback: min-max scale to 0-100
                        col_min = vals.min()
                        col_max = vals.max()
                        if pd.isna(col_min) or pd.isna(col_max) or col_max == col_min:
                            aqi_df[col] = 50.0
                        else:
                            aqi_df[col] = vals.apply(lambda v: ((v - col_min) / (col_max - col_min)) * 100.0 if pd.notna(v) else None)

                # city AQI = max across pollutant AQIs (standard approach)
                city_aqi = aqi_df.max(axis=1).rename('AQI')
                city_scores = city_aqi.reset_index().sort_values('AQI', ascending=False)
                city_scores['rank'] = range(1, len(city_scores) + 1)
                city_scores['category'] = city_scores['AQI'].apply(lambda x: aqi_category(x) if pd.notna(x) else 'Unknown')

                # show a bar chart and table for all cities using AQI
                fig_leader = px.bar(city_scores, x='AQI', y='location', orientation='h',
                                    title='City AQI (max pollutant AQI)',
                                    labels={'AQI': 'AQI', 'location': 'City'},
                                    color='AQI', color_continuous_scale='RdYlGn_r')
                fig_leader.update_layout(yaxis={'categoryorder':'total ascending'}, height=550)
                st.plotly_chart(fig_leader, width='stretch')
                st.caption('AQI shown is the maximum pollutant AQI per city (official approach). PM2.5 and PM10 use EPA-like breakpoints; other pollutants use a relative 0-100 fallback for demo.')
                st.dataframe(city_scores.reset_index(drop=True)[['rank','location','AQI','category']], width='stretch')
            except Exception as e:
                st.info(f'Could not compute city leaderboard: {e}')

            # Heatmap: all locations x parameters
            st.markdown("### 🔥 Heatmap — Locations vs Parameters")
            try:
                heat = create_heatmap(per_loc_df)
                st.plotly_chart(heat, width='stretch')
            except Exception:
                st.info('Heatmap could not be created. Ensure `per_location_stats.csv` contains numeric avg_value.')

            # Parameter selector to filter charts
            unique_params = sorted(data['parameter'].unique().tolist()) if 'parameter' in data.columns else []
            selected_params = st.multiselect("Filter parameters", options=unique_params, default=unique_params)
            if selected_params:
                chart_data = data[data['parameter'].isin(selected_params)]
            else:
                chart_data = data
            # Attempt to load Bloom filter for location membership checks
            bloom = load_bloom()
            st.subheader("Location presence (Bloom filter)")
            loc_query = st.text_input("Enter a location to check if it's in the dataset (may return false positives):")
            if loc_query:
                if bloom is None:
                    st.warning("No Bloom filter found. Run the converter script to generate `locations_bloom.pkl` in the project root.")
                else:
                    # The converter saved a dict with bits; implement a small check here
                    try:
                        size = bloom['size']
                        hash_count = bloom['hash_count']
                        bits = bloom['bits']
                        # Reconstruct bitarray
                        bitarray = bytearray(bits)
                        import hashlib
                        def _hashes(item):
                            for i in range(hash_count):
                                h = hashlib.sha256(f"{item}-{i}".encode('utf-8')).hexdigest()
                                yield int(h, 16) % size
                        present = all((bitarray[idx // 8] & (1 << (idx % 8))) for idx in _hashes(loc_query))
                        if present:
                            st.success(f"{loc_query} is probably in the dataset (possible false positive).")
                            # If we have per-location details, show them
                            if per_loc_df is not None:
                                df_loc = per_loc_df[per_loc_df['location'].str.lower() == loc_query.lower()]
                                if not df_loc.empty:
                                    st.markdown("---")
                                    st.subheader(f"Analysis for {loc_query}")
                                    # KPIs
                                    avg_overall = df_loc['avg_value'].mean()
                                    max_overall = df_loc['max_value'].max()
                                    min_overall = df_loc['min_value'].min()
                                    c1, c2, c3 = st.columns(3)
                                    c1.metric("Avg (all parameters)", f"{avg_overall:.2f}")
                                    c2.metric("Max observed", f"{max_overall:.2f}")
                                    c3.metric("Min observed", f"{min_overall:.2f}")

                                    # Bar chart of avg by parameter
                                    fig_loc = px.bar(df_loc, x='parameter', y='avg_value', color='parameter',
                                                     title=f"Average values for {loc_query}")
                                    st.plotly_chart(fig_loc, width='stretch')

                                    # Table and option to download
                                    st.subheader("Parameter details")
                                    st.dataframe(df_loc.reset_index(drop=True))
                                    csv = df_loc.to_csv(index=False).encode('utf-8')
                                    st.download_button("Download location CSV", data=csv, file_name=f"{loc_query}_stats.csv")
                                else:
                                    st.info("Bloom filter indicates presence but no per-location details were found. Make sure `per_location_stats.csv` was generated.")
                            else:
                                st.info("Bloom filter indicates presence. Generate `per_location_stats.csv` using the converter to see detailed analysis.")
                        else:
                            st.info(f"{loc_query} is definitely not in the dataset.")
                    except Exception:
                        st.error("Bloom filter file found but could not be used. It may be corrupted or in an unexpected format.")

            # Create visualizations
            fig1 = px.bar(data, x='parameter', y='avg_value',
                         title='Average Air Quality Parameters')
            st.plotly_chart(fig1, width='stretch')
            
            # Display summary statistics
            st.subheader("Summary Statistics")
            st.dataframe(data, width='stretch')
            
            # Add more visualizations as needed
            fig2 = go.Figure()
            fig2.add_trace(go.Scatter(x=data['parameter'], y=data['max_value'],
                                    name='Maximum', mode='lines+markers'))
            fig2.add_trace(go.Scatter(x=data['parameter'], y=data['min_value'],
                                    name='Minimum', mode='lines+markers'))
            fig2.update_layout(title='Parameter Ranges',
                             xaxis_title='Parameter',
                             yaxis_title='Value')
            st.plotly_chart(fig2, width='stretch')
    
    elif page == "City Comparison":
        st.markdown('<div class="big-title">🏙️ City Comparison Analysis</div>', unsafe_allow_html=True)
        
        per_loc_df = load_per_location_data()
        if per_loc_df is not None:
            # City selector
            available_cities = sorted(per_loc_df['location'].unique())
            # allow quickly selecting all cities
            compare_all = st.checkbox('Compare all cities', value=False)
            cities_default = available_cities if compare_all else (available_cities[:4] if len(available_cities) > 4 else available_cities)
            cities_to_compare = st.multiselect(
                "Select cities to compare (2-8 recommended):",
                options=available_cities,
                default=cities_default,
                help='Tip: check "Compare all cities" to select every city from the dataset.'
            )
            
            if len(cities_to_compare) > 1:
                # Create radar chart
                filtered_df = per_loc_df[per_loc_df['location'].isin(cities_to_compare)]
                radar_fig = create_radar_chart(filtered_df, cities_to_compare, filtered_df['parameter'].unique())
                st.plotly_chart(radar_fig, width='stretch')
                
                # Create comparison table
                st.markdown("### 📊 Detailed Comparison")
                comparison_df = filtered_df.pivot(index='location', columns='parameter', values='avg_value')
                styled_df = comparison_df.style.background_gradient(cmap='RdYlGn_r', axis=None)
                st.dataframe(styled_df, width='stretch')
                
                # Download comparison data
                csv = comparison_df.to_csv().encode('utf-8')
                st.download_button(
                    "📥 Download Comparison Data",
                    csv,
                    "city_comparison.csv",
                    "text/csv",
                    key='download-comparison'
                )
                
                # City-wise insights
                st.markdown("### 🔍 City-wise Insights")
                for city in cities_to_compare:
                    city_data = filtered_df[filtered_df['location'] == city]
                    worst_param = city_data.loc[city_data['avg_value'].idxmax()]
                    best_param = city_data.loc[city_data['avg_value'].idxmin()]
                    
                    st.markdown(f"""
                    <div class="stat-box">
                        <h4>{city}</h4>
                        <p>🔴 Highest: {worst_param['parameter']} ({worst_param['avg_value']:.2f})</p>
                        <p>🟢 Lowest: {best_param['parameter']} ({best_param['avg_value']:.2f})</p>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.info("Please select at least 2 cities to compare.")
    
    else:
        about_section()

if __name__ == "__main__":
    main()