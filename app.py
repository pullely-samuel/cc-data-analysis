"""
E-commerce Sales Dashboard

A professional Streamlit dashboard for analyzing e-commerce sales metrics.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from data_loader import (
    load_raw_datasets,
    prepare_sales_data,
    filter_by_date_range,
    prepare_sales_with_products,
    prepare_sales_with_customers,
    prepare_sales_with_reviews,
    calculate_delivery_time,
    get_date_range_string,
)

from business_metrics import (
    calculate_total_revenue,
    calculate_revenue_growth,
    calculate_monthly_revenue,
    calculate_average_monthly_growth,
    calculate_total_orders,
    calculate_order_growth,
    calculate_average_order_value,
    calculate_revenue_by_category,
    calculate_revenue_by_state,
    calculate_average_review_score,
    calculate_average_delivery_time,
    calculate_review_by_delivery_speed,
)

# Page configuration
st.set_page_config(
    page_title="E-commerce Sales Dashboard",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Custom CSS for styling
st.markdown("""
<style>
    .main > div {
        padding-top: 1rem;
    }
    .stMetric {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
    }
    .metric-card {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 0.75rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        height: 100%;
        min-height: 120px;
    }
    .metric-label {
        font-size: 0.875rem;
        color: #6c757d;
        margin-bottom: 0.5rem;
        font-weight: 500;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #212529;
        margin-bottom: 0.25rem;
    }
    .metric-delta-positive {
        color: #198754;
        font-size: 0.875rem;
        font-weight: 500;
    }
    .metric-delta-negative {
        color: #dc3545;
        font-size: 0.875rem;
        font-weight: 500;
    }
    .metric-delta-neutral {
        color: #6c757d;
        font-size: 0.875rem;
        font-weight: 500;
    }
    .chart-container {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.75rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .bottom-card {
        background-color: #ffffff;
        padding: 1.5rem;
        border-radius: 0.75rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        text-align: center;
        min-height: 140px;
    }
    .stars {
        color: #ffc107;
        font-size: 1.5rem;
        letter-spacing: 0.25rem;
    }
    .review-score {
        font-size: 3rem;
        font-weight: 700;
        color: #212529;
    }
    .subtitle {
        font-size: 0.875rem;
        color: #6c757d;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    """Load and cache all datasets."""
    datasets = load_raw_datasets("ecommerce_data")
    return datasets


def get_available_years(orders: pd.DataFrame) -> list:
    """Get list of available years in the data."""
    orders_copy = orders.copy()
    orders_copy["year"] = pd.to_datetime(orders_copy["order_purchase_timestamp"]).dt.year
    return sorted(orders_copy["year"].dropna().unique().astype(int).tolist())


def get_enriched_sales_data(
    datasets: dict,
    start_year: int,
    start_month: int,
    end_year: int,
    end_month: int
) -> pd.DataFrame:
    """Prepare enriched sales data for a given date range."""
    sales_data = prepare_sales_data(
        datasets["orders"],
        datasets["order_items"],
        status_filter=["delivered"]
    )

    filtered_sales = filter_by_date_range(
        sales_data,
        start_year=start_year,
        start_month=start_month,
        end_year=end_year,
        end_month=end_month
    )

    # Enrich with additional data
    filtered_sales = prepare_sales_with_products(filtered_sales, datasets["products"])
    filtered_sales = prepare_sales_with_customers(
        filtered_sales, datasets["orders"], datasets["customers"]
    )
    filtered_sales = prepare_sales_with_reviews(filtered_sales, datasets["reviews"])
    filtered_sales = calculate_delivery_time(filtered_sales)

    return filtered_sales


def format_currency_short(value: float) -> str:
    """Format currency in short form (e.g., $1.2M, $300K)."""
    if value >= 1_000_000:
        return f"${value/1_000_000:.1f}M"
    elif value >= 1_000:
        return f"${value/1_000:.0f}K"
    else:
        return f"${value:.0f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """Format value as percentage with specified decimals."""
    return f"{value * 100:.{decimals}f}%"


def render_kpi_card(label: str, value: str, delta: float = None, show_delta: bool = True):
    """Render a KPI card with optional trend indicator."""
    delta_html = ""
    if show_delta and delta is not None:
        if delta > 0:
            arrow = "^"
            css_class = "metric-delta-positive"
        elif delta < 0:
            arrow = "v"
            css_class = "metric-delta-negative"
        else:
            arrow = "-"
            css_class = "metric-delta-neutral"
        delta_html = f'<div class="{css_class}">{arrow} {format_percentage(delta)} vs previous period</div>'

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)


def create_revenue_trend_chart(
    current_sales: pd.DataFrame,
    previous_sales: pd.DataFrame,
    current_label: str,
    previous_label: str
) -> go.Figure:
    """Create revenue trend line chart with current and previous period."""
    current_monthly = calculate_monthly_revenue(current_sales)
    previous_monthly = calculate_monthly_revenue(previous_sales)

    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    current_monthly["month_name"] = current_monthly["month"].apply(lambda x: month_names[x-1])
    previous_monthly["month_name"] = previous_monthly["month"].apply(lambda x: month_names[x-1])

    fig = go.Figure()

    # Previous period (dashed line)
    fig.add_trace(go.Scatter(
        x=previous_monthly["month_name"],
        y=previous_monthly["revenue"],
        mode="lines+markers",
        name=previous_label,
        line=dict(color="#94a3b8", width=2, dash="dash"),
        marker=dict(size=6),
    ))

    # Current period (solid line)
    fig.add_trace(go.Scatter(
        x=current_monthly["month_name"],
        y=current_monthly["revenue"],
        mode="lines+markers",
        name=current_label,
        line=dict(color="#2563eb", width=3),
        marker=dict(size=8),
    ))

    fig.update_layout(
        title="Monthly Revenue Trend",
        xaxis_title="Month",
        yaxis_title="Revenue",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=40, r=40, t=60, b=40),
        plot_bgcolor="white",
        height=350,
        yaxis=dict(
            tickformat="$,.0f",
            tickprefix="",
            gridcolor="#e5e7eb",
            gridwidth=1,
        ),
        xaxis=dict(
            gridcolor="#e5e7eb",
            gridwidth=1,
        ),
    )

    # Format y-axis as $300K format
    max_val = max(current_monthly["revenue"].max(), previous_monthly["revenue"].max())
    if max_val >= 1_000_000:
        fig.update_yaxes(tickformat=".1s", tickprefix="$")
    else:
        fig.update_yaxes(tickformat=".0s", tickprefix="$")

    return fig


def create_categories_chart(sales_data: pd.DataFrame) -> go.Figure:
    """Create top 10 categories horizontal bar chart."""
    category_revenue = calculate_revenue_by_category(sales_data)
    top_10 = category_revenue.head(10).sort_values("revenue", ascending=True)

    # Create blue gradient colors (lighter for lower values)
    n_bars = len(top_10)
    colors = [f"rgba(37, 99, 235, {0.4 + 0.6 * i / (n_bars - 1)})" for i in range(n_bars)]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=top_10["revenue"],
        y=top_10["category"],
        orientation="h",
        marker=dict(color=colors),
        text=[format_currency_short(v) for v in top_10["revenue"]],
        textposition="outside",
    ))

    fig.update_layout(
        title="Top 10 Categories by Revenue",
        xaxis_title="Revenue",
        yaxis_title="",
        margin=dict(l=40, r=80, t=60, b=40),
        plot_bgcolor="white",
        height=350,
        xaxis=dict(
            gridcolor="#e5e7eb",
            gridwidth=1,
        ),
        showlegend=False,
    )

    # Format x-axis
    max_val = top_10["revenue"].max()
    if max_val >= 1_000_000:
        fig.update_xaxes(tickformat=".1s", tickprefix="$")
    else:
        fig.update_xaxes(tickformat=".0s", tickprefix="$")

    return fig


def create_choropleth_map(sales_data: pd.DataFrame) -> go.Figure:
    """Create US choropleth map of revenue by state."""
    state_revenue = calculate_revenue_by_state(sales_data)

    fig = px.choropleth(
        state_revenue,
        locations="customer_state",
        color="revenue",
        locationmode="USA-states",
        scope="usa",
        color_continuous_scale="Blues",
        labels={"revenue": "Revenue"},
    )

    fig.update_layout(
        title="Revenue by State",
        margin=dict(l=0, r=0, t=60, b=0),
        height=350,
        geo=dict(bgcolor="rgba(0,0,0,0)"),
        coloraxis_colorbar=dict(
            title="Revenue",
            tickformat="$.2s",
        ),
    )

    return fig


def create_delivery_satisfaction_chart(sales_data: pd.DataFrame) -> go.Figure:
    """Create bar chart of satisfaction vs delivery time."""
    review_by_delivery = calculate_review_by_delivery_speed(sales_data)
    review_by_delivery = review_by_delivery[review_by_delivery["delivery_category"] != "Unknown"]

    # Define order and colors
    category_order = ["1-3 days", "4-7 days", "8+ days"]
    colors = ["#22c55e", "#3b82f6", "#f59e0b"]

    # Sort by category order
    review_by_delivery["sort_order"] = review_by_delivery["delivery_category"].apply(
        lambda x: category_order.index(x) if x in category_order else 999
    )
    review_by_delivery = review_by_delivery.sort_values("sort_order")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=review_by_delivery["delivery_category"],
        y=review_by_delivery["avg_review_score"],
        marker=dict(color=colors[:len(review_by_delivery)]),
        text=[f"{v:.2f}" for v in review_by_delivery["avg_review_score"]],
        textposition="outside",
    ))

    fig.update_layout(
        title="Average Review Score by Delivery Time",
        xaxis_title="Delivery Time",
        yaxis_title="Average Review Score",
        margin=dict(l=40, r=40, t=60, b=40),
        plot_bgcolor="white",
        height=350,
        yaxis=dict(
            range=[0, 5.5],
            gridcolor="#e5e7eb",
            gridwidth=1,
        ),
        showlegend=False,
    )

    return fig


def render_delivery_card(current_delivery: float, previous_delivery: float):
    """Render delivery time card with trend indicator."""
    if previous_delivery > 0:
        # Note: for delivery time, lower is better, so we invert the logic
        delta = (current_delivery - previous_delivery) / previous_delivery
        if delta < 0:
            arrow = "v"
            css_class = "metric-delta-positive"  # Faster is positive
        elif delta > 0:
            arrow = "^"
            css_class = "metric-delta-negative"  # Slower is negative
        else:
            arrow = "-"
            css_class = "metric-delta-neutral"
        delta_html = f'<div class="{css_class}">{arrow} {format_percentage(abs(delta))} vs previous period</div>'
    else:
        delta_html = ""

    st.markdown(f"""
    <div class="bottom-card">
        <div class="metric-label">Average Delivery Time</div>
        <div class="metric-value">{current_delivery:.1f} days</div>
        {delta_html}
    </div>
    """, unsafe_allow_html=True)


def render_review_card(avg_score: float):
    """Render review score card with stars."""
    # Generate stars based on score
    full_stars = int(avg_score)
    stars_html = "*" * full_stars + ("*" if avg_score - full_stars >= 0.5 else "")

    st.markdown(f"""
    <div class="bottom-card">
        <div class="review-score">{avg_score:.2f}</div>
        <div class="stars">{stars_html}</div>
        <div class="subtitle">Average Review Score</div>
    </div>
    """, unsafe_allow_html=True)


def main():
    """Main application entry point."""
    # Load data
    datasets = load_data()
    available_years = get_available_years(datasets["orders"])

    # Month names for filters
    month_options = [
        (1, "January"), (2, "February"), (3, "March"), (4, "April"),
        (5, "May"), (6, "June"), (7, "July"), (8, "August"),
        (9, "September"), (10, "October"), (11, "November"), (12, "December")
    ]

    # Header row with title and date filters
    header_col1, header_col2, header_col3, header_col4 = st.columns([3, 1, 1, 1])

    with header_col1:
        st.title("E-commerce Sales Dashboard")

    with header_col2:
        # Year filter - default to 2023
        default_year_index = available_years.index(2023) if 2023 in available_years else len(available_years) - 1
        selected_year = st.selectbox(
            "Year",
            options=available_years,
            index=default_year_index,
            key="year_filter"
        )

    with header_col3:
        # Start month filter
        start_month = st.selectbox(
            "Start Month",
            options=[m[0] for m in month_options],
            format_func=lambda x: month_options[x-1][1],
            index=0,
            key="start_month_filter"
        )

    with header_col4:
        # End month filter
        end_month = st.selectbox(
            "End Month",
            options=[m[0] for m in month_options],
            format_func=lambda x: month_options[x-1][1],
            index=11,
            key="end_month_filter"
        )

    # Validate month range
    if end_month < start_month:
        st.warning(f"End Month cannot be before Start Month. Showing data for {month_options[start_month-1][1]} only.")
        end_month = start_month

    # Define periods
    target_year = selected_year
    baseline_year = selected_year - 1

    # Check if baseline year exists in data
    if baseline_year not in available_years:
        baseline_year = target_year

    target_label = get_date_range_string(target_year, start_month, target_year, end_month)
    baseline_label = get_date_range_string(baseline_year, start_month, baseline_year, end_month)

    # Get filtered data
    target_sales = get_enriched_sales_data(datasets, target_year, start_month, target_year, end_month)
    baseline_sales = get_enriched_sales_data(datasets, baseline_year, start_month, baseline_year, end_month)

    # Calculate metrics
    target_revenue = calculate_total_revenue(target_sales)
    baseline_revenue = calculate_total_revenue(baseline_sales)
    revenue_growth = calculate_revenue_growth(target_revenue, baseline_revenue) if baseline_year != target_year else None

    target_orders = calculate_total_orders(target_sales)
    baseline_orders = calculate_total_orders(baseline_sales)
    order_growth = calculate_order_growth(target_orders, baseline_orders) if baseline_year != target_year else None

    target_aov = calculate_average_order_value(target_sales)
    baseline_aov = calculate_average_order_value(baseline_sales)
    aov_growth = (target_aov - baseline_aov) / baseline_aov if baseline_aov > 0 and baseline_year != target_year else None

    avg_monthly_growth = calculate_average_monthly_growth(target_sales)

    # KPI Row
    st.markdown("---")
    kpi_cols = st.columns(4)

    with kpi_cols[0]:
        render_kpi_card(
            "Total Revenue",
            format_currency_short(target_revenue),
            delta=revenue_growth,
            show_delta=revenue_growth is not None
        )

    with kpi_cols[1]:
        monthly_growth_display = format_percentage(avg_monthly_growth) if pd.notna(avg_monthly_growth) else "N/A"
        render_kpi_card(
            "Monthly Growth",
            monthly_growth_display,
            delta=None,
            show_delta=False
        )

    with kpi_cols[2]:
        render_kpi_card(
            "Average Order Value",
            f"${target_aov:,.2f}",
            delta=aov_growth,
            show_delta=aov_growth is not None
        )

    with kpi_cols[3]:
        render_kpi_card(
            "Total Orders",
            f"{target_orders:,}",
            delta=order_growth,
            show_delta=order_growth is not None
        )

    # Charts Grid (2x2)
    st.markdown("<br>", unsafe_allow_html=True)

    chart_row1_col1, chart_row1_col2 = st.columns(2)

    with chart_row1_col1:
        with st.container():
            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
            revenue_chart = create_revenue_trend_chart(
                target_sales, baseline_sales, target_label, baseline_label
            )
            st.plotly_chart(revenue_chart, width="stretch")
            st.markdown('</div>', unsafe_allow_html=True)

    with chart_row1_col2:
        with st.container():
            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
            categories_chart = create_categories_chart(target_sales)
            st.plotly_chart(categories_chart, width="stretch")
            st.markdown('</div>', unsafe_allow_html=True)

    chart_row2_col1, chart_row2_col2 = st.columns(2)

    with chart_row2_col1:
        with st.container():
            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
            map_chart = create_choropleth_map(target_sales)
            st.plotly_chart(map_chart, width="stretch")
            st.markdown('</div>', unsafe_allow_html=True)

    with chart_row2_col2:
        with st.container():
            st.markdown('<div class="chart-container">', unsafe_allow_html=True)
            delivery_chart = create_delivery_satisfaction_chart(target_sales)
            st.plotly_chart(delivery_chart, width="stretch")
            st.markdown('</div>', unsafe_allow_html=True)

    # Bottom Row
    st.markdown("<br>", unsafe_allow_html=True)
    bottom_col1, bottom_col2 = st.columns(2)

    target_delivery = calculate_average_delivery_time(target_sales)
    baseline_delivery = calculate_average_delivery_time(baseline_sales) if baseline_year != target_year else target_delivery
    avg_review = calculate_average_review_score(target_sales)

    with bottom_col1:
        render_delivery_card(target_delivery, baseline_delivery if baseline_year != target_year else 0)

    with bottom_col2:
        render_review_card(avg_review)


if __name__ == "__main__":
    main()
