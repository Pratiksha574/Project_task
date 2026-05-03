# =========================================================
# 📡 GNSS MONITORING SYSTEM (STREAMLIT DASHBOARD)
# =========================================================
# This application:
# - Loads GNSS station CSV data
# - Filters by station + date
# - Computes water level using a datum reference
# - Shows:
#     📊 Animated water level graph
#     🗺 Station map view
#     ⚠ Status alert (rising/stable)
# =========================================================


import io
import os
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# =========================================================
# ⚙️ CONFIGURATION
# =========================================================
# Datum is reference height used to calculate water level
DATUM = 600.0

# Folder where uploaded data is stored locally
DATA_FOLDER = "./gnss_data"


# =========================================================
# 🖥 STREAMLIT PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="GNSS Monitoring System",
    page_icon="📡",
    layout="wide"
)


# =========================================================
# 🎨 UI STYLING (DO NOT CHANGE VISUAL DESIGN)
# =========================================================
st.markdown("""
<style>

.main {
    background-color: #0b1220;
    color: #e5e7eb;
}

.block-container {
    padding-top: 1.2rem;
}

section[data-testid="stSidebar"] {
    background-color: #111827;
}

section[data-testid="stSidebar"] * {
    color: #e5e7eb !important;
}

div[data-testid="stButton"] > button {
    background-color: #2563eb;
    color: white;
    border-radius: 8px;
    font-weight: 600;
    padding: 0.55rem 1.2rem;
}

div[data-testid="stButton"] > button:hover {
    background-color: #1d4ed8;
}

h1, h2, h3 {
    color: #f9fafb;
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 📁 DATA HANDLING FUNCTIONS
# =========================================================

def save_file(file_bytes, name):
    """
    Save uploaded file locally for record keeping
    """
    os.makedirs(DATA_FOLDER, exist_ok=True)
    with open(os.path.join(DATA_FOLDER, name), "wb") as f:
        f.write(file_bytes)


def load_csv(file_bytes):
    """
    Load and clean GNSS CSV data
    Expected columns:
    station, date, time, latitude, longitude, height
    """

    try:
        df = pd.read_csv(io.BytesIO(file_bytes))

        # Normalize column names
        df.columns = [c.strip().lower() for c in df.columns]

        # Create datetime column from date + time
        df["datetime"] = pd.to_datetime(
            df["date"].astype(str) + " " + df["time"].astype(str),
            dayfirst=True,
            errors="coerce"
        )

        # Ensure numeric types
        df["height"] = pd.to_numeric(df["height"], errors="coerce")
        df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
        df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")

        # Clean station names
        df["station"] = df["station"].astype(str).str.strip().str.lower()

        # Remove invalid rows
        df = df.dropna(subset=["datetime", "height"])

        return df.sort_values("datetime")

    except Exception as e:
        st.error(f"CSV Error: {e}")
        return None


def filter_df(df, station, chosen_date):
    """
    Filter dataset by station and selected date
    """
    return df[
        (df["station"] == station.lower()) &
        (df["datetime"].dt.date == chosen_date)
    ].copy()


def add_water_level(df):
    """
    Compute water level using:
        water_level = height - DATUM
    """
    df = df.copy()
    df["water_level"] = df["height"] - DATUM
    return df


# =========================================================
# 📊 GRAPH FUNCTION (ANIMATED WATER LEVEL)
# =========================================================
def make_graph(df):

    df = df.sort_values("datetime")

    fig = go.Figure()

    frames = []

    # Build animation frames step-by-step
    for i in range(1, len(df) + 1):
        frames.append(go.Frame(
            data=[go.Scatter(
                x=df["datetime"][:i],
                y=df["water_level"][:i],
                mode="lines",
                line=dict(color="#38bdf8", width=3),
                fill="tozeroy",
                fillcolor="rgba(56, 189, 248, 0.20)",
            )]
        ))

    # Base trace (empty initially)
    fig.add_trace(go.Scatter(
        x=[],
        y=[],
        mode="lines",
        line=dict(color="#38bdf8", width=3),
        fill="tozeroy",
        fillcolor="rgba(56, 189, 248, 0.20)",
    ))

    fig.frames = frames

    # Layout settings
    fig.update_layout(
        title="Water Level Variation Over Time",

        paper_bgcolor="white",
        plot_bgcolor="white",

        font=dict(color="#111827"),

        xaxis=dict(title="Time", gridcolor="#e5e7eb"),
        yaxis=dict(title="Water Level (m)", gridcolor="#e5e7eb"),

        updatemenus=[
            dict(
                type="buttons",
                showactive=False,
                buttons=[
                    dict(
                        label="Play Animation",
                        method="animate",
                        args=[None, {
                            "frame": {"duration": 120, "redraw": True},
                            "fromcurrent": True
                        }]
                    )
                ]
            )
        ],

        margin=dict(t=50, l=10, r=10, b=10),
    )

    return fig


# =========================================================
#  MAP FUNCTION
# =========================================================
def make_map(df):

    fig = go.Figure()

    fig.add_trace(go.Scattermap(
        lat=df["latitude"],
        lon=df["longitude"],
        mode="markers",

        marker=dict(
            size=12,
            color="#38bdf8"
        ),

        text=df["station"].str.upper(),

        hovertemplate="<b>Station:</b> %{text}<extra></extra>"
    ))

    fig.update_layout(
        map=dict(
            style="carto-positron",
            center=dict(
                lat=df["latitude"].mean(),
                lon=df["longitude"].mean()
            ),
            zoom=12
        ),
        margin=dict(t=0, l=0, r=0, b=0),
        height=600
    )

    return fig


# =========================================================
#  SIDEBAR NAVIGATION
# =========================================================
with st.sidebar:
    st.markdown("### GNSS Monitoring System")
    st.caption("Data Visualization Dashboard")
    st.divider()

    page = st.radio(
        "Navigation",
        ["Input Data", "Graph View", "Map View"]
    )


# =========================================================
# 📦 SESSION STATE CHECK
# =========================================================
has_data = "df" in st.session_state


# =========================================================
# INPUT PAGE (UPLOAD + PROCESS DATA)
# =========================================================
if page == "Input Data":

    st.title("Input Data")

    uploaded = st.file_uploader("Upload GNSS CSV", type=["csv"])

    if uploaded:
        st.success("File uploaded successfully")

    col1, col2 = st.columns(2)
    station = col1.text_input("Station Name")
    chosen_date = col2.date_input("Date", value=date.today())

    run = st.button("Run Analysis")

    if run:
            # =========================================================
        # 🧾 SHOW USER INPUT SUMMARY (HORIZONTAL)
        # =========================================================
        st.markdown("### Selected Input")

        col1, col2 = st.columns(2)

        col1.metric("Station", station.upper())
        col2.metric("Date", str(chosen_date))



        if not uploaded:
            st.warning("Please upload a file")
            st.stop()

        raw = uploaded.read()

        # Save file locally
        save_file(raw, uploaded.name)

        # Load and clean CSV
        df = load_csv(raw)
        if df is None:
            st.stop()

        # Filter data
        df = filter_df(df, station, chosen_date)

        if df.empty:
            st.warning("No data found")
            st.stop()

        # Compute water level
        df = add_water_level(df)

        # Store in session
        st.session_state["df"] = df
        st.session_state["station"] = station
        st.session_state["date"] = chosen_date

        st.success("Analysis completed")

        # Metrics
        wl = df["water_level"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Max", f"{wl.max():.2f}")
        c2.metric("Avg", f"{wl.mean():.2f}")
        c3.metric("Min", f"{wl.min():.2f}")

        st.dataframe(df, use_container_width=True)


# =========================================================
# GRAPH PAGE 
# =========================================================
elif page == "Graph View":

    st.title("Water Level Graph")

    if not has_data:
        st.info("Run analysis first")

    else:
        df = st.session_state["df"]

        # Show animated graph
        st.plotly_chart(make_graph(df), use_container_width=True)

        # =====================================================
        #  ALERT SYSTEM 
        # =====================================================
        st.markdown("### Status")

        wl = df["water_level"]
        latest = wl.iloc[-1]

        if latest < 1.5:
            color = "#22c55e"
            text = "Water level is stable"
            blink = ""
        else:
            color = "#ef4444"
            text = "Water level is rising"
            blink = "fast-blink"

        st.markdown(f"""
        <style>
        @keyframes blink {{
            50% {{ opacity: 0.2; }}
        }}

        .fast-blink {{
            animation: blink 0.6s infinite;
        }}

        .alert-row {{
            display:flex;
            align-items:center;
            gap:12px;
            font-size:16px;
            font-weight:600;
            color:#f9fafb;
            margin-top:8px;
        }}

        .dot {{
            width:12px;
            height:12px;
            border-radius:50%;
            background:{color};
            box-shadow: 0 0 10px {color};
        }}
        </style>

        <div class="alert-row">
            <div class="dot {blink}"></div>
            <div style="color:{color}; font-weight:700;">
                {text}
            </div>
        </div>
        """, unsafe_allow_html=True)


# =========================================================
#  MAP PAGE
# =========================================================
elif page == "Map View":

    st.title("Spatial View")

    if not has_data:
        st.info("Run analysis first")
    else:
        df = st.session_state["df"]
        st.plotly_chart(make_map(df), use_container_width=True)
