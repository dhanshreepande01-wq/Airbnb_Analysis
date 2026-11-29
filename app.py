
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# ---------------------------------------------------------
# PAGE CONFIGURATION + THEME
# ---------------------------------------------------------

st.set_page_config(
    page_title="Airbnb Market Intelligence",
    page_icon="🏙️",
    layout="wide"
)

NAVY = "#0B1020"
PANEL = "#151D33"
TEXT = "#F4F6FC"
MUTED = "#AAB4CC"

MAGMA = [
    "#000004", "#1C1044", "#4F127B", "#812581",
    "#B5367A", "#E55063", "#FB8761", "#FEC287",
    "#FCE4A5", "#FCFDBF"
]

MAKO = [
    "#0B1D26", "#174A5B", "#267A78",
    "#55A68B", "#A5D6A7", "#E5F5B5"
]

ROCKET = [
    "#35193E", "#7A254F", "#C4455D",
    "#F17C67", "#F6B98B", "#F8E3C5"
]

CREST = [
    "#F4F1DE", "#A8DADC", "#457B9D", "#1D3557"
]

st.markdown(f"""
<style>
.stApp {{
    background: {NAVY};
    color: {TEXT};
}}

[data-testid="stHeader"] {{
    background: rgba(11,16,32,0.92);
}}

[data-testid="stSidebar"] {{
    background: #10182B;
    border-right: 1px solid #263451;
}}

.block-container {{
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 1600px;
}}

h1,h2,h3,p,label {{
    color: {TEXT};
}}

.small-note {{
    color: {MUTED};
    font-size: 0.88rem;
}}

.kpi {{
    background: {PANEL};
    border: 1px solid #293653;
    border-radius: 14px;
    padding: 17px 18px;
    min-height: 112px;
}}

.kpi-label {{
    color: {MUTED};
    font-size: 0.86rem;
    margin-bottom: 7px;
}}

.kpi-value {{
    color: {TEXT};
    font-size: 1.7rem;
    font-weight: 700;
}}

.insight {{
    background: #151D33;
    border-left: 4px solid #E55063;
    border-radius: 9px;
    padding: 12px 15px;
    margin: 7px 0 12px 0;
    color: #E8ECF7;
}}

div[data-baseweb="select"] > div {{
    background: #18233B;
    border-color: #344361;
}}

[data-testid="stMetric"] {{
    background: {PANEL};
    border: 1px solid #293653;
    padding: 12px 15px;
    border-radius: 12px;
}}

hr {{
    border-color: #293653;
}}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------
# DATA LOADING + CLEANING
# ---------------------------------------------------------

@st.cache_data(show_spinner="Reading and preparing your Airbnb dataset...")
def load_data(file_bytes):

    data = pd.read_csv(
        BytesIO(file_bytes),
        dtype={25: str},
        low_memory=False
    )

    # Save original data-quality information before cleaning
    original_duplicate_count = int(data.duplicated().sum())
    original_missing = data.isna().sum().to_dict()

    # Rename columns
    data = data.rename(columns={
        'NAME': 'Name',
        'host id': 'host_id',
        'host name': 'host_name',
        'neighbourhood group': 'neighbourhood_group',
        'room type': 'room_type',
        'Construction year': 'Construction_year',
        'service fee': 'service_fee',
        'minimum nights': 'minimum_nights',
        'number of reviews': 'number_of_reviews',
        'last review': 'last_review',
        'reviews per month': 'reviews_per_month',
        'review rate number': 'review_rate_number',
        'calculated host listings count': 'calculated_host_listings_count',
        'availability 365': 'availability_365'
    })

    # Remove unnecessary columns
    data = data.drop(
        columns=[
            'id', 'lat', 'long',
            'country code', 'house_rules'
        ],
        errors='ignore'
    )

    # Correct inconsistent neighbourhood names
    data['neighbourhood_group'] = data[
        'neighbourhood_group'
    ].replace({
        'brookln': 'Brooklyn',
        'manhatan': 'Manhattan'
    })

    # Clean price and service fee
    for col in ['price', 'service_fee']:

        if col in data.columns:

            data[col] = pd.to_numeric(
                data[col].astype(str).str.replace(
                    r'[$,]', '', regex=True
                ),
                errors='coerce'
            )

    # Convert last review to datetime
    if 'last_review' in data.columns:

        data['last_review'] = pd.to_datetime(
            data['last_review'],
            errors='coerce'
        )

        data.loc[
            data['last_review'] > pd.Timestamp.today(),
            'last_review'
        ] = pd.NaT

        data['year'] = data['last_review'].dt.year
        data['Month'] = data['last_review'].dt.month

    # Fill missing numeric values with mean
    # Fill missing text values with Unknown
    for col in data.columns:

        if pd.api.types.is_numeric_dtype(data[col]):

            if data[col].isna().any():

                mean_value = data[col].mean()

                data[col] = data[col].fillna(
                    mean_value if pd.notna(mean_value) else 0
                )

        elif col != 'last_review':

            data[col] = data[col].fillna('Unknown')

    # Convert construction year to nullable integer
    if 'Construction_year' in data.columns:

        data['Construction_year'] = (
            data['Construction_year'].round().astype('Int64')
        )

    # Preserve original quality information
    data.attrs['original_duplicate_count'] = original_duplicate_count
    data.attrs['original_missing'] = original_missing

    return data


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def money(v):
    return f"${v:,.2f}" if pd.notna(v) else "—"


def number(v):
    return f"{v:,.0f}" if pd.notna(v) else "—"


def chart_layout(fig, height=430):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=PANEL,
        plot_bgcolor=PANEL,
        font=dict(color=TEXT, family="Arial"),
        height=height,
        margin=dict(l=25, r=25, t=65, b=35),
        title=dict(
            font=dict(size=17, color=TEXT),
            x=0.02
        ),
        legend=dict(
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT)
        ),
        hoverlabel=dict(
            bgcolor="#202B45",
            font_size=12,
            font_color=TEXT
        )
    )

    fig.update_xaxes(
        gridcolor="#2A3650",
        zerolinecolor="#2A3650",
        automargin=True
    )

    fig.update_yaxes(
        gridcolor="#2A3650",
        zerolinecolor="#2A3650",
        automargin=True
    )

    return fig


def show_chart(fig, key=None):

    st.plotly_chart(
        fig,
        use_container_width=True,
        config={
            "displayModeBar": True,
            "displaylogo": False,
            "modeBarButtonsToAdd": [
                "drawline",
                "drawopenpath",
                "eraseshape"
            ],
            "scrollZoom": True,
            "toImageButtonOptions": {
                "format": "png",
                "filename": "airbnb_chart",
                "scale": 2
            }
        },
        key=key
    )


def insight(text):

    st.markdown(
        f'<div class="insight">{text}</div>',
        unsafe_allow_html=True
    )


def kpi(label, value):

    st.markdown(
        f'''
        <div class="kpi">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
        </div>
        ''',
        unsafe_allow_html=True
    )


# ---------------------------------------------------------
# SIDEBAR: UPLOAD + NAVIGATION
# ---------------------------------------------------------

st.sidebar.title("🏙️ Airbnb Analytics")
st.sidebar.caption("Market intelligence dashboard")

upload = st.sidebar.file_uploader(
    "Upload Airbnb CSV",
    type=["csv"],
    help="Upload your Airbnb_Open_Data.csv file."
)

if upload is None:

    st.title("Airbnb Market Intelligence")

    st.markdown(
        "Upload your **Airbnb_Open_Data.csv** file "
        "from the sidebar to explore the analysis."
    )

    st.info(
        "Explore location, pricing, availability, "
        "host performance, customer preferences, "
        "reviews and data quality."
    )

    st.stop()


# ---------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------

try:

    df = load_data(upload.getvalue())

except Exception as e:

    st.error(f"Could not read this CSV: {e}")
    st.stop()


# Check required columns
required = [
    'neighbourhood_group',
    'neighbourhood',
    'room_type',
    'price',
    'host_id',
    'host_name',
    'number_of_reviews',
    'availability_365',
    'review_rate_number'
]

missing = [
    c for c in required
    if c not in df.columns
]

if missing:

    st.error(
        "These expected columns are missing: "
        + ", ".join(missing)
    )

    st.stop()


# ---------------------------------------------------------
# SIDEBAR: PAGE NAVIGATION
# ---------------------------------------------------------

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

page = st.sidebar.selectbox(
    "Go to analysis",
    pages
)


# ---------------------------------------------------------
# SIDEBAR: DROPDOWN FILTERS
# ---------------------------------------------------------

st.sidebar.divider()
st.sidebar.subheader("Dashboard Filters")


def options_for(col):

    return sorted(
        df[col].dropna().astype(str).unique().tolist()
    )


# Neighbourhood group
groups = options_for('neighbourhood_group')

selected_group = st.sidebar.selectbox(
    "Neighbourhood Group",
    ["All"] + groups
)


# Room type
room_options = options_for('room_type')

selected_room = st.sidebar.selectbox(
    "Room Type",
    ["All"] + room_options
)


# Neighbourhood depends on selected group
if selected_group == "All":

    nb_data = df

else:

    nb_data = df[
        df['neighbourhood_group'].astype(str)
        == selected_group
    ]


nb_options = sorted(
    nb_data['neighbourhood'].dropna().astype(str).unique().tolist()
)

selected_nb = st.sidebar.selectbox(
    "Neighbourhood",
    ["All"] + nb_options
)


# Host verification
if 'host_identity_verified' in df.columns:

    verification_options = options_for(
        'host_identity_verified'
    )

    selected_verification = st.sidebar.selectbox(
        "Host Verification",
        ["All"] + verification_options
    )

else:

    selected_verification = "All"


# ---------------------------------------------------------
# APPLY FILTERS
# ---------------------------------------------------------

filtered = df.copy()

if selected_group != "All":

    filtered = filtered[
        filtered['neighbourhood_group'].astype(str)
        == selected_group
    ]


if selected_room != "All":

    filtered = filtered[
        filtered['room_type'].astype(str)
        == selected_room
    ]


if selected_nb != "All":

    filtered = filtered[
        filtered['neighbourhood'].astype(str)
        == selected_nb
    ]


if (
    selected_verification != "All"
    and 'host_identity_verified' in filtered.columns
):

    filtered = filtered[
        filtered['host_identity_verified'].astype(str)
        == selected_verification
    ]


if filtered.empty:

    st.warning(
        "No records match the selected filters. "
        "Please change your selections."
    )

    st.stop()


st.sidebar.caption(
    f"Showing {len(filtered):,} of {len(df):,} listings"
)


# ---------------------------------------------------------
# SHARED METRICS
# ---------------------------------------------------------

listing_count = (
    filtered['Name'].nunique()
    if 'Name' in filtered.columns
    else len(filtered)
)

avg_price = filtered['price'].mean()

avg_avail = filtered['availability_365'].mean()

host_count = filtered['host_id'].nunique()

review_total = filtered['number_of_reviews'].sum()


# ---------------------------------------------------------
# PAGE 1: EXECUTIVE OVERVIEW
# ---------------------------------------------------------

if page == "Executive Overview":

    st.title("Airbnb Market Overview")

    st.caption(
        "A high-level summary of listing distribution, "
        "pricing, property types and host activity."
    )

    c = st.columns(5)

    vals = [
        ("Total Listings", number(listing_count)),
        ("Average Price", money(avg_price)),
        ("Average Available Days", f"{avg_avail:,.1f}"),
        ("Unique Hosts", number(host_count)),
        ("Total Reviews", number(review_total))
    ]

    for col, (lab, val) in zip(c, vals):

        with col:
            kpi(lab, val)

    st.write("")

    left, right = st.columns(2)

    # Listings by neighbourhood group
    with left:

        counts = (
            filtered['neighbourhood_group']
            .value_counts()
            .reset_index()
        )

        counts.columns = [
            'Neighbourhood Group',
            'Listings'
        ]

        fig = px.bar(
            counts,
            x='Neighbourhood Group',
            y='Listings',
            color='Listings',
            color_continuous_scale=MAGMA,
            title='Listing Distribution by Neighbourhood Group',
            text_auto='.2s'
        )

        show_chart(chart_layout(fig))

    # Room type mix
    with right:

        rt = (
            filtered['room_type']
            .value_counts()
            .reset_index()
        )

        rt.columns = ['Room Type', 'Listings']

        fig = px.pie(
            rt,
            names='Room Type',
            values='Listings',
            hole=.58,
            color_discrete_sequence=ROCKET,
            title='Property Type Distribution'
        )

        fig.update_traces(
            textposition='inside',
            textinfo='percent+label'
        )

        show_chart(chart_layout(fig))

    insight(
        "**Property mix:** The charts compare the number of "
        "listings across neighbourhood groups and room types. "
        "The largest category represents the biggest share "
        "of the listings in the selected data."
    )

    left, right = st.columns(2)

    # Top neighbourhoods by listings
    with left:

        top = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(Listings=('neighbourhood', 'size'))
            .nlargest(10, 'Listings')
            .sort_values('Listings')
        )

        fig = px.bar(
            top,
            x='Listings',
            y='neighbourhood',
            orientation='h',
            color='Listings',
            color_continuous_scale=MAGMA,
            title='Top 10 Neighbourhoods by Listing Count',
            text='Listings'
        )

        show_chart(chart_layout(fig))

    # Highest average prices
    with right:

        p = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(Average_Price=('price', 'mean'))
            .nlargest(10, 'Average_Price')
            .sort_values('Average_Price')
        )

        fig = px.bar(
            p,
            x='Average_Price',
            y='neighbourhood',
            orientation='h',
            color='Average_Price',
            color_continuous_scale=MAKO,
            title='Top 10 Neighbourhoods by Average Price',
            text_auto='.2f'
        )

        show_chart(chart_layout(fig))

    group_avg = filtered.groupby(
        'neighbourhood_group'
    )['price'].mean()

    if not group_avg.empty:

        insight(
            f"**Pricing comparison:** "
            f"{group_avg.idxmax()} has the highest average "
            f"recorded price ({money(group_avg.max())}), "
            f"while {group_avg.idxmin()} has the lowest "
            f"({money(group_avg.min())}) among the selected groups."
        )

    st.caption(
        "All KPIs and charts respond to the sidebar filters. "
        "Prices represent recorded listing prices in the dataset."
    )


# ---------------------------------------------------------
# PAGE 2: LOCATION & LISTINGS
# ---------------------------------------------------------

elif page == "Location & Listings":

    st.title("Location & Listing Distribution")

    st.caption(
        "Explore where Airbnb listings are concentrated "
        "and how property types vary across locations."
    )

    a, b = st.columns(2)

    # Listings across groups
    with a:

        g = (
            filtered['neighbourhood_group']
            .value_counts()
            .reset_index()
        )

        g.columns = ['Group', 'Listings']

        fig = px.bar(
            g,
            x='Group',
            y='Listings',
            color='Listings',
            color_continuous_scale=MAGMA,
            title='Listing Distribution Across Neighbourhood Groups',
            text_auto='.2s'
        )

        show_chart(chart_layout(fig))

    # Top neighbourhoods
    with b:

        n = (
            filtered['neighbourhood']
            .value_counts()
            .head(15)
            .sort_values()
            .rename_axis('Neighbourhood')
            .reset_index(name='Listings')
        )

        fig = px.bar(
            n,
            x='Listings',
            y='Neighbourhood',
            orientation='h',
            color='Listings',
            color_continuous_scale=MAGMA,
            title='Top 15 Neighbourhoods by Listing Count',
            text='Listings'
        )

        show_chart(chart_layout(fig, 500))

    insight(
        "**Location insight:** These charts identify the areas "
        "with the greatest concentration of Airbnb properties. "
        "A higher listing count means more properties are "
        "represented in that area of this dataset."
    )

    # Room type across neighbourhood groups
    cross = (
        filtered.groupby(
            ['neighbourhood_group', 'room_type']
        )
        .size()
        .reset_index(name='Listings')
    )

    fig = px.bar(
        cross,
        x='neighbourhood_group',
        y='Listings',
        color='room_type',
        barmode='group',
        color_discrete_sequence=ROCKET,
        title='Property Type Distribution Across Neighbourhood Groups',
        labels={
            'neighbourhood_group': 'Neighbourhood Group',
            'room_type': 'Room Type'
        }
    )

    show_chart(chart_layout(fig, 470))

    if not g.empty:

        largest = g.sort_values(
            'Listings',
            ascending=False
        ).iloc[0]

        insight(
            f"**Main finding:** {largest['Group']} has the "
            f"highest listing count among the selected groups, "
            f"with {number(largest['Listings'])} listings."
        )


# ---------------------------------------------------------
# PAGE 3: PRICING ANALYSIS
# ---------------------------------------------------------

elif page == "Pricing Analysis":

    st.title("Pricing & Market Analysis")

    st.caption(
        "Compare listing prices across neighbourhoods "
        "and property types, and understand the overall "
        "distribution of recorded prices."
    )

    a, b = st.columns(2)

    # Highest average neighbourhood prices
    with a:

        p = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(Average_Price=('price', 'mean'))
            .nlargest(15, 'Average_Price')
            .sort_values('Average_Price')
        )

        fig = px.bar(
            p,
            x='Average_Price',
            y='neighbourhood',
            orientation='h',
            color='Average_Price',
            color_continuous_scale=MAKO,
            title='15 Highest-Priced Neighbourhoods by Average Price',
            text_auto='.2f'
        )

        show_chart(chart_layout(fig, 500))

    # Average price by room type
    with b:

        by_room = (
            filtered.groupby('room_type', as_index=False)
            .agg(Average_Price=('price', 'mean'))
            .sort_values('Average_Price', ascending=False)
        )

        fig = px.bar(
            by_room,
            x='room_type',
            y='Average_Price',
            color='Average_Price',
            color_continuous_scale=MAGMA,
            title='Average Listing Price by Property Type',
            text_auto='.2f'
        )

        show_chart(chart_layout(fig))

    insight(
        "**Price comparison:** The first chart identifies "
        "neighbourhoods with the highest average recorded prices. "
        "The second compares the average price of different "
        "property types."
    )

    # Price distribution
    st.subheader("Overall Listing Price Distribution")

    cap = filtered['price'].quantile(.99)

    price_view = filtered[
        filtered['price'].between(0, cap)
    ]

    fig = px.histogram(
        price_view,
        x='price',
        nbins=45,
        marginal='box',
        color_discrete_sequence=["#E55063"],
        title='Listing Price Distribution (Up to 99th Percentile)',
        labels={'price': 'Listing Price'}
    )

    show_chart(chart_layout(fig, 480))

    st.info(
        "**How to read this chart:** The histogram shows "
        "where listing prices are concentrated. The display "
        "is limited to the 99th percentile so that extreme "
        "prices do not compress the main distribution. "
        "The original filtered data is not trimmed."
    )

    if not by_room.empty:

        highest_room = by_room.iloc[0]

        insight(
            f"**Property pricing:** {highest_room['room_type']} "
            f"has the highest average recorded price among "
            f"the property types shown "
            f"({money(highest_room['Average_Price'])})."
        )

    if 'service_fee' in filtered.columns:

        x, y = st.columns(2)

        with x:

            st.metric(
                "Average Service Fee",
                money(filtered['service_fee'].mean())
            )

        with y:

            st.metric(
                "Median Listing Price",
                money(filtered['price'].median())
            )


# ---------------------------------------------------------
# PAGE 4: AVAILABILITY TRENDS
# ---------------------------------------------------------

elif page == "Availability Trends":

    st.title("Availability & Listing Activity")

    st.caption(
        "Understand how many days listings are available "
        "and how availability differs across neighbourhoods "
        "and review periods."
    )

    valid = filtered[
        filtered['availability_365'].between(0, 365)
    ].copy()

    # Summary metrics
    st.subheader("Availability at a Glance")

    c1, c2, c3 = st.columns(3)

    with c1:

        st.metric(
            "Average Available Days",
            f"{valid['availability_365'].mean():.1f} days"
        )

    with c2:

        st.metric(
            "Listings Available All Year",
            f"{(valid['availability_365'] == 365).sum():,}"
        )

    with c3:

        st.metric(
            "Listings with Zero Availability",
            f"{(valid['availability_365'] == 0).sum():,}"
        )

    st.divider()

    # Distribution
    st.subheader("1. How Many Days Are Listings Available?")

    fig = px.histogram(
        valid,
        x='availability_365',
        nbins=35,
        color_discrete_sequence=["#55A68B"],
        title='Distribution of Listings by Available Days',
        labels={
            'availability_365': 'Available Days per Year',
            'count': 'Number of Listings'
        }
    )

    show_chart(chart_layout(fig))

    zero_count = (
        valid['availability_365'] == 0
    ).sum()

    full_count = (
        valid['availability_365'] == 365
    ).sum()

    st.info(
        f"**What this tells us:** {zero_count:,} listings "
        f"have zero available days, while {full_count:,} "
        "listings are available for all 365 days. "
        "The histogram shows how listings are distributed "
        "across different availability levels."
    )

    st.divider()

    # Neighbourhood availability
    st.subheader(
        "2. Which Neighbourhoods Have the Highest Availability?"
    )

    avail_nb = (
        valid.groupby('neighbourhood', as_index=False)
        .agg(
            avg_availability=('availability_365', 'mean'),
            listing_count=('availability_365', 'size')
        )
    )

    avail_nb = (
        avail_nb.nlargest(15, 'avg_availability')
        .sort_values('avg_availability')
    )

    fig = px.bar(
        avail_nb,
        x='avg_availability',
        y='neighbourhood',
        orientation='h',
        color='avg_availability',
        color_continuous_scale=CREST,
        title='Top 15 Neighbourhoods by Average Available Days',
        text_auto='.1f',
        hover_data=['listing_count'],
        labels={
            'avg_availability': 'Average Available Days',
            'neighbourhood': 'Neighbourhood',
            'listing_count': 'Number of Listings'
        }
    )

    show_chart(chart_layout(fig, 500))

    if not avail_nb.empty:

        highest = avail_nb.iloc[-1]

        st.info(
            f"**What this tells us:** {highest['neighbourhood']} "
            f"has the highest average availability at "
            f"{highest['avg_availability']:.1f} days "
            "among the neighbourhoods shown. Hover over a bar "
            "to see how many listings contribute to its average."
        )

    st.divider()

    # Availability by year
    st.subheader(
        "3. How Does Availability Differ by Review Year?"
    )

    if 'year' in valid.columns:

        yr = (
            valid.dropna(subset=['year'])
            .groupby('year', as_index=False)
            .agg(
                avg_availability=('availability_365', 'mean'),
                listing_count=('availability_365', 'size')
            )
        )

        if not yr.empty:

            fig = px.line(
                yr,
                x='year',
                y='avg_availability',
                markers=True,
                color_discrete_sequence=["#55A68B"],
                title='Average Available Days by Year of Last Review',
                hover_data=['listing_count'],
                labels={
                    'year': 'Year of Last Review',
                    'avg_availability': 'Average Available Days',
                    'listing_count': 'Number of Listings'
                }
            )

            show_chart(chart_layout(fig, 420))

            st.info(
                "**What this tells us:** Each point represents "
                "the average availability of listings whose "
                "last review occurred in that year. Changes "
                "between points show differences between these "
                "groups of listings. They do not necessarily "
                "represent changes in market availability over time."
            )

    st.divider()

    # Availability by month
    st.subheader(
        "4. How Does Availability Differ by Review Month?"
    )

    if 'Month' in valid.columns:

        mo = (
            valid.dropna(subset=['Month'])
            .groupby('Month', as_index=False)
            .agg(
                avg_availability=('availability_365', 'mean'),
                listing_count=('availability_365', 'size')
            )
        )

        if not mo.empty:

            mo['Month name'] = pd.to_datetime(
                mo['Month'],
                format='%m'
            ).dt.strftime('%b')

            month_order = [
                'Jan', 'Feb', 'Mar', 'Apr',
                'May', 'Jun', 'Jul', 'Aug',
                'Sep', 'Oct', 'Nov', 'Dec'
            ]

            fig = px.line(
                mo,
                x='Month name',
                y='avg_availability',
                markers=True,
                category_orders={
                    'Month name': month_order
                },
                color_discrete_sequence=["#F6B98B"],
                title='Average Available Days by Month of Last Review',
                hover_data=['listing_count'],
                labels={
                    'Month name': 'Month of Last Review',
                    'avg_availability': 'Average Available Days',
                    'listing_count': 'Number of Listings'
                }
            )

            show_chart(chart_layout(fig, 420))

            st.info(
                "**What this tells us:** This chart compares "
                "average availability according to the month "
                "in which a listing received its last review. "
                "It does not measure actual monthly bookings "
                "or prove seasonal demand."
            )

    # Data quality
    invalid_count = len(filtered) - len(valid)

    st.divider()

    st.subheader("Availability Data Quality")

    st.warning(
        f"{invalid_count:,} rows have availability values "
        "outside the expected 0–365 day range. They are "
        "excluded from the availability charts above, "
        "but remain in the uploaded dataset."
    )


# ---------------------------------------------------------
# PAGE 5: HOST ANALYSIS
# ---------------------------------------------------------

elif page == "Host Analysis":

    st.title("Host Performance & Verification")

    st.caption(
        "Analyse host portfolio sizes, verification status, "
        "average listing prices and review ratings."
    )

    host = (
        filtered.groupby('host_id', as_index=False)
        .agg(
            host_name=('host_name', 'first'),
            listings=('host_id', 'size'),
            avg_rating=('review_rate_number', 'mean'),
            avg_price=('price', 'mean')
        )
    )

    a, b = st.columns(2)

    # Top hosts
    with a:

        top = (
            host.nlargest(15, 'listings')
            .sort_values('listings')
        )

        fig = px.bar(
            top,
            x='listings',
            y='host_name',
            orientation='h',
            color='listings',
            color_continuous_scale=MAGMA,
            title='Top 15 Hosts by Number of Listings',
            text='listings',
            hover_data=['avg_rating', 'avg_price'],
            labels={
                'listings': 'Number of Listings',
                'host_name': 'Host'
            }
        )

        show_chart(chart_layout(fig, 500))

    # Verification vs rating
    with b:

        if 'host_identity_verified' in filtered.columns:

            ver = (
                filtered.groupby(
                    'host_identity_verified',
                    as_index=False
                )
                .agg(
                    avg_rating=('review_rate_number', 'mean')
                )
            )

            fig = px.bar(
                ver,
                x='host_identity_verified',
                y='avg_rating',
                color='avg_rating',
                color_continuous_scale=MAKO,
                title='Average Rating by Host Verification Status',
                text_auto='.2f',
                labels={
                    'host_identity_verified': 'Verification Status',
                    'avg_rating': 'Average Review Rating'
                }
            )

            show_chart(chart_layout(fig))

    st.info(
        "**How to interpret this:** The first chart identifies "
        "hosts with the largest listing portfolios. The second "
        "compares average ratings between verification groups. "
        "This comparison shows association, not proof that "
        "verification causes higher ratings."
    )

    # Host listing count vs rating
    fig = px.scatter(
        host,
        x='listings',
        y='avg_rating',
        size='avg_price',
        color='avg_rating',
        color_continuous_scale=ROCKET,
        hover_name='host_name',
        hover_data=['avg_price'],
        title='Relationship Between Host Portfolio Size and Average Rating',
        labels={
            'listings': 'Listings per Host',
            'avg_rating': 'Average Review Rating',
            'avg_price': 'Average Price'
        }
    )

    show_chart(chart_layout(fig, 480))

    if not host.empty:

        insight(
            f"**Host portfolio insight:** The largest host "
            f"portfolio in the current selection contains "
            f"{number(host['listings'].max())} listings. "
            "Host IDs are used to count hosts because "
            "different hosts can have the same name."
        )


# ---------------------------------------------------------
# PAGE 6: CUSTOMER PREFERENCES
# ---------------------------------------------------------

elif page == "Customer Preferences":

    st.title("Listing Preferences & Customer Engagement")

    st.caption(
        "Explore property-type popularity, review activity "
        "and minimum-night requirements."
    )

    a, b = st.columns(2)

    # Room type distribution
    with a:

        room = (
            filtered['room_type']
            .value_counts()
            .rename_axis('Room Type')
            .reset_index(name='Listings')
        )

        fig = px.pie(
            room,
            names='Room Type',
            values='Listings',
            hole=.55,
            color_discrete_sequence=ROCKET,
            title='Distribution of Property Types'
        )

        fig.update_traces(
            textposition='inside',
            textinfo='percent+label'
        )

        show_chart(chart_layout(fig))

    # Reviews by neighbourhood
    with b:

        reviews = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(
                Total_Reviews=('number_of_reviews', 'sum')
            )
            .nlargest(15, 'Total_Reviews')
            .sort_values('Total_Reviews')
        )

        fig = px.bar(
            reviews,
            x='Total_Reviews',
            y='neighbourhood',
            orientation='h',
            color='Total_Reviews',
            color_continuous_scale=MAGMA,
            title='Top 15 Neighbourhoods by Total Review Count',
            text_auto='.2s'
        )

        show_chart(chart_layout(fig, 500))

    insight(
        "**Customer engagement:** The property-type chart "
        "shows which room categories are most common in the "
        "dataset. The review chart identifies neighbourhoods "
        "with the greatest total recorded review activity. "
        "Review count is not the same as occupancy."
    )

    # Minimum nights
    if 'minimum_nights' in filtered.columns:

        minstay = (
            filtered['minimum_nights']
            .value_counts()
            .head(12)
            .sort_values()
            .rename_axis('Minimum Nights')
            .reset_index(name='Listings')
        )

        fig = px.bar(
            minstay,
            x='Minimum Nights',
            y='Listings',
            color='Listings',
            color_continuous_scale=MAKO,
            title='Most Common Minimum-Night Requirements',
            text='Listings'
        )

        show_chart(chart_layout(fig, 420))

        st.info(
            "**How to read this:** This chart shows the "
            "minimum number of nights hosts commonly require "
            "for a booking. A larger bar means more listings "
            "have that particular minimum-night requirement."
        )

    if not room.empty:

        top_room = room.iloc[0]

        insight(
            f"**Most common property type:** "
            f"{top_room['Room Type']} represents "
            f"{top_room['Listings'] / room['Listings'].sum():.1%} "
            "of the listings in the current selection."
        )


# ---------------------------------------------------------
# PAGE 7: REVIEWS & RATINGS
# ---------------------------------------------------------

elif page == "Reviews & Ratings":

    st.title("Customer Ratings & Review Analysis")

    st.caption(
        "Compare average review ratings across neighbourhoods "
        "and property types."
    )

    a, b = st.columns(2)

    # Highest ratings
    with a:

        ratings = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(
                avg_rating=('review_rate_number', 'mean'),
                listings=('review_rate_number', 'size')
            )
        )

        ratings = (
            ratings[ratings['listings'] >= 3]
            .nlargest(12, 'avg_rating')
            .sort_values('avg_rating')
        )

        fig = px.bar(
            ratings,
            x='avg_rating',
            y='neighbourhood',
            orientation='h',
            color='avg_rating',
            color_continuous_scale=MAKO,
            title='Highest Rated Neighbourhoods',
            text_auto='.2f',
            hover_data=['listings'],
            labels={
                'avg_rating': 'Average Review Rating',
                'listings': 'Number of Listings'
            }
        )

        show_chart(chart_layout(fig, 480))

    # Lowest ratings
    with b:

        ratings_low = (
            filtered.groupby('neighbourhood', as_index=False)
            .agg(
                avg_rating=('review_rate_number', 'mean'),
                listings=('review_rate_number', 'size')
            )
        )

        ratings_low = (
            ratings_low[ratings_low['listings'] >= 3]
            .nsmallest(12, 'avg_rating')
            .sort_values('avg_rating')
        )

        fig = px.bar(
            ratings_low,
            x='avg_rating',
            y='neighbourhood',
            orientation='h',
            color='avg_rating',
            color_continuous_scale=ROCKET,
            title='Lowest Rated Neighbourhoods',
            text_auto='.2f',
            hover_data=['listings'],
            labels={
                'avg_rating': 'Average Review Rating',
                'listings': 'Number of Listings'
            }
        )

        show_chart(chart_layout(fig, 480))

    st.info(
        "**How to interpret these rankings:** Neighbourhoods "
        "are compared using their average review rating. "
        "Only neighbourhoods with at least three listings "
        "are included to reduce misleading results from "
        "very small groups."
    )

    # Rating by room type
    by_room = (
        filtered.groupby('room_type', as_index=False)
        .agg(
            Average_Rating=('review_rate_number', 'mean')
        )
    )

    fig = px.bar(
        by_room,
        x='room_type',
        y='Average_Rating',
        color='Average_Rating',
        color_continuous_scale=MAGMA,
        title='Average Review Rating by Property Type',
        text_auto='.2f',
        labels={
            'room_type': 'Property Type',
            'Average_Rating': 'Average Review Rating'
        }
    )

    show_chart(chart_layout(fig, 400))

    if not ratings_low.empty:

        low = ratings_low.iloc[0]

        insight(
            f"**Lowest average rating:** "
            f"{low['neighbourhood']} has an average rating "
            f"of {low['avg_rating']:.2f}/5 across "
            f"{int(low['listings'])} listings in the current selection."
        )

    st.caption(
        "Ratings are based on the dataset's review_rate_number "
        "field. They should not be interpreted as verified "
        "customer sentiment without checking the original data."
    )


# ---------------------------------------------------------
# PAGE 8: OUTLIERS & DATA QUALITY
# ---------------------------------------------------------

elif page == "Outliers & Data Quality":

    st.title("Data Quality & Anomaly Analysis")

    st.caption(
        "Review duplicate records, missing values and extreme "
        "observations without automatically deleting records."
    )

    duplicate_count = int(
        df.attrs.get(
            'original_duplicate_count',
            df.duplicated().sum()
        )
    )

    out_range = int(
        (~df['availability_365'].between(0, 365)).sum()
    )

    c = st.columns(3)

    with c[0]:

        st.metric(
            "Exact Duplicate Rows",
            number(duplicate_count)
        )

    with c[1]:

        st.metric(
            "Availability Outside 0–365",
            number(out_range)
        )

    with c[2]:

        st.metric(
            "Total Uploaded Records",
            number(len(df))
        )

    st.info(
        "**What these checks mean:** Duplicate rows are "
        "records that match another row exactly. Availability "
        "outside 0–365 indicates values that do not fit the "
        "expected number of days in a year."
    )

    a, b = st.columns(2)

    # Price outliers
    with a:

        p99 = filtered['price'].quantile(.99)

        price_box = filtered[
            filtered['price'].between(0, p99)
        ]

        fig = px.box(
            price_box,
            y='price',
            points='outliers',
            color_discrete_sequence=["#E55063"],
            title='Listing Price Outlier Analysis',
            labels={'price': 'Listing Price'}
        )

        show_chart(chart_layout(fig))

    # Availability outliers
    with b:

        fig = px.box(
            filtered,
            y='availability_365',
            points='outliers',
            color_discrete_sequence=["#55A68B"],
            title='Availability Outlier Analysis',
            labels={
                'availability_365': 'Available Days per Year'
            }
        )

        show_chart(chart_layout(fig))

    st.info(
        "**How to read box plots:** The box represents the "
        "middle 50% of observations. Points outside the "
        "whiskers are potential outliers. An outlier is "
        "not automatically an incorrect value; it needs "
        "investigation."
    )

    # Highest availability records
    if 'Name' in filtered.columns:

        extreme = (
            filtered.nlargest(10, 'availability_365')[
                [
                    'Name',
                    'neighbourhood_group',
                    'neighbourhood',
                    'availability_365'
                ]
            ]
        )

        st.subheader("Listings with the Highest Availability")

        st.dataframe(
            extreme,
            use_container_width=True,
            hide_index=True
        )

    # Original missing values
    original_missing = df.attrs.get(
        'original_missing',
        {}
    )

    missing_table = pd.DataFrame(
        list(original_missing.items()),
        columns=['Column', 'Original Missing Values']
    )

    missing_table = missing_table[
        missing_table['Original Missing Values'] > 0
    ].sort_values(
        'Original Missing Values',
        ascending=False
    )

    st.subheader("Missing Values in Original Uploaded Dataset")

    if not missing_table.empty:

        st.dataframe(
            missing_table,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.success(
            "No missing values were detected in the original dataset."
        )

    insight(
        f"**Data quality summary:** The original uploaded "
        f"dataset contains {duplicate_count:,} exact duplicate "
        "rows. This dashboard reports duplicates and potential "
        "outliers without silently deleting them."
    )


# ---------------------------------------------------------
# FOOTER + FILTERED DATA EXPLORER
# ---------------------------------------------------------

st.divider()

with st.expander("Explore Filtered Dataset"):

    st.caption(
        "Preview the records currently selected by your "
        "sidebar filters."
    )

    st.dataframe(
        filtered.head(500),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Filtered Data as CSV",
        data=filtered.to_csv(index=False).encode('utf-8'),
        file_name='airbnb_filtered_data.csv',
        mime='text/csv'
    )

st.caption(
    "Airbnb Market Intelligence | "
    "Built with Streamlit, Pandas and Plotly"
)
