import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# -------------------------------------------------
# PAGE CONFIG
# -------------------------------------------------
st.set_page_config(
    page_title="Airbnb Market Analysis",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------------------------------------
# THEME / CSS
# -------------------------------------------------
st.markdown("""
<style>
    .stApp { background-color: #0B1220; color: #E5E7EB; }
    [data-testid="stSidebar"] { background-color: #111C2F; }
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #17243A, #1C2D49);
        border: 1px solid #293D5C;
        padding: 18px 20px;
        border-radius: 14px;
    }
    [data-testid="stMetricLabel"] { color: #A9B8CC; }
    [data-testid="stMetricValue"] { color: #F8FAFC; }
    h1, h2, h3 { color: #F8FAFC !important; }
    .main-title { font-size: 34px; font-weight: 800; color: #F8FAFC; }
    .sub-title { color: #9FB0C8; font-size: 15px; margin-bottom: 20px; }
    div[data-testid="stFileUploader"] {
        background: #142238; border: 1px dashed #5276A5;
        padding: 15px; border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🏡 Airbnb Market Intelligence</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Explore listing distribution, pricing, room types and availability trends</div>',
    unsafe_allow_html=True
)

# -------------------------------------------------
# DATA LOADING AND CLEANING
# -------------------------------------------------
@st.cache_data(show_spinner="Reading and preparing your Airbnb data...")
def load_data(file):
    data = pd.read_csv(file, low_memory=False, dtype={"country code": "string"})

    # Standardise column names from the original Airbnb dataset
    data = data.rename(columns={
        "NAME": "Name",
        "host id": "host_id",
        "host name": "host_name",
        "neighbourhood group": "neighbourhood_group",
        "room type": "room_type",
        "Construction year": "Construction_year",
        "service fee": "service_fee",
        "minimum nights": "minimum_nights",
        "number of reviews": "number_of_reviews",
        "last review": "last_review",
        "reviews per month": "reviews_per_month",
        "review rate number": "review_rate_number",
        "calculated host listings count": "calculated_host_listings_count",
        "availability 365": "availability_365"
    })

    # Remove columns excluded in your notebook, if present
    drop_cols = ["id", "lat", "long", "country code", "house_rules"]
    data = data.drop(columns=drop_cols, errors="ignore")

    # Correct known neighbourhood group spelling variations
    if "neighbourhood_group" in data.columns:
        data["neighbourhood_group"] = data["neighbourhood_group"].replace({
            "brookln": "Brooklyn",
            "manhatan": "Manhattan"
        })

    # Convert currency columns
    for col in ["price", "service_fee"]:
        if col in data.columns:
            data[col] = pd.to_numeric(
                data[col].astype("string").str.replace(r"[$,]", "", regex=True),
                errors="coerce"
            )

    # Convert numeric columns safely
    numeric_cols = [
        "Construction_year", "minimum_nights", "number_of_reviews",
        "reviews_per_month", "review_rate_number",
        "calculated_host_listings_count", "availability_365"
    ]
    for col in numeric_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    # Convert dates and derive year/month
    if "last_review" in data.columns:
        data["last_review"] = pd.to_datetime(data["last_review"], errors="coerce")
        data.loc[data["last_review"] > pd.Timestamp.today(), "last_review"] = pd.NaT
        data["year"] = data["last_review"].dt.year
        data["Month"] = data["last_review"].dt.month

    # Fill missing values in the same general way as the notebook
    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]):
            median_value = data[col].median()
            data[col] = data[col].fillna(median_value if pd.notna(median_value) else 0)
        elif pd.api.types.is_datetime64_any_dtype(data[col]):
            pass
        else:
            data[col] = data[col].fillna("Unknown").astype(str)

    # Ensure expected text columns exist
    for col in ["Name", "host_name", "neighbourhood", "neighbourhood_group", "room_type"]:
        if col not in data.columns:
            data[col] = "Unknown"

    return data


# -------------------------------------------------
# UPLOAD DATASET
# -------------------------------------------------
st.sidebar.header("📂 Upload your dataset")
uploaded_file = st.sidebar.file_uploader(
    "Upload Airbnb_Open_Data.csv",
    type=["csv"],
    help="Upload the original Airbnb CSV file from your computer."
)

if uploaded_file is None:
    st.info("👈 Upload your Airbnb CSV file using the button in the sidebar to open the dashboard.")
    st.markdown("""
    **Your dataset stays out of GitHub.** Upload the CSV here whenever you open the app.

    Expected file: `Airbnb_Open_Data.csv`
    """)
    st.stop()

try:
    df = load_data(uploaded_file)
except Exception as e:
    st.error(f"Could not read this CSV file: {e}")
    st.stop()

if df.empty:
    st.error("The uploaded CSV contains no rows.")
    st.stop()

st.sidebar.success(f"Loaded {len(df):,} rows")
st.sidebar.caption(f"{len(df.columns)} columns")

# -------------------------------------------------
# SIDEBAR FILTERS
# -------------------------------------------------
st.sidebar.divider()
st.sidebar.header("🎛️ Dashboard Filters")

group_values = sorted(df["neighbourhood_group"].dropna().astype(str).unique())
selected_groups = st.sidebar.multiselect(
    "Neighbourhood Group",
    group_values,
    default=group_values
)

room_values = sorted(df["room_type"].dropna().astype(str).unique())
selected_rooms = st.sidebar.multiselect(
    "Room Type",
    room_values,
    default=room_values
)

filtered = df[
    df["neighbourhood_group"].astype(str).isin(selected_groups)
    & df["room_type"].astype(str).isin(selected_rooms)
].copy()

if filtered.empty:
    st.warning("No listings match the selected filters. Please change your filters.")
    st.stop()

# -------------------------------------------------
# KPI CARDS
# -------------------------------------------------
total_listings = filtered["Name"].nunique()
total_hosts = filtered["host_name"].nunique()
avg_price = filtered["price"].mean() if "price" in filtered else 0
avg_availability = filtered["availability_365"].mean() if "availability_365" in filtered else 0
total_reviews = filtered["number_of_reviews"].sum() if "number_of_reviews" in filtered else 0

st.subheader("📌 Market Overview")
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total Listings", f"{total_listings:,.0f}")
k2.metric("Average Price", f"${avg_price:,.2f}")
k3.metric("Total Hosts", f"{total_hosts:,.0f}")
k4.metric("Avg. Availability", f"{avg_availability:,.1f} days")
k5.metric("Total Reviews", f"{total_reviews:,.0f}")

st.caption(f"Showing {len(filtered):,} records after applying filters.")
st.divider()

# -------------------------------------------------
# PLOTLY COMMON STYLE
# -------------------------------------------------
BG = "#111C2F"
PLOT_BG = "#111C2F"
TEXT = "#E5E7EB"
GRID = "#293B55"
MAGMA = ["#30123B", "#4145AB", "#4675ED", "#39A2FC", "#1BCFD4",
         "#24E7A5", "#61FC6B", "#A4FC3B", "#D1E834", "#F9D057"]

def style_chart(fig, height=390):
    fig.update_layout(
        height=height,
        paper_bgcolor=BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=TEXT, family="Arial", size=12),
        title_font=dict(size=17, color="#F8FAFC"),
        margin=dict(l=20, r=20, t=65, b=35),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hoverlabel=dict(bgcolor="#1E3150", font_color="white")
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False)
    return fig

# -------------------------------------------------
# ROW 1: LISTINGS AND PRICES
# -------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("🏙️ Top 10 Neighbourhoods by Listings")
    top_neighbourhoods = (
        filtered["neighbourhood"].value_counts().head(10)
        .sort_values(ascending=True).reset_index()
    )
    top_neighbourhoods.columns = ["Neighbourhood", "Listings"]
    fig = px.bar(
        top_neighbourhoods, x="Listings", y="Neighbourhood",
        orientation="h", text="Listings",
        color="Listings", color_continuous_scale="Magma"
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(coloraxis_showscale=False)
    style_chart(fig, 430)
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("💰 Top 10 Neighbourhoods by Average Price")
    top_prices = (
        filtered.groupby("neighbourhood", as_index=False)["price"]
        .mean().nlargest(10, "price").sort_values("price")
    )
    fig = px.bar(
        top_prices, x="price", y="neighbourhood",
        orientation="h", text=top_prices["price"].map(lambda x: f"${x:,.0f}"),
        color="price", color_continuous_scale="Teal"
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title="Average Price ($)",
        yaxis_title="Neighbourhood"
    )
    style_chart(fig, 430)
    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# ROW 2: PRICE DISTRIBUTION AND ROOM TYPE
# -------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("📊 Price Distribution")
    price_data = filtered.loc[
        filtered["price"].notna() & (filtered["price"] > 0), "price"
    ]
    if not price_data.empty:
        # Limit the visual range to the 99th percentile so extreme outliers
        # do not hide the main distribution. Original values remain unchanged.
        p99 = price_data.quantile(0.99)
        visible_prices = price_data[price_data <= p99]
        fig = px.histogram(
            visible_prices, x="price", nbins=45,
            color_discrete_sequence=["#8B5CF6"],
            labels={"price": "Listing Price ($)", "count": "Number of Listings"}
        )
        fig.update_traces(
            marker_line_color="#C4B5FD",
            marker_line_width=0.5,
            hovertemplate="Price: $%{x:,.0f}<br>Listings: %{y:,}<extra></extra>"
        )
        fig.update_layout(
            xaxis_title="Listing Price ($)",
            yaxis_title="Number of Listings"
        )
        style_chart(fig, 400)
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Chart displays prices up to the 99th percentile (${p99:,.0f}) to keep the main distribution readable. Data is not deleted.")
    else:
        st.info("No positive price values available.")

with right:
    st.subheader("🛏️ Room Type Distribution")
    room_counts = (
        filtered["room_type"].value_counts()
        .rename_axis("Room Type").reset_index(name="Listings")
    )
    fig = px.pie(
        room_counts, names="Room Type", values="Listings",
        hole=0.55,
        color_discrete_sequence=["#8B5CF6", "#06B6D4", "#F59E0B", "#EC4899", "#22C55E"]
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate="%{label}<br>Listings: %{value:,}<br>Share: %{percent}<extra></extra>"
    )
    style_chart(fig, 400)
    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# ROW 3: AVAILABILITY TREND AND GROUP COMPARISON
# -------------------------------------------------
left, right = st.columns(2)

with left:
    st.subheader("📅 Average Availability by Year")
    if "year" in filtered.columns:
        valid = filtered[
            filtered["availability_365"].between(0, 365)
            & filtered["year"].notna()
        ]
        year_data = (
            valid.groupby("year", as_index=False)["availability_365"]
            .mean().sort_values("year")
        )
        if not year_data.empty:
            year_data["year"] = year_data["year"].astype(int).astype(str)
            fig = px.line(
                year_data, x="year", y="availability_365",
                markers=True, text=year_data["availability_365"].round(1),
                color_discrete_sequence=["#22D3EE"]
            )
            fig.update_traces(
                line=dict(width=3),
                marker=dict(size=9),
                hovertemplate="Year: %{x}<br>Average availability: %{y:.1f} days<extra></extra>"
            )
            fig.update_layout(
                xaxis_title="Year",
                yaxis_title="Average Available Days",
                yaxis_range=[0, 365]
            )
            style_chart(fig, 400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No valid year and availability records found.")
    else:
        st.info("The dataset does not contain a last review date.")

with right:
    st.subheader("🌆 Listings by Neighbourhood Group")
    group_counts = (
        filtered["neighbourhood_group"].value_counts()
        .rename_axis("Neighbourhood Group").reset_index(name="Listings")
    )
    fig = px.bar(
        group_counts, x="Neighbourhood Group", y="Listings",
        text="Listings",
        color="Neighbourhood Group",
        color_discrete_sequence=["#8B5CF6", "#06B6D4", "#F59E0B", "#EC4899", "#22C55E", "#60A5FA"]
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Number of Listings")
    style_chart(fig, 400)
    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# OPTIONAL DETAIL TABLE
# -------------------------------------------------
with st.expander("🔎 Explore the filtered dataset"):
    search_text = st.text_input("Search listings by name or neighbourhood")
    table = filtered.copy()
    if search_text:
        mask = (
            table["Name"].astype(str).str.contains(search_text, case=False, na=False)
            | table["neighbourhood"].astype(str).str.contains(search_text, case=False, na=False)
        )
        table = table[mask]

    preferred_cols = [
        "Name", "host_name", "neighbourhood_group", "neighbourhood",
        "room_type", "price", "number_of_reviews", "review_rate_number",
        "availability_365"
    ]
    show_cols = [c for c in preferred_cols if c in table.columns]
    st.dataframe(table[show_cols], use_container_width=True, height=350)

st.markdown("---")
st.caption("Airbnb Market Intelligence Dashboard • Built with Streamlit and Plotly")
