import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="AI Parking Intelligence Dashboard",
    page_icon="🚗",
    layout="wide"
)

# =========================
# LOAD DATA
# =========================

hotspots = pd.read_csv("processed_hotspots.csv")
violations = pd.read_csv("processed_violations.csv")

# =========================
# TITLE
# =========================

st.title("🚗 AI Parking Intelligence Dashboard")
st.markdown(
    """
    Detecting illegal parking hotspots and enabling targeted enforcement
    using clustering and risk-based prioritization.
    """
)

# =========================
# FILTERS
# =========================

st.sidebar.header("Filters")

priority_options = ["All"] + sorted(
    hotspots["priority"].dropna().unique().tolist()
)

selected_priority = st.sidebar.selectbox(
    "Priority Level",
    priority_options
)

if selected_priority == "All":
    filtered_hotspots = hotspots.copy()
else:
    filtered_hotspots = hotspots[
        hotspots["priority"] == selected_priority
    ]

# =========================
# KPI CARDS
# =========================

st.subheader("Key Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Violations",
        f"{len(violations):,}"
    )

with col2:
    st.metric(
        "Total Hotspots",
        len(filtered_hotspots)
    )

with col3:
    st.metric(
        "Critical Hotspots",
        (
            filtered_hotspots["priority"] == "Critical"
        ).sum()
    )

with col4:
    top_station = (
        filtered_hotspots
        .groupby("police_station")["violations"]
        .sum()
        .idxmax()
    )

    st.metric(
        "Top Police Station",
        top_station
    )

# =========================
# DOWNLOAD REPORT
# =========================

st.download_button(
    label="📥 Download Hotspot Report",
    data=filtered_hotspots.to_csv(index=False),
    file_name="hotspot_report.csv",
    mime="text/csv"
)

# =========================
# TOP HOTSPOTS TABLE
# =========================

st.subheader("Top Parking Hotspots")

top_hotspots = (
    filtered_hotspots
    .sort_values(
        "violations",
        ascending=False
    )
    .head(10)
)

display_df = top_hotspots[
    [
        "location",
        "police_station",
        "violations",
        "share_pct",
        "peak_hour",
        "peak_day",
        "priority"
    ]
].rename(
    columns={
        "location": "Location",
        "police_station": "Police Station",
        "violations": "Violations",
        "share_pct": "Share (%)",
        "peak_hour": "Peak Hour",
        "peak_day": "Peak Day",
        "priority": "Priority"
    }
)

st.dataframe(
    display_df,
    use_container_width=True
)

# =========================
# HOTSPOT MAP
# =========================

st.subheader("🗺️ Parking Hotspot Map")

m = folium.Map(
    location=[12.97, 77.59],
    zoom_start=11
)

for _, row in filtered_hotspots.iterrows():

    if row["priority"] == "Critical":
        color = "red"
    elif row["priority"] == "High":
        color = "orange"
    elif row["priority"] == "Medium":
        color = "blue"
    else:
        color = "green"

    folium.CircleMarker(
        location=[row["lat"], row["lon"]],
        radius=max(
            5,
            min(row["share_pct"], 20)
        ),
        color=color,
        fill=True,
        fill_opacity=0.7,
        popup=f"""
        <b>{row['location']}</b><br>
        Police Station: {row['police_station']}<br>
        Violations: {row['violations']:,}<br>
        Share: {row['share_pct']:.2f}%<br>
        Peak Hour: {int(row['peak_hour'])}:00<br>
        Peak Day: {row['peak_day']}<br>
        Priority: {row['priority']}
        """
    ).add_to(m)

st_folium(
    m,
    width=1200,
    height=600
)

st.markdown(
    """
    🔴 Critical &nbsp;&nbsp;
    🟠 High &nbsp;&nbsp;
    🔵 Medium &nbsp;&nbsp;
    🟢 Low
    """
)

# =========================
# TOP HOTSPOTS CHART
# =========================

st.subheader("Top 10 Hotspots by Violations")

chart_df = (
    filtered_hotspots
    .sort_values(
        "violations",
        ascending=False
    )
    .head(10)
    .set_index("police_station")
)

st.bar_chart(chart_df["violations"])


# =========================
# AI RECOMMENDATIONS
# =========================

st.subheader("🤖 AI Enforcement Recommendations")

def generate_recommendation(row):

    if row["priority"] == "Critical":
        return (
            f"Deploy dedicated enforcement teams at "
            f"{row['police_station']} during "
            f"{int(row['peak_hour'])}:00 hrs on "
            f"{row['peak_day']}."
        )

    elif row["priority"] == "High":
        return (
            f"Increase patrol frequency around "
            f"{row['police_station']} during peak periods."
        )

    elif row["priority"] == "Medium":
        return (
            f"Schedule targeted monitoring during "
            f"identified peak hours."
        )

    return (
        f"Periodic monitoring recommended for "
        f"{row['police_station']}."
    )

filtered_hotspots["recommendation"] = (
    filtered_hotspots.apply(
        generate_recommendation,
        axis=1
    )
)

top_recommendations = (
    filtered_hotspots
    .sort_values(
        "share_pct",
        ascending=False
    )
    .head(10)
)

for _, row in top_recommendations.iterrows():

    st.info(
        f"""
📍 {row['location']}

🚓 Police Station: {row['police_station']}

⚠️ Priority: {row['priority']}

💡 Recommendation:
{row['recommendation']}
"""
    )

# =========================
# POLICE STATION ANALYTICS
# =========================

st.subheader("Police Station Violation Distribution")

station_df = (
    filtered_hotspots
    .groupby("police_station")["violations"]
    .sum()
    .sort_values(ascending=False)
    .head(15)
)

st.bar_chart(station_df)

# =========================
# EXECUTIVE SUMMARY
# =========================

st.subheader("📋 Executive Summary")

top3_share = (
    filtered_hotspots
    .sort_values(
        "share_pct",
        ascending=False
    )
    .head(3)["share_pct"]
    .sum()
)

top_hotspot = (
    filtered_hotspots
    .sort_values(
        "share_pct",
        ascending=False
    )
    .iloc[0]
)

st.success(
    f"""
Top 3 hotspots account for {top3_share:.2f}% of all parking violations.

Highest-risk hotspot:
{top_hotspot['police_station']}
({top_hotspot['share_pct']:.2f}% share).

Primary enforcement focus should be on Critical hotspots,
especially during night and early-morning peak periods.

AI Components Used:
• DBSCAN clustering for hotspot detection
• Risk-based hotspot prioritization
• Automated enforcement recommendation engine
"""
)