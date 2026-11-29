
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# =========================================================
# PAGE CONFIGURATION
# =========================================================
st.set_page_config(
    page_title="Airbnb Market Intelligence",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# PROFESSIONAL NAVY THEME
# =========================================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(145deg, #080F1D, #101C30, #0B1424);
    color: #E6EDF7;
}
[data-testid="stSidebar"] {
    background: #0D192B;
    border-right: 1px solid #263B57;
}
[data-testid="stMetric"] {
    background: linear-gradient(135deg, #14243A, #1B3450);
    border: 1px solid #31516F;
    padding: 18px;
    border-radius: 14px;
}
[data-testid="stMetricLabel"] {
    color: #A9B8CC;
}
[data-testid="stMetricValue"] {
    color: #F8FAFC;
}
h1, h2, h3 {
    color: #F8FAFC !important;
}
.main-title {
    font-size: 36px;
    font-weight: 800;
    letter-spacing: -0.8px;
    color: #F8FAFC;
}
.sub-title {
    color: #9FB0C8;
    font-size: 15px;
    margin-bottom: 20px;
}
div[data-testid="stFileUploader"] {
    background: #142238;
    border: 1px dashed #5276A5;
    padding: 15px;
    border-radius: 12px;
}
div[data-testid="stSelectbox"] {
    margin-bottom: 8px;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">🏡 Airbnb Market Intelligence</div>',
    unsafe_allow_html=True
)
st.markdown(
    '<div class="sub-title">An interactive analysis of Airbnb listings, pricing, '
    'hosts, customer preferences and market trends</div>',
    unsafe_allow_html=True
)

# =========================================================
# DATA LOADING AND CLEANING
# =========================================================
@st.cache_data(show_spinner="Preparing Airbnb data...")
def load_data(file):

    data = pd.read_csv(
        file,
        low_memory=False,
        dtype={"country code": "string"}
    )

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
        "calculated host listings count":
            "calculated_host_listings_count",
        "availability 365": "availability_365"
    })

    drop_cols = ["id", "lat", "long", "country code", "house_rules"]
    data = data.drop(columns=drop_cols, errors="ignore")

    if "neighbourhood_group" in data.columns:
        data["neighbourhood_group"] = (
            data["neighbourhood_group"]
            .replace({
                "brookln": "Brooklyn",
                "manhatan": "Manhattan"
            })
        )

    # Currency conversion
    for col in ["price", "service_fee"]:
        if col in data.columns:
            data[col] = pd.to_numeric(
                data[col].astype("string")
                .str.replace(r"[$,]", "", regex=True),
                errors="coerce"
            )

    # Numeric conversion
    numeric_cols = [
        "Construction_year",
        "minimum_nights",
        "number_of_reviews",
        "reviews_per_month",
        "review_rate_number",
        "calculated_host_listings_count",
        "availability_365"
    ]

    for col in numeric_cols:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    # Date conversion
    if "last_review" in data.columns:
        data["last_review"] = pd.to_datetime(
            data["last_review"], errors="coerce"
        )
        data.loc[
            data["last_review"] > pd.Timestamp.today(),
            "last_review"
        ] = pd.NaT

        data["year"] = data["last_review"].dt.year
        data["Month"] = data["last_review"].dt.month

    # Missing values
    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]):
            median_value = data[col].median()
            data[col] = data[col].fillna(
                median_value if pd.notna(median_value) else 0
            )

        elif pd.api.types.is_datetime64_any_dtype(data[col]):
            pass

        else:
            data[col] = data[col].fillna("Unknown").astype(str)

    # Ensure expected columns exist
    required_text_cols = [
        "Name", "host_name", "neighbourhood",
        "neighbourhood_group", "room_type"
    ]

    for col in required_text_cols:
        if col not in data.columns:
            data[col] = "Unknown"

    return data


# =========================================================
# SIDEBAR: DATA UPLOAD
# =========================================================
st.sidebar.header("📂 Dataset")

uploaded_file = st.sidebar.file_uploader(
    "Upload Airbnb_Open_Data.csv",
    type=["csv"]
)

if uploaded_file is None:
    st.info("👈 Upload your Airbnb CSV file from the sidebar to begin.")
    st.markdown("""
    ### Airbnb Market Intelligence

    Explore:
    - Listing distribution across neighbourhoods
    - Property pricing patterns
    - Availability trends
    - Host performance
    - Customer preferences
    - Reviews and ratings
    - Data quality and outliers
    """)
    st.stop()

try:
    df = load_data(uploaded_file)
except Exception as e:
    st.error(f"Could not read the CSV file: {e}")
    st.stop()

if df.empty:
    st.error("The uploaded dataset contains no records.")
    st.stop()

st.sidebar.success(f"Dataset loaded: {len(df):,} rows")
st.sidebar.caption(f"Total columns: {len(df.columns)}")


# =========================================================
# SIDEBAR: MULTI-PAGE NAVIGATION
# =========================================================
st.sidebar.divider()
st.sidebar.header("🧭 Dashboard Navigation")

pages = [
    "Executive Overview",
    "Location & Listings",
    "Pricing Analysis",
    "Availability Trends",
    "Host Analysis",
    "Customer Preferences",
    "Reviews & Ratings",
    "Outliers & Data Quality"
]

page = st.sidebar.radio(
    "Select Dashboard Page",
    pages
)


# =========================================================
# SIDEBAR: INTERACTIVE DROPDOWN FILTERS
# =========================================================
st.sidebar.divider()
st.sidebar.header("🎛️ Dashboard Filters")
st.sidebar.caption("Selections update the dashboard charts and KPIs.")

def dropdown_options(series):
    values = series.dropna().astype(str).unique().tolist()
    return ["All"] + sorted(values, key=str.casefold)


group_options = dropdown_options(df["neighbourhood_group"])

selected_group = st.sidebar.selectbox(
    "Neighbourhood Group",
    group_options
)

# Dynamic neighbourhood options based on group
group_scope = df.copy()

if selected_group != "All":
    group_scope = group_scope[
        group_scope["neighbourhood_group"].astype(str)
        == selected_group
    ]

room_options = dropdown_options(group_scope["room_type"])

selected_room = st.sidebar.selectbox(
    "Room Type",
    room_options
)

neighbourhood_options = dropdown_options(
    group_scope["neighbourhood"]
)

selected_neighbourhood = st.sidebar.selectbox(
    "Neighbourhood",
    neighbourhood_options
)

# Host verification dropdown
verification_col = next(
    (
        col for col in ["host_identity_verified"]
        if col in df.columns
    ),
    None
)

selected_verification = "All"

if verification_col:
    verification_options = dropdown_options(
        df[verification_col]
    )

    selected_verification = st.sidebar.selectbox(
        "Host Verification",
        verification_options
    )

# Year dropdown
year_options = ["All"]

if "year" in df.columns:
    valid_years = sorted(
        pd.to_numeric(df["year"], errors="coerce")
        .dropna()
        .astype(int)
        .unique()
        .tolist()
    )

    year_options += [str(y) for y in valid_years]

selected_year = st.sidebar.selectbox(
    "Review Year",
    year_options
)


# =========================================================
# APPLY FILTERS
# =========================================================
filtered = df.copy()

if selected_group != "All":
    filtered = filtered[
        filtered["neighbourhood_group"].astype(str)
        == selected_group
    ]

if selected_room != "All":
    filtered = filtered[
        filtered["room_type"].astype(str)
        == selected_room
    ]

if selected_neighbourhood != "All":
    filtered = filtered[
        filtered["neighbourhood"].astype(str)
        == selected_neighbourhood
    ]

if verification_col and selected_verification != "All":
    filtered = filtered[
        filtered[verification_col].astype(str)
        == selected_verification
    ]

if selected_year != "All":
    filtered = filtered[
        pd.to_numeric(filtered["year"], errors="coerce")
        == int(selected_year)
    ]

st.sidebar.caption(
    f"Matching records: {len(filtered):,} / {len(df):,}"
)

if filtered.empty:
    st.warning(
        "No records match these filters. Please change your dropdown selections."
    )
    st.stop()


# =========================================================
# COMMON COLOURS AND CHART STYLE
# =========================================================
BG = "#101C30"
PLOT_BG = "#101C30"
TEXT = "#E6EDF7"
GRID = "#263B57"

PALETTE = [
    "#38BDF8",
    "#818CF8",
    "#2DD4BF",
    "#FBBF24",
    "#F472B6",
    "#A78BFA",
    "#67E8F9"
]

def style_chart(fig, height=420):

    fig.update_layout(
        height=height,
        paper_bgcolor=BG,
        plot_bgcolor=PLOT_BG,
        font=dict(
            color=TEXT,
            family="Arial",
            size=12
        ),
        title_font=dict(
            size=18,
            color="#F8FAFC"
        ),
        margin=dict(
            l=25,
            r=25,
            t=65,
            b=40
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hoverlabel=dict(
            bgcolor="#172B45",
            bordercolor="#38BDF8",
            font_color="#F8FAFC",
            font_size=13
        )
    )

    fig.update_xaxes(
        gridcolor=GRID,
        zerolinecolor=GRID
    )

    fig.update_yaxes(
        gridcolor=GRID,
        zerolinecolor=GRID
    )

    return fig


# =========================================================
# COMMON KPI FUNCTION
# =========================================================
def show_kpis(data):

    total_listings = (
        data["Name"].nunique()
    )

    total_hosts = (
        data["host_id"].nunique()
        if "host_id" in data.columns
        else data["host_name"].nunique()
    )

    avg_price = (
        data["price"].mean()
        if "price" in data.columns else 0
    )

    avg_availability = (
        data["availability_365"].mean()
        if "availability_365" in data.columns else 0
    )

    total_reviews = (
        data["number_of_reviews"].sum()
        if "number_of_reviews" in data.columns else 0
    )

    k1, k2, k3, k4, k5 = st.columns(5)

    k1.metric("Total Listings", f"{total_listings:,.0f}")
    k2.metric("Average Price", f"${avg_price:,.2f}")
    k3.metric("Total Hosts", f"{total_hosts:,.0f}")
    k4.metric("Avg. Availability", f"{avg_availability:,.1f} days")
    k5.metric("Total Reviews", f"{total_reviews:,.0f}")


# =========================================================
# PAGE 1: EXECUTIVE OVERVIEW
# =========================================================
if page == "Executive Overview":

    st.title("📊 Executive Overview")
    st.caption(
        "A high-level summary of Airbnb market performance."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("🏙️ Top 10 Neighbourhoods by Listings")

        top_neighbourhoods = (
            filtered["neighbourhood"]
            .value_counts()
            .head(10)
            .sort_values()
            .reset_index()
        )

        top_neighbourhoods.columns = [
            "Neighbourhood", "Listings"
        ]

        fig = px.bar(
            top_neighbourhoods,
            x="Listings",
            y="Neighbourhood",
            orientation="h",
            text="Listings",
            color="Listings",
            color_continuous_scale=[
                "#312E81", "#4F46E5",
                "#0EA5E9", "#67E8F9"
            ]
        )

        fig.update_traces(
            textposition="outside",
            cliponaxis=False
        )

        fig.update_layout(coloraxis_showscale=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        st.subheader("💰 Average Price by Neighbourhood Group")

        group_price = (
            filtered.groupby(
                "neighbourhood_group",
                as_index=False
            )["price"].mean()
            .sort_values("price", ascending=False)
        )

        fig = px.bar(
            group_price,
            x="neighbourhood_group",
            y="price",
            text=group_price["price"].map(
                lambda x: f"${x:,.0f}"
            ),
            color="neighbourhood_group",
            color_discrete_sequence=PALETTE
        )

        fig.update_traces(textposition="outside")

        fig.update_layout(
            showlegend=False,
            xaxis_title="Neighbourhood Group",
            yaxis_title="Average Price ($)"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("🛏️ Room Type Distribution")

        room_counts = (
            filtered["room_type"]
            .value_counts()
            .rename_axis("Room Type")
            .reset_index(name="Listings")
        )

        fig = px.pie(
            room_counts,
            names="Room Type",
            values="Listings",
            hole=0.58,
            color_discrete_sequence=PALETTE
        )

        fig.update_traces(
            textinfo="percent+label",
            hovertemplate=(
                "%{label}<br>"
                "Listings: %{value:,}<br>"
                "Share: %{percent}<extra></extra>"
            )
        )

        st.plotly_chart(
            style_chart(fig, 400),
            use_container_width=True
        )

    with right:
        st.subheader("📈 Price Distribution")

        price_data = filtered[
            filtered["price"] > 0
        ]["price"]

        if not price_data.empty:

            p99 = price_data.quantile(0.99)

            visible_prices = price_data[
                price_data <= p99
            ]

            fig = px.histogram(
                visible_prices,
                x="price",
                nbins=45,
                color_discrete_sequence=["#38BDF8"]
            )

            fig.update_layout(
                xaxis_title="Listing Price ($)",
                yaxis_title="Number of Listings"
            )

            st.plotly_chart(
                style_chart(fig, 400),
                use_container_width=True
            )

            st.caption(
                f"Displayed up to the 99th percentile (${p99:,.0f}) "
                "to improve readability. Original data is unchanged."
            )


# =========================================================
# PAGE 2: LOCATION AND LISTINGS
# =========================================================
elif page == "Location & Listings":

    st.title("🏙️ Location & Listings")
    st.caption(
        "Explore where Airbnb properties are concentrated."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Top 10 Neighbourhoods by Listings")

        top = (
            filtered["neighbourhood"]
            .value_counts()
            .head(10)
            .sort_values()
            .reset_index()
        )

        top.columns = ["Neighbourhood", "Listings"]

        fig = px.bar(
            top,
            x="Listings",
            y="Neighbourhood",
            orientation="h",
            text="Listings",
            color="Listings",
            color_continuous_scale=[
                "#312E81", "#4F46E5",
                "#0EA5E9", "#67E8F9"
            ]
        )

        fig.update_traces(textposition="outside")
        fig.update_layout(coloraxis_showscale=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        st.subheader("Listings by Neighbourhood Group")

        counts = (
            filtered["neighbourhood_group"]
            .value_counts()
            .rename_axis("Group")
            .reset_index(name="Listings")
        )

        fig = px.pie(
            counts,
            names="Group",
            values="Listings",
            hole=0.5,
            color_discrete_sequence=PALETTE
        )

        fig.update_traces(
            textinfo="percent+label"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    st.subheader("Average Price Across Neighbourhoods")

    neighbourhood_price = (
        filtered.groupby(
            "neighbourhood",
            as_index=False
        )["price"].mean()
        .nlargest(15, "price")
        .sort_values("price")
    )

    fig = px.bar(
        neighbourhood_price,
        x="price",
        y="neighbourhood",
        orientation="h",
        text=neighbourhood_price["price"].map(
            lambda x: f"${x:,.0f}"
        ),
        color="price",
        color_continuous_scale="Teal"
    )

    fig.update_traces(textposition="outside")
    fig.update_layout(coloraxis_showscale=False)

    st.plotly_chart(
        style_chart(fig, 500),
        use_container_width=True
    )


# =========================================================
# PAGE 3: PRICING ANALYSIS
# =========================================================
elif page == "Pricing Analysis":

    st.title("💰 Pricing Analysis")
    st.caption(
        "Understand listing prices and pricing differences."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Price Distribution")

        prices = filtered[
            filtered["price"] > 0
        ]["price"]

        if not prices.empty:

            p99 = prices.quantile(0.99)

            fig = px.histogram(
                prices[prices <= p99],
                x="price",
                nbins=50,
                color_discrete_sequence=["#38BDF8"]
            )

            fig.update_layout(
                xaxis_title="Price ($)",
                yaxis_title="Number of Listings"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

    with right:
        st.subheader("Average Price by Room Type")

        room_price = (
            filtered.groupby(
                "room_type",
                as_index=False
            )["price"].mean()
            .sort_values("price", ascending=False)
        )

        fig = px.bar(
            room_price,
            x="room_type",
            y="price",
            text=room_price["price"].map(
                lambda x: f"${x:,.0f}"
            ),
            color="room_type",
            color_discrete_sequence=PALETTE
        )

        fig.update_traces(textposition="outside")
        fig.update_layout(showlegend=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    st.subheader("Neighbourhoods with Highest Average Prices")

    top_prices = (
        filtered.groupby(
            "neighbourhood",
            as_index=False
        )["price"].mean()
        .nlargest(15, "price")
        .sort_values("price")
    )

    fig = px.bar(
        top_prices,
        x="price",
        y="neighbourhood",
        orientation="h",
        color="price",
        color_continuous_scale=[
            "#123B53", "#0E7490",
            "#0891B2", "#22D3EE"
        ]
    )

    fig.update_layout(coloraxis_showscale=False)

    st.plotly_chart(
        style_chart(fig, 500),
        use_container_width=True
    )

    if "service_fee" in filtered.columns:
        st.subheader("Price vs Service Fee")

        fig = px.scatter(
            filtered,
            x="price",
            y="service_fee",
            color="room_type",
            hover_data=["Name", "neighbourhood"],
            color_discrete_sequence=PALETTE,
            opacity=0.65
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )


# =========================================================
# PAGE 4: AVAILABILITY TRENDS
# =========================================================
elif page == "Availability Trends":

    st.title("📅 Availability Trends")
    st.caption(
        "Explore listing availability and review-year patterns."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Availability Distribution")

        valid_availability = filtered[
            filtered["availability_365"].between(0, 365)
        ]

        fig = px.histogram(
            valid_availability,
            x="availability_365",
            nbins=35,
            color_discrete_sequence=["#2DD4BF"]
        )

        fig.update_layout(
            xaxis_title="Available Days",
            yaxis_title="Number of Listings"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        st.subheader("Average Availability by Room Type")

        availability_room = (
            valid_availability.groupby(
                "room_type",
                as_index=False
            )["availability_365"].mean()
        )

        fig = px.bar(
            availability_room,
            x="room_type",
            y="availability_365",
            color="room_type",
            color_discrete_sequence=PALETTE
        )

        fig.update_layout(
            showlegend=False,
            yaxis_title="Average Available Days"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    st.subheader("Average Availability by Review Year")

    if "year" in filtered.columns:

        year_data = (
            filtered[
                filtered["availability_365"].between(0, 365)
                & filtered["year"].notna()
            ]
            .groupby("year", as_index=False)
            ["availability_365"].mean()
            .sort_values("year")
        )

        if not year_data.empty:

            year_data["year"] = (
                year_data["year"].astype(int).astype(str)
            )

            fig = px.line(
                year_data,
                x="year",
                y="availability_365",
                markers=True,
                text=year_data["availability_365"].round(1),
                color_discrete_sequence=["#38BDF8"]
            )

            fig.update_traces(
                line=dict(width=3),
                marker=dict(size=9)
            )

            fig.update_layout(
                xaxis_title="Review Year",
                yaxis_title="Average Available Days",
                yaxis_range=[0, 365]
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )
        else:
            st.info("No valid year and availability records found.")


# =========================================================
# PAGE 5: HOST ANALYSIS
# =========================================================
elif page == "Host Analysis":

    st.title("👤 Host Analysis")
    st.caption(
        "Understand host activity, listing counts and verification."
    )

    show_kpis(filtered)

    st.divider()

    if "host_id" in filtered.columns:

        host_listings = (
            filtered.groupby("host_id")
            .agg(
                Host_Name=("host_name", "first"),
                Listings=("Name", "count")
            )
            .reset_index()
            .nlargest(10, "Listings")
            .sort_values("Listings")
        )

        st.subheader("Top 10 Hosts by Listing Count")

        fig = px.bar(
            host_listings,
            x="Listings",
            y="Host_Name",
            orientation="h",
            text="Listings",
            color="Listings",
            color_continuous_scale=[
                "#312E81", "#4F46E5",
                "#0EA5E9", "#67E8F9"
            ],
            hover_data=["host_id"]
        )

        fig.update_traces(textposition="outside")
        fig.update_layout(coloraxis_showscale=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    left, right = st.columns(2)

    with left:
        st.subheader("Host Verification Distribution")

        if verification_col:

            verification_counts = (
                filtered[verification_col]
                .value_counts()
                .rename_axis("Verification")
                .reset_index(name="Hosts")
            )

            fig = px.pie(
                verification_counts,
                names="Verification",
                values="Hosts",
                hole=0.55,
                color_discrete_sequence=PALETTE
            )

            fig.update_traces(
                textinfo="percent+label"
            )

            st.plotly_chart(
                style_chart(fig, 400),
                use_container_width=True
            )
        else:
            st.info("Host verification column is unavailable.")

    with right:
        st.subheader("Average Price by Host Verification")

        if verification_col:

            verification_price = (
                filtered.groupby(
                    verification_col,
                    as_index=False
                )["price"].mean()
            )

            fig = px.bar(
                verification_price,
                x=verification_col,
                y="price",
                color=verification_col,
                color_discrete_sequence=PALETTE
            )

            fig.update_layout(showlegend=False)

            st.plotly_chart(
                style_chart(fig, 400),
                use_container_width=True
            )


# =========================================================
# PAGE 6: CUSTOMER PREFERENCES
# =========================================================
elif page == "Customer Preferences":

    st.title("🛏️ Customer Preferences")
    st.caption(
        "Explore property types and customer review behaviour."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Room Type Popularity")

        room_counts = (
            filtered["room_type"]
            .value_counts()
            .rename_axis("Room Type")
            .reset_index(name="Listings")
        )

        fig = px.pie(
            room_counts,
            names="Room Type",
            values="Listings",
            hole=0.55,
            color_discrete_sequence=PALETTE
        )

        fig.update_traces(
            textinfo="percent+label"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    with right:
        st.subheader("Minimum Nights Distribution")

        nights = filtered[
            filtered["minimum_nights"].between(1, 365)
        ]

        fig = px.histogram(
            nights,
            x="minimum_nights",
            nbins=35,
            color_discrete_sequence=["#818CF8"]
        )

        fig.update_layout(
            xaxis_title="Minimum Nights",
            yaxis_title="Number of Listings"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    st.subheader("Reviews by Room Type")

    reviews_room = (
        filtered.groupby(
            "room_type",
            as_index=False
        )["number_of_reviews"].mean()
    )

    fig = px.bar(
        reviews_room,
        x="room_type",
        y="number_of_reviews",
        color="room_type",
        color_discrete_sequence=PALETTE
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="Average Number of Reviews"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )


# =========================================================
# PAGE 7: REVIEWS AND RATINGS
# =========================================================
elif page == "Reviews & Ratings":

    st.title("⭐ Reviews & Ratings")
    st.caption(
        "Analyse listing ratings and customer review activity."
    )

    show_kpis(filtered)

    st.divider()

    left, right = st.columns(2)

    with left:
        st.subheader("Rating Distribution")

        if "review_rate_number" in filtered.columns:

            rating_counts = (
                filtered["review_rate_number"]
                .value_counts()
                .sort_index()
                .rename_axis("Rating")
                .reset_index(name="Listings")
            )

            fig = px.bar(
                rating_counts,
                x="Rating",
                y="Listings",
                text="Listings",
                color="Rating",
                color_continuous_scale=[
                    "#312E81", "#4F46E5",
                    "#0EA5E9", "#2DD4BF"
                ]
            )

            fig.update_layout(coloraxis_showscale=False)

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

    with right:
        st.subheader("Reviews by Room Type")

        reviews_room = (
            filtered.groupby(
                "room_type",
                as_index=False
            )["number_of_reviews"].sum()
        )

        fig = px.bar(
            reviews_room,
            x="room_type",
            y="number_of_reviews",
            color="room_type",
            color_discrete_sequence=PALETTE
        )

        fig.update_layout(showlegend=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

    st.divider()

    st.subheader("Ratings vs Average Price")

    if "review_rate_number" in filtered.columns:

        rating_price = (
            filtered.groupby(
                "review_rate_number",
                as_index=False
            )["price"].mean()
        )

        fig = px.line(
            rating_price,
            x="review_rate_number",
            y="price",
            markers=True,
            color_discrete_sequence=["#38BDF8"]
        )

        fig.update_traces(
            line=dict(width=3),
            marker=dict(size=10)
        )

        fig.update_layout(
            xaxis_title="Review Rating",
            yaxis_title="Average Price ($)"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )


# =========================================================
# PAGE 8: OUTLIERS AND DATA QUALITY
# =========================================================
elif page == "Outliers & Data Quality":

    st.title("🔍 Outliers & Data Quality")
    st.caption(
        "Review unusual values and understand the quality of the dataset."
    )

    show_kpis(filtered)

    st.divider()

    st.subheader("Dataset Quality Summary")

    quality_cols = st.columns(3)

    quality_cols[0].metric(
        "Total Records",
        f"{len(filtered):,}"
    )

    quality_cols[1].metric(
        "Duplicate Rows",
        f"{filtered.duplicated().sum():,}"
    )

    quality_cols[2].metric(
        "Total Missing Values",
        f"{filtered.isna().sum().sum():,}"
    )

    st.divider()

    st.subheader("Price Outlier Analysis")

    price_data = filtered[
        filtered["price"].notna()
        & (filtered["price"] > 0)
    ]["price"]

    if not price_data.empty:

        q1 = price_data.quantile(0.25)
        q3 = price_data.quantile(0.75)
        iqr = q3 - q1

        lower_limit = q1 - 1.5 * iqr
        upper_limit = q3 + 1.5 * iqr

        outliers = price_data[
            (price_data < lower_limit)
            | (price_data > upper_limit)
        ]

        c1, c2, c3 = st.columns(3)

        c1.metric("Q1", f"${q1:,.2f}")
        c2.metric("Q3", f"${q3:,.2f}")
        c3.metric("Price Outliers", f"{len(outliers):,}")

        fig = px.box(
            filtered,
            y="price",
            color_discrete_sequence=["#38BDF8"],
            points="outliers"
        )

        fig.update_layout(
            yaxis_title="Listing Price ($)"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.caption(
            f"Outlier boundaries using the IQR method: "
            f"${lower_limit:,.2f} to ${upper_limit:,.2f}. "
            "Outliers are identified, not automatically deleted."
        )

    st.divider()

    st.subheader("Availability Outlier Analysis")

    availability = filtered["availability_365"]

    availability_outliers = filtered[
        ~availability.between(0, 365)
    ]

    c1, c2 = st.columns(2)

    c1.metric(
        "Invalid Availability Records",
        f"{len(availability_outliers):,}"
    )

    c2.metric(
        "Maximum Availability",
        f"{availability.max():,.0f} days"
    )

    fig = px.box(
        filtered,
        y="availability_365",
        color_discrete_sequence=["#2DD4BF"],
        points="outliers"
    )

    fig.update_layout(
        yaxis_title="Availability (Days)"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True
    )

    st.divider()

    st.subheader("Missing Values by Column")

    missing = (
        filtered.isna().sum()
        .reset_index()
    )

    missing.columns = ["Column", "Missing Values"]

    missing = missing[
        missing["Missing Values"] > 0
    ].sort_values(
        "Missing Values",
        ascending=True
    )

    if not missing.empty:

        fig = px.bar(
            missing,
            x="Missing Values",
            y="Column",
            orientation="h",
            color="Missing Values",
            color_continuous_scale=[
                "#312E81", "#4F46E5",
                "#0EA5E9", "#67E8F9"
            ]
        )

        fig.update_layout(coloraxis_showscale=False)

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )
    else:
        st.success(
            "No missing values found in the filtered dataset."
        )


# =========================================================
# FILTERED DATA EXPLORER
# =========================================================
st.divider()

with st.expander("🔎 Explore Filtered Dataset"):

    search_text = st.text_input(
        "Search by listing name or neighbourhood"
    )

    table = filtered.copy()

    if search_text:

        mask = (
            table["Name"].astype(str).str.contains(
                search_text,
                case=False,
                na=False
            )
            |
            table["neighbourhood"].astype(str).str.contains(
                search_text,
                case=False,
                na=False
            )
        )

        table = table[mask]

    preferred_cols = [
        "Name",
        "host_name",
        "neighbourhood_group",
        "neighbourhood",
        "room_type",
        "price",
        "number_of_reviews",
        "review_rate_number",
        "availability_365"
    ]

    show_cols = [
        col for col in preferred_cols
        if col in table.columns
    ]

    st.dataframe(
        table[show_cols],
        use_container_width=True,
        height=350
    )

    csv = table.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download Filtered Data",
        data=csv,
        file_name="airbnb_filtered_data.csv",
        mime="text/csv"
    )


# =========================================================
# FOOTER
# =========================================================
st.markdown("---")

st.caption(
    "Airbnb Market Intelligence Dashboard | "
    "Built with Streamlit, Pandas and Plotly"
)
