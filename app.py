
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import re

# ============================================================
# 1. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Airbnb Analytics Dashboard",
    page_icon="🏡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# 2. COLOUR THEME AND CSS
# ============================================================

NAVY = "#10172A"
CARD = "#19243B"
MAGMA = "Magma"
TEAL = "Teal"
CREST = "Cividis"
ROCKET = "Rocket"

st.markdown("""
<style>

.stApp {
    background-color: #10172A;
    color: #F5F5F5;
}

[data-testid="stSidebar"] {
    background-color: #151F35;
    border-right: 1px solid #293956;
}

h1, h2, h3 {
    color: #FFFFFF !important;
}

p, label, span {
    color: #E5E7EB;
}

div[data-testid="stMetric"] {
    background-color: #19243B;
    border: 1px solid #30415F;
    padding: 18px;
    border-radius: 12px;
}

div[data-testid="stMetricLabel"] {
    color: #AEBBD0;
}

div[data-testid="stMetricValue"] {
    color: #FFFFFF;
}

div[data-testid="stExpander"] {
    background-color: #19243B;
    border-radius: 10px;
    border: 1px solid #30415F;
}

.stSelectbox, .stMultiSelect {
    color: white;
}

div[data-baseweb="select"] {
    background-color: #19243B;
}

.stButton button {
    background-color: #E55063;
    color: white;
    border-radius: 8px;
    border: none;
}

.stButton button:hover {
    background-color: #F06C7C;
    color: white;
}

hr {
    border-color: #30415F;
}

.insight {
    background-color: #19243B;
    border-left: 4px solid #E55063;
    padding: 14px;
    border-radius: 8px;
    margin: 10px 0 20px 0;
}

.small-note {
    color: #AEBBD0;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# 3. TITLE
# ============================================================

st.markdown(
    "<h1 style='text-align:center;'>🏡 Airbnb Analytics Dashboard</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;color:#AEBBD0;'>"
    "Explore Airbnb listings, pricing, hosts, reviews and availability"
    "</p>",
    unsafe_allow_html=True
)


# ============================================================
# 4. DATA UPLOAD
# ============================================================

st.sidebar.title("🏡 Airbnb Explorer")

uploaded_file = st.sidebar.file_uploader(
    "Upload Airbnb CSV Dataset",
    type=["csv"]
)

if uploaded_file is None:
    st.markdown("""
    <div style="
        background-color:#19243B;
        padding:35px;
        border-radius:15px;
        text-align:center;
        border:1px solid #30415F;">
        <h2>Welcome to Airbnb Analytics</h2>
        <p>Upload your Airbnb CSV file using the sidebar to explore the dashboard.</p>
        <h1>🏙️ 🏠 🏡</h1>
    </div>
    """, unsafe_allow_html=True)

    st.stop()


# ============================================================
# 5. LOAD DATA
# ============================================================

@st.cache_data(show_spinner="Loading and preparing your Airbnb dataset...")
def load_data(file):

    try:
        data = pd.read_csv(
            file,
            low_memory=False,
            on_bad_lines="skip"
        )
    except UnicodeDecodeError:
        file.seek(0)
        data = pd.read_csv(
            file,
            encoding="latin1",
            low_memory=False,
            on_bad_lines="skip"
        )

    # Standardise column names
    data.columns = data.columns.str.strip()

    rename_columns = {
        "NAME": "Name",
        "host id": "host_id",
        "host name": "host_name",
        "neighbourhood group": "neighbourhood_group",
        "neighbourhood": "neighbourhood",
        "room type": "room_type",
        "Construction year": "Construction_year",
        "service fee": "service_fee",
        "minimum nights": "minimum_nights",
        "number of reviews": "number_of_reviews",
        "last review": "last_review",
        "reviews per month": "reviews_per_month",
        "review rate number": "review_rate_number",
        "calculated host listings count": "calculated_host_listings_count",
        "availability 365": "availability_365",
        "host_identity_verified": "host_identity_verified"
    }

    data = data.rename(columns=rename_columns)

    # Clean currency columns
    for col in ["price", "service_fee"]:
        if col in data.columns:
            data[col] = (
                data[col]
                .astype(str)
                .str.replace(r"[$,]", "", regex=True)
                .str.strip()
            )
            data[col] = pd.to_numeric(data[col], errors="coerce")

    # Convert numeric columns
    numeric_columns = [
        "host_id",
        "Construction_year",
        "minimum_nights",
        "number_of_reviews",
        "reviews_per_month",
        "review_rate_number",
        "calculated_host_listings_count",
        "availability_365"
    ]

    for col in numeric_columns:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col], errors="coerce")

    # Convert date
    if "last_review" in data.columns:
        data["last_review"] = pd.to_datetime(
            data["last_review"],
            errors="coerce"
        )

        data["year"] = data["last_review"].dt.year
        data["month"] = data["last_review"].dt.month_name()

    # Correct known neighbourhood spelling variations
    if "neighbourhood_group" in data.columns:
        data["neighbourhood_group"] = (
            data["neighbourhood_group"]
            .astype("string")
            .str.strip()
            .replace({
                "brookln": "Brooklyn",
                "manhatan": "Manhattan"
            })
        )

    # Standardise text categories without replacing missing values
    for col in [
        "room_type",
        "neighbourhood",
        "host_identity_verified"
    ]:
        if col in data.columns:
            data[col] = data[col].astype("string").str.strip()

    return data


df = load_data(uploaded_file)


# ============================================================
# 6. CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [
    "neighbourhood_group",
    "neighbourhood",
    "room_type",
    "price",
    "availability_365"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    st.error(
        "These required columns are missing: "
        + ", ".join(missing_columns)
    )
    st.stop()


# ============================================================
# 7. HELPER FUNCTIONS
# ============================================================

def chart_layout(fig, height=430):

    fig.update_layout(
        height=height,
        paper_bgcolor="#19243B",
        plot_bgcolor="#19243B",
        font=dict(
            color="#F5F5F5",
            family="Arial"
        ),
        title=dict(
            font=dict(size=18, color="white")
        ),
        margin=dict(l=35, r=25, t=65, b=45),
        hoverlabel=dict(
            bgcolor="#253653",
            font_color="white"
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )

    fig.update_xaxes(
        gridcolor="#30415F",
        zerolinecolor="#30415F"
    )

    fig.update_yaxes(
        gridcolor="#30415F",
        zerolinecolor="#30415F"
    )

    return fig


def show_chart(fig, height=430):

    fig = chart_layout(fig, height)

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": True,
            "scrollZoom": True,
            "displaylogo": False,
            "toImageButtonOptions": {
                "format": "png",
                "filename": "airbnb_chart",
                "scale": 2
            }
        }
    )


def insight(message):

    st.markdown(
        f'<div class="insight">💡 {message}</div>',
        unsafe_allow_html=True
    )


def building_bar_chart(
    data,
    category_col,
    value_col,
    title,
    height=450
):

    data = data.sort_values(
        value_col,
        ascending=True
    ).copy()

    labels = data[category_col].astype(str).tolist()
    values = data[value_col].astype(float).tolist()

    max_value = max(values) if values else 1

    if max_value <= 0:
        max_value = 1

    colors = px.colors.sample_colorscale(
        "Magma",
        [v / max_value for v in values]
    )

    fig = go.Figure()

    # Building body
    fig.add_trace(go.Bar(
        x=labels,
        y=values,
        width=0.68,
        marker=dict(
            color=colors,
            line=dict(
                color="#FEC287",
                width=1.5
            )
        ),
        text=[f"{v:,.0f}" for v in values],
        textposition="outside",
        cliponaxis=False,
        hovertemplate=
            "<b>%{x}</b><br>Listings: %{y:,.0f}<extra></extra>"
    ))

    # Rooftops
    fig.add_trace(go.Scatter(
        x=labels,
        y=[v + max_value * 0.035 for v in values],
        mode="markers",
        marker=dict(
            symbol="triangle-up",
            size=19,
            color="#FEC287",
            line=dict(
                color="#FFF0D5",
                width=1
            )
        ),
        hoverinfo="skip",
        showlegend=False
    ))

    # Windows
    window_x = []
    window_y = []

    for label, value in zip(labels, values):
        for fraction in [0.20, 0.40, 0.60, 0.80]:
            window_x.append(label)
            window_y.append(value * fraction)

    fig.add_trace(go.Scatter(
        x=window_x,
        y=window_y,
        mode="markers",
        marker=dict(
            symbol="square",
            size=5,
            color="#FFE8A3",
            line=dict(
                color="#FFF6D8",
                width=0.5
            )
        ),
        hoverinfo="skip",
        showlegend=False
    ))

    fig.update_layout(
        title=title,
        showlegend=False,
        bargap=0.28,
        xaxis_title="",
        yaxis_title="Number of Listings"
    )

    fig.update_yaxes(
        range=[0, max_value * 1.18]
    )

    return fig


def safe_mean(data, col):

    if col not in data.columns:
        return 0

    return data[col].mean()


def safe_sum(data, col):

    if col not in data.columns:
        return 0

    return data[col].sum()


def has_data(data, col):

    return col in data.columns and data[col].notna().any()


# ============================================================
# 8. SIDEBAR DROPDOWN FILTERS
# ============================================================

st.sidebar.divider()
st.sidebar.subheader("🎛️ Dashboard Filters")


def get_options(column):

    return sorted(
        df[column].dropna().astype(str).unique().tolist()
    )


groups = get_options("neighbourhood_group")
rooms = get_options("room_type")

with st.sidebar.expander(
    "Refine Your Analysis",
    expanded=True
):

    selected_groups = st.multiselect(
        "Neighbourhood Group",
        groups,
        default=groups,
        key="groups"
    )

    selected_rooms = st.multiselect(
        "Room Type",
        rooms,
        default=rooms,
        key="rooms"
    )

    neighbourhood_options = sorted(
        df.loc[
            df["neighbourhood_group"].astype(str).isin(
                selected_groups
            ),
            "neighbourhood"
        ].dropna().astype(str).unique().tolist()
    )

    selected_neighbourhoods = st.multiselect(
        "Neighbourhood",
        neighbourhood_options,
        default=[],
        key="neighbourhoods"
    )

    if has_data(df, "host_identity_verified"):

        verification_options = get_options(
            "host_identity_verified"
        )

        selected_verification = st.multiselect(
            "Host Verification",
            verification_options,
            default=verification_options,
            key="verification"
        )
    else:
        selected_verification = []

    price_filter = st.selectbox(
        "Price Range",
        [
            "All Prices",
            "Under $100",
            "$100 - $250",
            "$250 - $500",
            "$500+"
        ]
    )

    availability_filter = st.selectbox(
        "Availability",
        [
            "All Availability",
            "0 - 30 Days",
            "31 - 90 Days",
            "91 - 180 Days",
            "181 - 365 Days"
        ]
    )

    rating_filter = st.selectbox(
        "Review Rating",
        [
            "All Ratings",
            "1 - 2",
            "2 - 3",
            "3 - 4",
            "4 - 5"
        ]
    )


# ============================================================
# 9. APPLY FILTERS
# ============================================================

filtered = df[
    df["neighbourhood_group"].astype(str).isin(
        selected_groups
    )
    &
    df["room_type"].astype(str).isin(
        selected_rooms
    )
].copy()

if selected_neighbourhoods:

    filtered = filtered[
        filtered["neighbourhood"].astype(str).isin(
            selected_neighbourhoods
        )
    ]

if selected_verification and has_data(
    filtered,
    "host_identity_verified"
):

    filtered = filtered[
        filtered["host_identity_verified"].astype(str).isin(
            selected_verification
        )
    ]

# Price filters
if price_filter == "Under $100":
    filtered = filtered[filtered["price"] < 100]

elif price_filter == "$100 - $250":
    filtered = filtered[
        filtered["price"].between(100, 250)
    ]

elif price_filter == "$250 - $500":
    filtered = filtered[
        filtered["price"].between(250, 500)
    ]

elif price_filter == "$500+":
    filtered = filtered[
        filtered["price"] >= 500
    ]

# Availability filters
if availability_filter == "0 - 30 Days":
    filtered = filtered[
        filtered["availability_365"].between(0, 30)
    ]

elif availability_filter == "31 - 90 Days":
    filtered = filtered[
        filtered["availability_365"].between(31, 90)
    ]

elif availability_filter == "91 - 180 Days":
    filtered = filtered[
        filtered["availability_365"].between(91, 180)
    ]

elif availability_filter == "181 - 365 Days":
    filtered = filtered[
        filtered["availability_365"].between(181, 365)
    ]

# Rating filters
if has_data(filtered, "review_rate_number"):

    if rating_filter == "1 - 2":
        filtered = filtered[
            filtered["review_rate_number"].between(1, 2)
        ]

    elif rating_filter == "2 - 3":
        filtered = filtered[
            (filtered["review_rate_number"] > 2)
            & (filtered["review_rate_number"] <= 3)
        ]

    elif rating_filter == "3 - 4":
        filtered = filtered[
            (filtered["review_rate_number"] > 3)
            & (filtered["review_rate_number"] <= 4)
        ]

    elif rating_filter == "4 - 5":
        filtered = filtered[
            (filtered["review_rate_number"] > 4)
            & (filtered["review_rate_number"] <= 5)
        ]


st.sidebar.caption(
    f"Showing {len(filtered):,} of {len(df):,} listings"
)


# ============================================================
# 10. EMPTY DATA CHECK
# ============================================================

if filtered.empty:

    st.warning(
        "No listings match the selected filters. "
        "Please change your dropdown selections."
    )
    st.stop()


# ============================================================
# 11. DASHBOARD NAVIGATION
# ============================================================

st.sidebar.divider()
st.sidebar.subheader("📊 Dashboard Pages")

page = st.sidebar.selectbox(
    "Select Analysis",
    [
        "Executive Overview",
        "Location & Listings",
        "Pricing Analysis",
        "Availability Trends",
        "Host Analysis",
        "Customer Preferences",
        "Reviews & Ratings",
        "Data Quality"
    ]
)


# ============================================================
# 12. EXECUTIVE OVERVIEW
# ============================================================

if page == "Executive Overview":

    st.title("📊 Executive Overview")

    st.caption(
        "A quick overview of Airbnb's listing market."
    )

    total_listings = len(filtered)

    avg_price = safe_mean(
        filtered,
        "price"
    )

    avg_availability = safe_mean(
        filtered,
        "availability_365"
    )

    total_hosts = (
        filtered["host_id"].nunique()
        if "host_id" in filtered.columns
        else 0
    )

    total_reviews = safe_sum(
        filtered,
        "number_of_reviews"
    )

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric(
        "Total Listings",
        f"{total_listings:,}"
    )

    c2.metric(
        "Average Price",
        f"${avg_price:,.2f}"
    )

    c3.metric(
        "Avg Availability",
        f"{avg_availability:,.1f} days"
    )

    c4.metric(
        "Total Hosts",
        f"{total_hosts:,}"
    )

    c5.metric(
        "Total Reviews",
        f"{total_reviews:,.0f}"
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("🏙️ Top 10 Neighbourhoods")

        top = (
            filtered["neighbourhood"]
            .value_counts()
            .head(10)
            .reset_index()
        )

        top.columns = [
            "Neighbourhood",
            "Listings"
        ]

        show_chart(
            building_bar_chart(
                top,
                "Neighbourhood",
                "Listings",
                "Top Neighbourhoods by Listings"
            )
        )

    with col2:

        st.subheader("🏠 Room Type Distribution")

        room = (
            filtered["room_type"]
            .value_counts()
            .reset_index()
        )

        room.columns = [
            "Room Type",
            "Listings"
        ]

        fig = px.pie(
            room,
            names="Room Type",
            values="Listings",
            hole=0.55,
            color_discrete_sequence=[
                "#E55063",
                "#FFB86B",
                "#6C8EF5",
                "#35B6A4"
            ],
            title="Distribution of Room Types"
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        show_chart(fig)

    col3, col4 = st.columns(2)

    with col3:

        st.subheader("💰 Average Price by Room Type")

        if has_data(filtered, "price"):

            price_room = (
                filtered.groupby("room_type")["price"]
                .mean()
                .reset_index()
            )

            fig = px.bar(
                price_room,
                x="room_type",
                y="price",
                color="price",
                color_continuous_scale=TEAL,
                title="Average Price by Room Type",
                text_auto=".2f"
            )

            show_chart(fig)

    with col4:

        st.subheader("📍 Listings by Borough")

        borough = (
            filtered["neighbourhood_group"]
            .value_counts()
            .reset_index()
        )

        borough.columns = [
            "Borough",
            "Listings"
        ]

        show_chart(
            building_bar_chart(
                borough,
                "Borough",
                "Listings",
                "Listings Across Boroughs"
            )
        )

    if total_listings > 0:

        top_area = (
            filtered["neighbourhood"]
            .value_counts()
        )

        if len(top_area):

            insight(
                f"{top_area.index[0]} has the highest number "
                f"of listings in the currently selected data."
            )


# ============================================================
# 13. LOCATION AND LISTINGS
# ============================================================

elif page == "Location & Listings":

    st.title("📍 Location & Listings")

    st.caption(
        "Explore where Airbnb properties are concentrated."
    )

    col1, col2 = st.columns(2)

    with col1:

        top = (
            filtered["neighbourhood"]
            .value_counts()
            .head(15)
            .reset_index()
        )

        top.columns = [
            "Neighbourhood",
            "Listings"
        ]

        show_chart(
            building_bar_chart(
                top,
                "Neighbourhood",
                "Listings",
                "Top 15 Neighbourhoods by Listings",
                500
            )
        )

    with col2:

        borough = (
            filtered["neighbourhood_group"]
            .value_counts()
            .reset_index()
        )

        borough.columns = [
            "Borough",
            "Listings"
        ]

        show_chart(
            building_bar_chart(
                borough,
                "Borough",
                "Listings",
                "Listings by Borough"
            )
        )

    st.subheader("🏠 Room Types Across Neighbourhoods")

    room_area = (
        filtered.groupby(
            ["neighbourhood_group", "room_type"]
        )
        .size()
        .reset_index(name="Listings")
    )

    fig = px.bar(
        room_area,
        x="neighbourhood_group",
        y="Listings",
        color="room_type",
        barmode="group",
        color_discrete_sequence=[
            "#E55063",
            "#FFB86B",
            "#6C8EF5",
            "#35B6A4"
        ],
        title="Room Type Distribution Across Boroughs"
    )

    show_chart(fig, 480)

    st.subheader("📋 Neighbourhood Listing Summary")

    summary = (
        filtered.groupby("neighbourhood")
        .agg(
            Total_Listings=("Name", "count")
            if "Name" in filtered.columns
            else ("neighbourhood", "size"),
            Average_Price=("price", "mean")
        )
        .reset_index()
        .sort_values(
            "Total_Listings",
            ascending=False
        )
        .head(20)
    )

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 14. PRICING ANALYSIS
# ============================================================

elif page == "Pricing Analysis":

    st.title("💰 Pricing Analysis")

    st.caption(
        "Understand Airbnb pricing patterns and differences."
    )

    price_data = filtered[
        filtered["price"].notna()
        & (filtered["price"] >= 0)
    ].copy()

    if price_data.empty:

        st.warning("No valid price data available.")

    else:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Average Price",
            f"${price_data['price'].mean():,.2f}"
        )

        c2.metric(
            "Median Price",
            f"${price_data['price'].median():,.2f}"
        )

        c3.metric(
            "Maximum Price",
            f"${price_data['price'].max():,.2f}"
        )

        col1, col2 = st.columns(2)

        with col1:

            avg_area = (
                price_data.groupby("neighbourhood")["price"]
                .mean()
                .nlargest(10)
                .reset_index()
            )

            fig = px.bar(
                avg_area,
                x="price",
                y="neighbourhood",
                orientation="h",
                color="price",
                color_continuous_scale=TEAL,
                title="Top 10 Neighbourhoods by Average Price"
            )

            show_chart(fig)

        with col2:

            fig = px.histogram(
                price_data[
                    price_data["price"]
                    <= price_data["price"].quantile(0.99)
                ],
                x="price",
                nbins=40,
                color_discrete_sequence=["#E55063"],
                title="Price Distribution (up to 99th percentile)"
            )

            show_chart(fig)

        col3, col4 = st.columns(2)

        with col3:

            room_price = (
                price_data.groupby("room_type")["price"]
                .mean()
                .reset_index()
            )

            fig = px.bar(
                room_price,
                x="room_type",
                y="price",
                color="price",
                color_continuous_scale=CREST,
                title="Average Price by Room Type",
                text_auto=".2f"
            )

            show_chart(fig)

        with col4:

            if has_data(price_data, "service_fee"):

                fig = px.scatter(
                    price_data,
                    x="price",
                    y="service_fee",
                    color="room_type",
                    color_discrete_sequence=[
                        "#E55063",
                        "#FFB86B",
                        "#6C8EF5",
                        "#35B6A4"
                    ],
                    title="Price vs Service Fee",
                    opacity=0.6
                )

                show_chart(fig)

        insight(
            "The price distribution is displayed separately from "
            "the extreme upper tail to make the main price pattern "
            "easier to inspect. Original values are not deleted."
        )


# ============================================================
# 15. AVAILABILITY TRENDS
# ============================================================

elif page == "Availability Trends":

    st.title("📅 Availability Trends")

    st.caption(
        "Explore listing availability and review-date patterns."
    )

    availability_data = filtered[
        filtered["availability_365"].notna()
    ].copy()

    if availability_data.empty:

        st.warning("No availability information available.")

    else:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Average Availability",
            f"{availability_data['availability_365'].mean():.1f} days"
        )

        c2.metric(
            "Minimum Availability",
            f"{availability_data['availability_365'].min():.0f} days"
        )

        c3.metric(
            "Maximum Availability",
            f"{availability_data['availability_365'].max():.0f} days"
        )

        col1, col2 = st.columns(2)

        with col1:

            fig = px.histogram(
                availability_data,
                x="availability_365",
                nbins=35,
                color_discrete_sequence=["#35B6A4"],
                title="Availability Distribution"
            )

            show_chart(fig)

        with col2:

            valid_availability = availability_data[
                availability_data["availability_365"].between(0, 365)
            ]

            if not valid_availability.empty:

                availability_area = (
                    valid_availability.groupby("neighbourhood")[
                        "availability_365"
                    ]
                    .mean()
                    .nlargest(10)
                    .reset_index()
                )

                fig = px.bar(
                    availability_area,
                    x="availability_365",
                    y="neighbourhood",
                    orientation="h",
                    color="availability_365",
                    color_continuous_scale=CREST,
                    title="Top 10 Neighbourhoods by Average Availability"
                )

                show_chart(fig)

        if has_data(filtered, "year"):

            year_data = (
                filtered.dropna(subset=["year"])
                .groupby("year")
                .size()
                .reset_index(name="Listings")
            )

            fig = px.line(
                year_data,
                x="year",
                y="Listings",
                markers=True,
                color_discrete_sequence=["#E55063"],
                title="Listings by Last Review Year"
            )

            show_chart(fig)

        if has_data(filtered, "month"):

            month_order = [
                "January", "February", "March",
                "April", "May", "June",
                "July", "August", "September",
                "October", "November", "December"
            ]

            month_data = (
                filtered["month"]
                .value_counts()
                .reindex(month_order)
                .dropna()
                .reset_index()
            )

            month_data.columns = [
                "Month",
                "Reviews"
            ]

            fig = px.bar(
                month_data,
                x="Month",
                y="Reviews",
                color="Reviews",
                color_continuous_scale=MAGMA,
                title="Reviews by Month of Last Review"
            )

            show_chart(fig)

        insight(
            "Monthly and yearly charts use the last_review field. "
            "They represent review timing, not actual booking "
            "seasonality or occupancy."
        )


# ============================================================
# 16. HOST ANALYSIS
# ============================================================

elif page == "Host Analysis":

    st.title("👥 Host Analysis")

    st.caption(
        "Explore host activity, verification and listing counts."
    )

    if "host_id" not in filtered.columns:

        st.warning("Host ID column is not available.")

    else:

        c1, c2 = st.columns(2)

        c1.metric(
            "Unique Hosts",
            f"{filtered['host_id'].nunique():,}"
        )

        if has_data(
            filtered,
            "calculated_host_listings_count"
        ):

            c2.metric(
                "Average Host Listings",
                f"{filtered['calculated_host_listings_count'].mean():.2f}"
            )

        if "host_name" in filtered.columns:

            host_data = (
                filtered.groupby("host_name")
                .agg(
                    Listings=("host_id", "size")
                )
                .reset_index()
                .sort_values(
                    "Listings",
                    ascending=False
                )
                .head(10)
            )

            fig = px.bar(
                host_data,
                x="Listings",
                y="host_name",
                orientation="h",
                color="Listings",
                color_continuous_scale=MAGMA,
                title="Top 10 Hosts by Number of Listings"
            )

            show_chart(fig)

        col1, col2 = st.columns(2)

        with col1:

            if has_data(
                filtered,
                "host_identity_verified"
            ):

                verification = (
                    filtered["host_identity_verified"]
                    .value_counts()
                    .reset_index()
                )

                verification.columns = [
                    "Verification",
                    "Listings"
                ]

                fig = px.pie(
                    verification,
                    names="Verification",
                    values="Listings",
                    hole=0.5,
                    color_discrete_sequence=[
                        "#35B6A4",
                        "#E55063",
                        "#FFB86B"
                    ],
                    title="Host Verification Status"
                )

                show_chart(fig)

        with col2:

            if has_data(
                filtered,
                "calculated_host_listings_count"
            ) and has_data(
                filtered,
                "review_rate_number"
            ):

                fig = px.scatter(
                    filtered,
                    x="calculated_host_listings_count",
                    y="review_rate_number",
                    color="host_identity_verified"
                    if "host_identity_verified" in filtered.columns
                    else None,
                    color_discrete_sequence=[
                        "#E55063",
                        "#35B6A4"
                    ],
                    title="Host Listings vs Review Rating",
                    opacity=0.6
                )

                show_chart(fig)

        insight(
            "Host listing counts and ratings can be compared to "
            "explore patterns. A relationship in this dataset "
            "does not establish causation."
        )


# ============================================================
# 17. CUSTOMER PREFERENCES
# ============================================================

elif page == "Customer Preferences":

    st.title("❤️ Customer Preferences")

    st.caption(
        "Explore room types, minimum nights and listing preferences."
    )

    col1, col2 = st.columns(2)

    with col1:

        room_counts = (
            filtered["room_type"]
            .value_counts()
            .reset_index()
        )

        room_counts.columns = [
            "Room Type",
            "Listings"
        ]

        fig = px.pie(
            room_counts,
            names="Room Type",
            values="Listings",
            hole=0.5,
            color_discrete_sequence=[
                "#E55063",
                "#FFB86B",
                "#6C8EF5",
                "#35B6A4"
            ],
            title="Most Common Room Types"
        )

        show_chart(fig)

    with col2:

        if has_data(filtered, "minimum_nights"):

            fig = px.histogram(
                filtered[
                    filtered["minimum_nights"].between(1, 365)
                ],
                x="minimum_nights",
                nbins=35,
                color_discrete_sequence=["#6C8EF5"],
                title="Minimum Night Requirements"
            )

            show_chart(fig)

    if has_data(filtered, "number_of_reviews"):

        col3, col4 = st.columns(2)

        with col3:

            review_room = (
                filtered.groupby("room_type")["number_of_reviews"]
                .mean()
                .reset_index()
            )

            fig = px.bar(
                review_room,
                x="room_type",
                y="number_of_reviews",
                color="number_of_reviews",
                color_continuous_scale=TEAL,
                title="Average Reviews by Room Type"
            )

            show_chart(fig)

        with col4:

            fig = px.scatter(
                filtered,
                x="minimum_nights",
                y="number_of_reviews",
                color="room_type",
                title="Minimum Nights vs Number of Reviews",
                opacity=0.55
            )

            show_chart(fig)

    insight(
        "Room-type counts and review activity help describe "
        "listing patterns. They should not be interpreted as "
        "direct measures of customer preference without booking data."
    )


# ============================================================
# 18. REVIEWS AND RATINGS
# ============================================================

elif page == "Reviews & Ratings":

    st.title("⭐ Reviews & Ratings")

    st.caption(
        "Understand ratings and review patterns across listings."
    )

    if has_data(filtered, "review_rate_number"):

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Average Rating",
            f"{filtered['review_rate_number'].mean():.2f}"
        )

        c2.metric(
            "Highest Rating",
            f"{filtered['review_rate_number'].max():.2f}"
        )

        c3.metric(
            "Lowest Rating",
            f"{filtered['review_rate_number'].min():.2f}"
        )

        col1, col2 = st.columns(2)

        with col1:

            fig = px.histogram(
                filtered,
                x="review_rate_number",
                nbins=10,
                color_discrete_sequence=["#FFB86B"],
                title="Rating Distribution"
            )

            show_chart(fig)

        with col2:

            rating_area = (
                filtered.groupby("neighbourhood")[
                    "review_rate_number"
                ]
                .mean()
                .reset_index()
                .sort_values(
                    "review_rate_number",
                    ascending=False
                )
                .head(10)
            )

            fig = px.bar(
                rating_area,
                x="review_rate_number",
                y="neighbourhood",
                orientation="h",
                color="review_rate_number",
                color_continuous_scale=ROCKET,
                title="Top 10 Neighbourhoods by Average Rating"
            )

            show_chart(fig)

        col3, col4 = st.columns(2)

        with col3:

            rating_room = (
                filtered.groupby("room_type")[
                    "review_rate_number"
                ]
                .mean()
                .reset_index()
            )

            fig = px.bar(
                rating_room,
                x="room_type",
                y="review_rate_number",
                color="review_rate_number",
                color_continuous_scale=TEAL,
                title="Average Rating by Room Type"
            )

            show_chart(fig)

        with col4:

            if has_data(filtered, "number_of_reviews"):

                fig = px.scatter(
                    filtered,
                    x="number_of_reviews",
                    y="review_rate_number",
                    color="room_type",
                    title="Number of Reviews vs Rating",
                    opacity=0.55
                )

                show_chart(fig)

    else:

        st.warning("Review rating column is not available.")

    if has_data(filtered, "reviews_per_month"):

        fig = px.histogram(
            filtered,
            x="reviews_per_month",
            nbins=35,
            color_discrete_sequence=["#35B6A4"],
            title="Reviews per Month Distribution"
        )

        show_chart(fig)


# ============================================================
# 19. DATA QUALITY
# ============================================================

elif page == "Data Quality":

    st.title("🔍 Data Quality & Outliers")

    st.caption(
        "Inspect missing values, duplicate records and unusual values."
    )

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Total Rows",
        f"{len(df):,}"
    )

    c2.metric(
        "Total Columns",
        f"{df.shape[1]:,}"
    )

    c3.metric(
        "Duplicate Rows",
        f"{df.duplicated().sum():,}"
    )

    st.subheader("Missing Values")

    missing = (
        df.isnull()
        .sum()
        .reset_index()
    )

    missing.columns = [
        "Column",
        "Missing Values"
    ]

    missing = missing[
        missing["Missing Values"] > 0
    ].sort_values(
        "Missing Values",
        ascending=False
    )

    if not missing.empty:

        fig = px.bar(
            missing.head(20),
            x="Missing Values",
            y="Column",
            orientation="h",
            color="Missing Values",
            color_continuous_scale=MAGMA,
            title="Top 20 Columns by Missing Values"
        )

        show_chart(fig)

    else:

        st.success("No missing values found.")

    st.subheader("Outlier Inspection")

    outlier_column = st.selectbox(
        "Select Numeric Column",
        df.select_dtypes(include=np.number).columns.tolist()
    )

    if outlier_column:

        values = df[outlier_column].dropna()

        if not values.empty:

            q1 = values.quantile(0.25)
            q3 = values.quantile(0.75)

            iqr = q3 - q1

            lower = q1 - 1.5 * iqr
            upper = q3 + 1.5 * iqr

            outliers = values[
                (values < lower) | (values > upper)
            ]

            a, b, c = st.columns(3)

            a.metric(
                "Lower Boundary",
                f"{lower:,.2f}"
            )

            b.metric(
                "Upper Boundary",
                f"{upper:,.2f}"
            )

            c.metric(
                "Outlier Count",
                f"{len(outliers):,}"
            )

            fig = px.box(
                df,
                y=outlier_column,
                color_discrete_sequence=["#E55063"],
                title=f"Box Plot: {outlier_column}"
            )

            show_chart(fig)

            st.caption(
                "Outliers are identified using the 1.5 × IQR rule. "
                "They are inspected, not automatically removed."
            )

    st.subheader("Dataset Preview")

    st.dataframe(
        df.head(100),
        use_container_width=True
    )

    with st.expander("View Full Dataset Information"):

        info_df = pd.DataFrame({
            "Column": df.columns,
            "Data Type": df.dtypes.astype(str).values,
            "Missing Values": df.isnull().sum().values,
            "Unique Values": df.nunique().values
        })

        st.dataframe(
            info_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 20. FOOTER
# ============================================================

st.sidebar.divider()

st.sidebar.markdown(
    "<p style='text-align:center;color:#AEBBD0;'>"
    "🏡 Airbnb Analytics Dashboard<br>"
    "Built with Streamlit & Plotly"
    "</p>",
    unsafe_allow_html=True
)

st.markdown("---")

st.markdown(
    "<p style='text-align:center;color:#AEBBD0;'>"
    "Airbnb Open Data Analysis | Interactive Dashboard"
    "</p>",
    unsafe_allow_html=True
)
