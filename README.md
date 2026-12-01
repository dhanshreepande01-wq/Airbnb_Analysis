# 🏙️ Airbnb Market Intelligence Dashboard

An interactive data analytics dashboard built with **Python, Streamlit, Pandas, and Plotly** to explore Airbnb listings, pricing patterns, neighbourhood performance, host activity, customer preferences, availability trends, and data quality.

The dashboard helps users understand the Airbnb market through interactive visualisations, key performance indicators (KPIs), and data-driven insights.

---

## 📌 Project Overview

The Airbnb Market Intelligence Dashboard transforms Airbnb listing data into an interactive analytical experience.

Users can upload their own Airbnb CSV dataset, apply filters, explore different aspects of the market, and download the filtered data for further analysis.

The dashboard focuses on:

- Understanding listing distribution across neighbourhoods.
- Comparing average prices across locations and room types.
- Exploring availability patterns.
- Analysing host performance and verification status.
- Understanding customer preferences.
- Comparing reviews and ratings.
- Identifying outliers and potential data-quality issues.

## ✨ Key Features

- **Interactive dashboard:** Explore data through dynamic charts and visualisations.
- **CSV upload:** Upload the Airbnb dataset directly through the sidebar.
- **Dashboard filters:** Filter the analysis by neighbourhood group, neighbourhood, room type, and host verification status.
- **Dynamic KPIs:** View total listings, average price, available days, unique hosts, and total reviews.
- **Eight analytical sections:** Explore different dimensions of Airbnb market performance.
- **Interactive Plotly charts:** Hover over charts, zoom, pan, and download visualisations.
- **Filtered data explorer:** Preview selected records.
- **CSV export:** Download filtered records for further analysis.
- **Consistent dark theme:** A professional navy-based interface with coordinated visualisation colours.

---

## 📊 Dashboard Sections

The dashboard contains eight analytical sections.

### 1. Executive Overview

Provides a high-level summary of the Airbnb market.

**Includes:**

- Total listings
- Average listing price
- Average available days
- Unique hosts
- Total reviews
- Listings by neighbourhood group
- Room-type distribution
- Top neighbourhoods by listing count
- Neighbourhoods with the highest average prices

### 2. Location & Listings Analysis

Explores where Airbnb properties are concentrated.

**Includes:**

- Listings across neighbourhood groups
- Top 15 neighbourhoods by listing count
- Room-type distribution across neighbourhood groups

### 3. Pricing Analysis

Examines listing prices and differences between property types and locations.

**Includes:**

- Highest average-priced neighbourhoods
- Average price by room type
- Price distribution
- Price box plot and median price
- Average service fee

The price distribution chart is limited to the 99th percentile to make the main distribution easier to understand.

### 4. Availability Trends

Analyses the availability of Airbnb listings.

**Includes:**

- Distribution of available days
- Neighbourhoods with the highest average availability
- Average availability by year of last review
- Average availability by month of last review

**Important:** The monthly chart uses the month of the last review. It does not represent actual booking seasonality or occupancy because the dataset does not contain monthly booking history.

Availability trend charts use values between 0 and 365 days. Values outside this range are excluded from those charts, not deleted from the dataset.

### 5. Host Analysis

Explores host activity and performance.

**Includes:**

- Top 15 hosts by listing count
- Average rating by host verification status
- Relationship between host listing count and average rating
- Average host price

Host IDs are used to identify unique hosts because host names may not be unique.

### 6. Customer Preferences

Explores listing types and review activity.

**Includes:**

- Popularity of different room types
- Neighbourhoods with the highest total reviews
- Most common minimum-night requirements

### 7. Reviews & Ratings

Compares customer ratings across different market segments.

**Includes:**

- Highest-rated neighbourhoods
- Lowest-rated neighbourhoods
- Average rating by room type

Neighbourhood rating comparisons require at least three listings to reduce misleading results from very small groups.

### 8. Outliers & Data Quality

Examines unusual values and data-quality information.

**Includes:**

- Exact duplicate row count
- Availability values outside the 0–365 range
- Price box plot
- Availability box plot
- Highest availability records
- Missing-value summary after data preparation

The dashboard reports duplicate records without automatically deleting them.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Data cleaning, manipulation, and analysis |
| NumPy | Numerical operations |
| Streamlit | Interactive dashboard and web application |
| Plotly Express | Interactive charts and visualisations |
| Plotly Graph Objects | Additional charting capabilities |
| Git & GitHub | Version control and project hosting |
| Streamlit Community Cloud | Dashboard deployment |

---

## 📂 Project Structure

```text
airbnb_analysis/
│
├── app.py
│
├── requirements.txt
│
├── README.md
│
└── .gitignore
```

**File descriptions:**

- `app.py` – Main Streamlit application containing the dashboard, data preparation, filters, KPIs, and visualisations.
- `requirements.txt` – Python dependencies required to run the application.
- `README.md` – Project documentation and user instructions.
- `.gitignore` – Specifies files that should not be uploaded to GitHub.

The Airbnb CSV dataset is uploaded directly through the application and does not need to be committed to the repository.

---

## 🚀 Installation & Setup Guide

Follow these steps to run the dashboard locally.

### Step 1: Clone the Repository

Open your terminal or command prompt and run:

```bash
git clone https://github.com/dhanshreepande01-wq/airbnb_analysis.git
```

### Step 2: Navigate to the Project Folder

```bash
cd airbnb_analysis
```

### Step 3: Install the Required Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Streamlit Application

```bash
streamlit run app.py
```

The dashboard will open in your default browser.

---

## 📦 Requirements

Create a `requirements.txt` file containing:

```text
pandas
numpy
matplotlib
seaborn
plotly
streamlit
```

---

## 📖 How to Use the Dashboard

1. Open the deployed dashboard or run the application locally.
2. Locate the **Upload Airbnb CSV** section in the sidebar.
3. Upload your Airbnb dataset in CSV format.
4. Wait for the application to prepare and process the data.
5. Select an analytical section from the **Go to analysis** navigation dropdown.
6. Apply the available sidebar filters to explore specific neighbourhood groups, neighbourhoods, room types, or host verification categories.
7. Explore the charts and hover over visualisations to view additional information.
8. Open the **Explore filtered dataset** section to preview the selected records.
9. Use the CSV download option to export the filtered dataset.

**Note:** The dashboard expects an Airbnb dataset containing the required columns used by the application, including neighbourhood, room type, price, host information, reviews, availability, and ratings.

---

## 🧹 Data Preparation

The application performs several data preparation steps before displaying the dashboard:

- Renames selected columns into consistent naming conventions.
- Removes unused columns where available.
- Standardises selected neighbourhood group spelling variations.
- Removes currency symbols and commas from price and service-fee values.
- Converts price and service-fee columns into numeric values.
- Converts last-review values into datetime format.
- Extracts year and month from the last-review date.
- Replaces missing numeric values with their column mean.
- Replaces missing text values with `Unknown`.
- Converts construction year into a nullable integer format.
- Records the original number of exact duplicate rows.

These operations prepare the uploaded dataset for analysis while retaining the original duplicate count for data-quality reporting.

---

## 📈 Analytical Objectives

This project was developed to answer questions such as:

- Which neighbourhood groups contain the most Airbnb listings?
- Which neighbourhoods have the highest average listing prices?
- How do prices vary across different room types?
- Which neighbourhoods have the highest availability?
- Which hosts manage the largest number of listings?
- Do verified hosts have different average ratings?
- Which room types are most common?
- Which neighbourhoods receive the highest and lowest average ratings?
- What unusual values and data-quality issues exist in the dataset?

---

## 🌐 Live Dashboard

**Streamlit Application:**  
[Open Airbnb Market Intelligence Dashboard](https://airbnbanalysis-npdd9zx2vy4hbewnawncdl.streamlit.app/)

**GitHub Repository:**  
[View Airbnb Analysis Repository](https://github.com/dhanshreepande01-wq/airbnb_analysis)

---

## 📂 Dataset Source & Acknowledgement

The dataset used in this project is **Airbnb Open Data**, sourced from Kaggle.

**Original Dataset:** [Airbnb Open Data – Kaggle](https://www.kaggle.com/datasets/arianazmoudeh/airbnbopendata)

The dataset was used for educational and analytical purposes.

### How to Download the Dataset

1. Open the Kaggle dataset link above.
2. Download the Airbnb Open Data dataset.
3. Extract the ZIP file if necessary.
4. Locate `Airbnb_Open_Data.csv`.
5. Open the live Streamlit dashboard and upload the CSV file through the sidebar.

---

## 🎯 Project Outcome

The Airbnb Market Intelligence Dashboard demonstrates how Python-based data analysis can be transformed into an interactive business intelligence application.

It combines data preparation, exploratory data analysis, KPI reporting, interactive visualisation, and user-driven filtering into a single application.

The project provides an accessible way to explore Airbnb market patterns and supports data-driven understanding of listing distribution, pricing, host performance, customer preferences, and data quality.

---

**Developed using Python, Streamlit, Pandas, NumPy, Matplotlib, Seaborn, and Plotly.**
