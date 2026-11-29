import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import BytesIO

# ---------------------------------------------------------
# PAGE CONFIG + THEME
# ---------------------------------------------------------
st.set_page_config(page_title="Airbnb Market Intelligence", page_icon="🏙️", layout="wide")

NAVY = "#0B1020"
PANEL = "#151D33"
TEXT = "#F4F6FC"
MUTED = "#AAB4CC"
MAGMA = ["#000004", "#1C1044", "#4F127B", "#812581", "#B5367A", "#E55063", "#FB8761", "#FEC287", "#FCE4A5", "#FCFDBF"]
MAKO = ["#0B1D26", "#174A5B", "#267A78", "#55A68B", "#A5D6A7", "#E5F5B5"]
ROCKET = ["#35193E", "#7A254F", "#C4455D", "#F17C67", "#F6B98B", "#F8E3C5"]
CREST = ["#F4F1DE", "#A8DADC", "#457B9D", "#1D3557"]

st.markdown(f"""
<style>
.stApp {{ background: {NAVY}; color: {TEXT}; }}
[data-testid="stHeader"] {{ background: rgba(11,16,32,0.92); }}
[data-testid="stSidebar"] {{ background: #10182B; border-right: 1px solid #263451; }}
.block-container {{ padding-top: 1.5rem; padding-bottom: 2rem; max-width: 1600px; }}
h1,h2,h3,p,label {{ color: {TEXT}; }}
.small-note {{ color: {MUTED}; font-size: 0.88rem; }}
.kpi {{ background: {PANEL}; border: 1px solid #293653; border-radius: 14px; padding: 17px 18px; min-height: 112px; }}
.kpi-label {{ color: {MUTED}; font-size: 0.86rem; margin-bottom: 7px; }}
.kpi-value {{ color: {TEXT}; font-size: 1.7rem; font-weight: 700; }}
.insight {{ background: #151D33; border-left: 4px solid #E55063; border-radius: 9px; padding: 12px 15px; margin: 7px 0 12px 0; color: #E8ECF7; }}
div[data-baseweb="select"] > div {{ background: #18233B; border-color: #344361; }}
[data-testid="stMetric"] {{ background: {PANEL}; border: 1px solid #293653; padding: 12px 15px; border-radius: 12px; }}
hr {{ border-color: #293653; }}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# DATA LOADING + CLEANING
# ---------------------------------------------------------
@st.cache_data(show_spinner="Reading and preparing your Airbnb dataset...")
def load_data(file_bytes):
    data = pd.read_csv(BytesIO(file_bytes), dtype={25: str}, low_memory=False)
    original_duplicate_count = int(data.duplicated().sum())
    data = data.rename(columns={
        'NAME': 'Name', 'host id': 'host_id', 'host name': 'host_name',
        'neighbourhood group': 'neighbourhood_group', 'room type': 'room_type',
        'Construction year': 'Construction_year', 'service fee': 'service_fee',
        'minimum nights': 'minimum_nights', 'number of reviews': 'number_of_reviews',
        'last review': 'last_review', 'reviews per month': 'reviews_per_month',
        'review rate number': 'review_rate_number',
        'calculated host listings count': 'calculated_host_listings_count',
        'availability 365': 'availability_365'
    })
    data = data.drop(columns=['id', 'lat', 'long', 'country code', 'house_rules'], errors='ignore')
    data['neighbourhood_group'] = data['neighbourhood_group'].replace({'brookln': 'Brooklyn', 'manhatan': 'Manhattan'})

    for col in ['price', 'service_fee']:
        if col in data.columns:
            data[col] = pd.to_numeric(data[col].astype(str).str.replace(r'[$,]', '', regex=True), errors='coerce')

    if 'last_review' in data.columns:
        data['last_review'] = pd.to_datetime(data['last_review'], errors='coerce')
        data.loc[data['last_review'] > pd.Timestamp.today(), 'last_review'] = pd.NaT
        data['year'] = data['last_review'].dt.year
        data['Month'] = data['last_review'].dt.month

    # Fill missing numeric values with the mean, and missing text with Unknown.
    for col in data.columns:
        if pd.api.types.is_numeric_dtype(data[col]):
            if data[col].isna().any():
                mean_value = data[col].mean()
                data[col] = data[col].fillna(mean_value if pd.notna(mean_value) else 0)
        elif col != 'last_review':
            data[col] = data[col].fillna('Unknown')

    if 'Construction_year' in data.columns:
        data['Construction_year'] = data['Construction_year'].round().astype('Int64')
    data.attrs['original_duplicate_count'] = original_duplicate_count
    return data


def money(v):
    return f"${v:,.2f}" if pd.notna(v) else "—"


def number(v):
    return f"{v:,.0f}" if pd.notna(v) else "—"


def chart_layout(fig, height=430):
    fig.update_layout(
        template="plotly_dark", paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(color=TEXT, family="Arial"), height=height,
        margin=dict(l=25, r=25, t=65, b=35),
        title=dict(font=dict(size=17, color=TEXT), x=0.02),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=TEXT)),
        hoverlabel=dict(bgcolor="#202B45", font_size=12, font_color=TEXT),
    )
    fig.update_xaxes(gridcolor="#2A3650", zerolinecolor="#2A3650", automargin=True)
    fig.update_yaxes(gridcolor="#2A3650", zerolinecolor="#2A3650", automargin=True)
    return fig


def show_chart(fig, key=None):
    st.plotly_chart(fig, use_container_width=True, config={
        "displayModeBar": True, "displaylogo": False,
        "modeBarButtonsToAdd": ["drawline", "drawopenpath", "eraseshape"],
        "scrollZoom": True, "toImageButtonOptions": {"format": "png", "filename": "airbnb_chart", "scale": 2}
    }, key=key)


def insight(text):
    st.markdown(f'<div class="insight">{text}</div>', unsafe_allow_html=True)


def kpi(label, value):
    st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>', unsafe_allow_html=True)

# ---------------------------------------------------------
# SIDEBAR: UPLOAD, NAVIGATION, DROPDOWN FILTERS
# ---------------------------------------------------------
st.sidebar.title("🏙️ Airbnb Analytics")
st.sidebar.caption("Market intelligence dashboard")
upload = st.sidebar.file_uploader("Upload Airbnb CSV", type=["csv"], help="Your CSV is processed by this app; it does not need to be committed to GitHub.")
if upload is None:
    st.title("Airbnb Market Intelligence")
    st.markdown("Upload your **Airbnb_Open_Data.csv** file from the sidebar to explore the analysis.")
    st.info("The dashboard includes location, pricing, availability, host, customer preference, review and outlier analysis.")
    st.stop()

try:
    df = load_data(upload.getvalue())
except Exception as e:
    st.error(f"Could not read this CSV: {e}")
    st.stop()

required = ['neighbourhood_group', 'neighbourhood', 'room_type', 'price', 'host_id', 'host_name', 'number_of_reviews', 'availability_365', 'review_rate_number']
missing = [c for c in required if c not in df.columns]
if missing:
    st.error("These expected columns are missing: " + ", ".join(missing))
    st.stop()

pages = ["Executive Overview", "Location & Listings", "Pricing Analysis", "Availability Trends", "Host Analysis", "Customer Preferences", "Reviews & Ratings", "Outliers & Data Quality"]
page = st.sidebar.selectbox("Go to analysis", pages)
st.sidebar.divider()
st.sidebar.subheader("Dashboard filters")

def options_for(col):
    return sorted(df[col].dropna().astype(str).unique().tolist())

groups = options_for('neighbourhood_group')
room_options = options_for('room_type')
verification_options = options_for('host_identity_verified') if 'host_identity_verified' in df.columns else []

# Every categorical filter is a single-choice dropdown with an All option.
selected_group = st.sidebar.selectbox(
    "Neighbourhood group",
    ["All"] + groups,
    index=0,
    key="filter_neighbourhood_group"
)

selected_room = st.sidebar.selectbox(
    "Room type",
    ["All"] + room_options,
    index=0,
    key="filter_room_type"
)

if selected_group == "All":
    nb_source = df
else:
    nb_source = df[df['neighbourhood_group'].astype(str) == selected_group]

nb_options = sorted(
    nb_source['neighbourhood'].dropna().astype(str).unique().tolist()
)
selected_nb = st.sidebar.selectbox(
    "Neighbourhood",
    ["All"] + nb_options,
    index=0,
    key="filter_neighbourhood"
)

if verification_options:
    selected_verification = st.sidebar.selectbox(
        "Host verification",
        ["All"] + verification_options,
        index=0,
        key="filter_host_verification"
    )
else:
    selected_verification = "All"

# Apply the selected dropdown filters.
filtered = df.copy()

if selected_group != "All":
    filtered = filtered[
        filtered['neighbourhood_group'].astype(str) == selected_group
    ]

if selected_room != "All":
    filtered = filtered[
        filtered['room_type'].astype(str) == selected_room
    ]

if selected_nb != "All":
    filtered = filtered[
        filtered['neighbourhood'].astype(str) == selected_nb
    ]

if selected_verification != "All" and 'host_identity_verified' in filtered.columns:
    filtered = filtered[
        filtered['host_identity_verified'].astype(str) == selected_verification
    ]

if filtered.empty:
    st.warning("No records match these filters. Please change one or more dropdown selections.")
    st.stop()

st.sidebar.caption(f"Showing {len(filtered):,} of {len(df):,} rows")

# Shared derived metrics
listing_count = filtered['Name'].nunique() if 'Name' in filtered.columns else len(filtered)
avg_price = filtered['price'].mean()
avg_avail = filtered['availability_365'].mean()
host_count = filtered['host_id'].nunique()
review_total = filtered['number_of_reviews'].sum()

# ---------------------------------------------------------
# PAGE 1: EXECUTIVE OVERVIEW
# ---------------------------------------------------------
if page == "Executive Overview":
    st.title("Airbnb Market Intelligence")
    st.caption("Executive summary • Use the sidebar dropdowns to explore a selected market")
    c = st.columns(5)
    vals = [("Total listings", number(listing_count)), ("Average price", money(avg_price)), ("Avg. available days", f"{avg_avail:,.1f}"), ("Unique hosts", number(host_count)), ("Total reviews", number(review_total))]
    for col, (lab, val) in zip(c, vals):
        with col: kpi(lab, val)
    st.write("")
    left, right = st.columns(2)
    with left:
        counts = filtered['neighbourhood_group'].value_counts().reset_index()
        counts.columns = ['Neighbourhood group', 'Listings']
        fig = px.bar(counts, x='Neighbourhood group', y='Listings', color='Listings', color_continuous_scale=MAGMA, title='Listings by Neighbourhood Group', text_auto='.2s')
        show_chart(chart_layout(fig))
    with right:
        rt = filtered['room_type'].value_counts().reset_index()
        rt.columns = ['Room type', 'Listings']
        fig = px.pie(rt, names='Room type', values='Listings', hole=.58, color_discrete_sequence=ROCKET, title='Room Type Mix')
        fig.update_traces(textposition='inside', textinfo='percent+label')
        show_chart(chart_layout(fig))
    left, right = st.columns(2)
    with left:
        top = filtered.groupby('neighbourhood', as_index=False)['Name'].count().nlargest(10, 'Name').sort_values('Name')
        fig = px.bar(top, x='Name', y='neighbourhood', orientation='h', color='Name', color_continuous_scale=MAGMA, title='Top 10 Neighbourhoods by Listings', text='Name')
        show_chart(chart_layout(fig))
    with right:
        p = filtered.groupby('neighbourhood', as_index=False)['price'].mean().nlargest(10, 'price').sort_values('price')
        fig = px.bar(p, x='price', y='neighbourhood', orientation='h', color='price', color_continuous_scale=MAKO, title='Top 10 Neighbourhoods by Average Price', text_auto='.2f')
        show_chart(chart_layout(fig))
    group_avg = filtered.groupby('neighbourhood_group')['price'].mean()
    if not group_avg.empty:
        insight(f"**Price comparison:** {group_avg.idxmax()} has the highest average price among the currently selected groups ({money(group_avg.max())}); {group_avg.idxmin()} has the lowest ({money(group_avg.min())}).")
    st.caption("Note: all KPIs and charts respond to the sidebar filters. Prices and averages reflect the dataset's recorded values and cleaning choices.")

# ---------------------------------------------------------
# PAGE 2: LOCATION & LISTINGS
# ---------------------------------------------------------
elif page == "Location & Listings":
    st.title("Location & Listings Analysis")
    st.caption("Where listings are concentrated, and how room types vary by area.")
    a, b = st.columns(2)
    with a:
        g = filtered['neighbourhood_group'].value_counts().rename_axis('Group').reset_index(name='Listings')
        fig = px.bar(g, x='Group', y='Listings', color='Listings', color_continuous_scale=MAGMA, title='Airbnb Listings Across Neighbourhood Groups', text_auto='.2s')
        show_chart(chart_layout(fig))
    with b:
        n = filtered['neighbourhood'].value_counts().head(15).sort_values().rename_axis('Neighbourhood').reset_index(name='Listings')
        fig = px.bar(n, x='Listings', y='Neighbourhood', orientation='h', color='Listings', color_continuous_scale=MAGMA, title='Top 15 Neighbourhoods by Listings', text='Listings')
        show_chart(chart_layout(fig, 500))
    cross = filtered.groupby(['neighbourhood_group', 'room_type']).size().reset_index(name='Listings')
    fig = px.bar(cross, x='neighbourhood_group', y='Listings', color='room_type', barmode='group', color_discrete_sequence=ROCKET, title='Room Types Across Neighbourhood Groups')
    show_chart(chart_layout(fig, 470))
    if not g.empty:
        insight(f"**Listing concentration:** {g.sort_values('Listings', ascending=False).iloc[0]['Group']} has the most listings in the selected data ({number(g['Listings'].max())}).")

# ---------------------------------------------------------
# PAGE 3: PRICING
# ---------------------------------------------------------
elif page == "Pricing Analysis":
    st.title("Pricing Analysis")
    st.caption("Compare average prices by location and room type, and inspect the price distribution.")
    a, b = st.columns(2)
    with a:
        p = filtered.groupby('neighbourhood', as_index=False)['price'].mean().nlargest(15, 'price').sort_values('price')
        fig = px.bar(p, x='price', y='neighbourhood', orientation='h', color='price', color_continuous_scale=MAKO, title='15 Highest Average-Priced Neighbourhoods', text_auto='.2f')
        show_chart(chart_layout(fig, 500))
    with b:
        by_room = filtered.groupby('room_type', as_index=False)['price'].mean().sort_values('price', ascending=False)
        fig = px.bar(by_room, x='room_type', y='price', color='price', color_continuous_scale=MAGMA, title='Average Price by Room Type', text_auto='.2f')
        show_chart(chart_layout(fig))
    # Cap the displayed histogram at the 99th percentile to make the main distribution readable.
    cap = filtered['price'].quantile(.99)
    price_view = filtered[filtered['price'].between(0, cap)]
    fig = px.histogram(price_view, x='price', nbins=45, marginal='box', color_discrete_sequence=["#E55063"], title='Price Distribution (up to 99th percentile)', labels={'price': 'Price'})
    show_chart(chart_layout(fig, 480))
    if not by_room.empty:
        insight(f"**Room type pricing:** {by_room.iloc[-1]['room_type']} has the highest average price ({money(by_room.iloc[-1]['price'])}) among room types in this filtered dataset.")
    st.caption("The histogram is visually limited to the 99th percentile; the underlying filtered data and KPI averages are not trimmed.")
    if 'service_fee' in filtered.columns:
        x, y = st.columns(2)
        with x: st.metric("Average service fee", money(filtered['service_fee'].mean()))
        with y: st.metric("Median listing price", money(filtered['price'].median()))

# ---------------------------------------------------------
# PAGE 4: AVAILABILITY
# ---------------------------------------------------------
elif page == "Availability Trends":
    st.title("Availability Trends")
    st.caption("Explore availability values and review-date patterns. Availability is constrained to 0–365 days for the main trend chart.")
    valid = filtered[filtered['availability_365'].between(0, 365)].copy()
    a, b = st.columns(2)
    with a:
        fig = px.histogram(valid, x='availability_365', nbins=35, color_discrete_sequence=["#55A68B"], title='Distribution of Available Days', labels={'availability_365': 'Available days in year'})
        show_chart(chart_layout(fig))
    with b:
        avail_nb = valid.groupby('neighbourhood', as_index=False)['availability_365'].mean().nlargest(15, 'availability_365').sort_values('availability_365')
        fig = px.bar(avail_nb, x='availability_365', y='neighbourhood', orientation='h', color='availability_365', color_continuous_scale=CREST, title='15 Neighbourhoods with Highest Average Availability', text_auto='.1f')
        show_chart(chart_layout(fig, 500))
    if 'year' in valid.columns:
        yr = valid.dropna(subset=['year']).groupby('year', as_index=False)['availability_365'].mean()
        if not yr.empty:
            fig = px.line(yr, x='year', y='availability_365', markers=True, color_discrete_sequence=["#55A68B"], title='Average Availability by Year of Last Review')
            show_chart(chart_layout(fig, 420))
    if 'Month' in valid.columns:
        mo = valid.dropna(subset=['Month']).groupby('Month', as_index=False)['availability_365'].mean()
        if not mo.empty:
            mo['Month name'] = pd.to_datetime(mo['Month'], format='%m').dt.strftime('%b')
            fig = px.line(mo, x='Month name', y='availability_365', markers=True, color_discrete_sequence=["#F6B98B"], title='Average Availability by Month of Last Review')
            show_chart(chart_layout(fig, 400))
    insight(f"**Availability check:** {len(filtered) - len(valid):,} rows fall outside the 0–365 day range and are excluded from the availability trend charts, not deleted from the dataset.")
    st.warning("The month chart groups listings by the month of their last review. It is not a true booking-seasonality measure because the dataset does not contain monthly booking or occupancy history.")

# ---------------------------------------------------------
# PAGE 5: HOST ANALYSIS
# ---------------------------------------------------------
elif page == "Host Analysis":
    st.title("Host Analysis")
    st.caption("Host portfolio size, verification status and average review ratings.")
    host = filtered.groupby('host_id', as_index=False).agg(host_name=('host_name', 'first'), listings=('host_id', 'size'), avg_rating=('review_rate_number', 'mean'), avg_price=('price', 'mean'))
    a, b = st.columns(2)
    with a:
        top = host.nlargest(15, 'listings').sort_values('listings')
        fig = px.bar(top, x='listings', y='host_name', orientation='h', color='listings', color_continuous_scale=MAGMA, title='Top 15 Hosts by Listing Count', text='listings', hover_data=['avg_rating', 'avg_price'])
        show_chart(chart_layout(fig, 500))
    with b:
        if 'host_identity_verified' in filtered.columns:
            ver = filtered.groupby('host_identity_verified', as_index=False)['review_rate_number'].mean()
            fig = px.bar(ver, x='host_identity_verified', y='review_rate_number', color='review_rate_number', color_continuous_scale=MAKO, title='Average Rating by Host Verification', text_auto='.2f')
            show_chart(chart_layout(fig))
    fig = px.scatter(host, x='listings', y='avg_rating', size='avg_price', color='avg_rating', color_continuous_scale=ROCKET, hover_name='host_name', hover_data=['avg_price'], title='Host Listing Count vs Average Rating', labels={'listings':'Listings per host','avg_rating':'Average review rating','avg_price':'Average price'})
    show_chart(chart_layout(fig, 480))
    insight(f"**Host portfolio:** the largest host portfolio in the current filter contains {number(host['listings'].max())} listings. Host IDs are used to count hosts because host names can repeat.")

# ---------------------------------------------------------
# PAGE 6: CUSTOMER PREFERENCES
# ---------------------------------------------------------
elif page == "Customer Preferences":
    st.title("Customer Preferences")
    st.caption("Room-type mix, review volume by neighbourhood and minimum-night patterns.")
    a, b = st.columns(2)
    with a:
        room = filtered['room_type'].value_counts().rename_axis('Room type').reset_index(name='Listings')
        fig = px.pie(room, names='Room type', values='Listings', hole=.55, color_discrete_sequence=ROCKET, title='Popularity of Room Types')
        fig.update_traces(textposition='inside', textinfo='percent+label')
        show_chart(chart_layout(fig))
    with b:
        reviews = filtered.groupby('neighbourhood', as_index=False)['number_of_reviews'].sum().nlargest(15, 'number_of_reviews').sort_values('number_of_reviews')
        fig = px.bar(reviews, x='number_of_reviews', y='neighbourhood', orientation='h', color='number_of_reviews', color_continuous_scale=MAGMA, title='Top 15 Neighbourhoods by Total Reviews', text_auto='.2s')
        show_chart(chart_layout(fig, 500))
    if 'minimum_nights' in filtered.columns:
        minstay = filtered['minimum_nights'].value_counts().head(12).sort_values().rename_axis('Minimum nights').reset_index(name='Listings')
        fig = px.bar(minstay, x='Minimum nights', y='Listings', color='Listings', color_continuous_scale=MAKO, title='Most Common Minimum-Night Requirements', text='Listings')
        show_chart(chart_layout(fig, 420))
    top_room = room.iloc[0]
    insight(f"**Room-type preference:** {top_room['Room type']} is the most common room type in the current selection, representing {top_room['Listings'] / room['Listings'].sum():.1%} of filtered listings.")

# ---------------------------------------------------------
# PAGE 7: REVIEWS & RATINGS
# ---------------------------------------------------------
elif page == "Reviews & Ratings":
    st.title("Reviews & Ratings")
    st.caption("Compare rating patterns across neighbourhoods, room types and host verification.")
    a, b = st.columns(2)
    with a:
        ratings = filtered.groupby('neighbourhood', as_index=False).agg(avg_rating=('review_rate_number','mean'), listings=('review_rate_number','size'))
        ratings = ratings[ratings['listings'] >= 3].nlargest(12, 'avg_rating').sort_values('avg_rating')
        fig = px.bar(ratings, x='avg_rating', y='neighbourhood', orientation='h', color='avg_rating', color_continuous_scale=MAKO, title='Highest Rated Neighbourhoods (at least 3 listings)', text_auto='.2f', hover_data=['listings'])
        show_chart(chart_layout(fig, 480))
    with b:
        ratings_low = filtered.groupby('neighbourhood', as_index=False).agg(avg_rating=('review_rate_number','mean'), listings=('review_rate_number','size'))
        ratings_low = ratings_low[ratings_low['listings'] >= 3].nsmallest(12, 'avg_rating').sort_values('avg_rating')
        fig = px.bar(ratings_low, x='avg_rating', y='neighbourhood', orientation='h', color='avg_rating', color_continuous_scale=ROCKET, title='Lowest Rated Neighbourhoods (at least 3 listings)', text_auto='.2f', hover_data=['listings'])
        show_chart(chart_layout(fig, 480))
    by_room = filtered.groupby('room_type', as_index=False)['review_rate_number'].mean()
    fig = px.bar(by_room, x='room_type', y='review_rate_number', color='review_rate_number', color_continuous_scale=MAGMA, title='Average Review Rating by Room Type', text_auto='.2f')
    show_chart(chart_layout(fig, 400))
    if not ratings_low.empty:
        low = ratings_low.iloc[0]
        insight(f"**Lowest average rating in this filtered view:** {low['neighbourhood']} ({low['avg_rating']:.2f}/5 across {int(low['listings'])} listings). A minimum listing count is used to reduce misleading rankings from very small groups.")
    st.caption("Ratings are the dataset's review_rate_number field; they should not be interpreted as verified customer sentiment without checking the source data.")

# ---------------------------------------------------------
# PAGE 8: OUTLIERS & DATA QUALITY
# ---------------------------------------------------------
else:
    st.title("Outliers & Data Quality")
    st.caption("Inspect extreme values and missing-data/duplicate checks without silently removing records.")
    duplicate_count = int(df.attrs.get('original_duplicate_count', df.duplicated().sum()))
    out_range = int((~df['availability_365'].between(0,365)).sum())
    c = st.columns(3)
    with c[0]: st.metric("Exact duplicate rows", number(duplicate_count))
    with c[1]: st.metric("Availability outside 0–365", number(out_range))
    with c[2]: st.metric("Rows in uploaded dataset", number(len(df)))
    a, b = st.columns(2)
    with a:
        p99 = filtered['price'].quantile(.99)
        fig = px.box(filtered[filtered['price'].between(0,p99)], y='price', points='outliers', color_discrete_sequence=["#E55063"], title='Price Box Plot (up to 99th percentile)')
        show_chart(chart_layout(fig))
    with b:
        fig = px.box(filtered, y='availability_365', points='outliers', color_discrete_sequence=["#55A68B"], title='Availability Box Plot (raw values)')
        show_chart(chart_layout(fig))
    if 'availability_365' in filtered.columns:
        extreme = filtered.nlargest(10, 'availability_365')[['Name','neighbourhood_group','neighbourhood','availability_365']]
        st.subheader("Highest availability values")
        st.dataframe(extreme, use_container_width=True, hide_index=True)
    missing_table = df.isna().sum().rename('Missing values').reset_index().rename(columns={'index':'Column'})
    st.subheader("Missing values after preparation")
    st.dataframe(missing_table[missing_table['Missing values'] > 0], use_container_width=True, hide_index=True)
    insight("**Data-quality note:** the notebook found 541 exact duplicate rows in the original dataset. This dashboard reports duplicates but does not automatically delete them, so your analysis remains traceable to the uploaded file.")

# ---------------------------------------------------------
# FOOTER / DATA EXPLORER
# ---------------------------------------------------------
st.divider()
with st.expander("Explore filtered dataset"):
    st.caption("Preview of the records currently selected by the sidebar filters.")
    st.dataframe(filtered.head(500), use_container_width=True, hide_index=True)
    st.download_button("Download filtered data as CSV", data=filtered.to_csv(index=False).encode('utf-8'), file_name='airbnb_filtered_data.csv', mime='text/csv')
st.caption("Airbnb Market Intelligence • Built with Streamlit, Pandas and Plotly")
