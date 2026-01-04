"""
Business Metrics Module for E-commerce Analysis

This module provides functions for calculating key business metrics
including revenue, order statistics, product performance, and customer experience.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional


# =============================================================================
# Revenue Metrics
# =============================================================================

def calculate_total_revenue(sales_data: pd.DataFrame, price_col: str = "price") -> float:
    """
    Calculate total revenue from sales data.

    Args:
        sales_data: DataFrame containing sales transactions.
        price_col: Name of the column containing price values.

    Returns:
        Total revenue as a float.
    """
    return sales_data[price_col].sum()


def calculate_revenue_growth(
    current_revenue: float,
    previous_revenue: float
) -> float:
    """
    Calculate percentage revenue growth between two periods.

    Args:
        current_revenue: Revenue for the current period.
        previous_revenue: Revenue for the previous period.

    Returns:
        Growth rate as a decimal (e.g., 0.15 for 15% growth).
        Returns NaN if previous_revenue is zero.
    """
    if previous_revenue == 0:
        return np.nan
    return (current_revenue - previous_revenue) / previous_revenue


def calculate_monthly_revenue(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> pd.DataFrame:
    """
    Calculate revenue aggregated by month.

    Args:
        sales_data: DataFrame with 'year', 'month', and price columns.
        price_col: Name of the column containing price values.

    Returns:
        DataFrame with monthly revenue totals.
    """
    monthly = sales_data.groupby(["year", "month"])[price_col].sum().reset_index()
    monthly.columns = ["year", "month", "revenue"]
    return monthly


def calculate_monthly_growth(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> pd.DataFrame:
    """
    Calculate month-over-month revenue growth rate.

    Args:
        sales_data: DataFrame with 'year', 'month', and price columns.
        price_col: Name of the column containing price values.

    Returns:
        DataFrame with monthly revenue and growth rate.
    """
    monthly = calculate_monthly_revenue(sales_data, price_col)
    monthly["growth_rate"] = monthly["revenue"].pct_change()
    return monthly


def calculate_average_monthly_growth(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> float:
    """
    Calculate average month-over-month growth rate.

    Args:
        sales_data: DataFrame with 'year', 'month', and price columns.
        price_col: Name of the column containing price values.

    Returns:
        Average monthly growth rate as a decimal.
    """
    monthly_growth = calculate_monthly_growth(sales_data, price_col)
    return monthly_growth["growth_rate"].mean()


# =============================================================================
# Order Metrics
# =============================================================================

def calculate_total_orders(sales_data: pd.DataFrame) -> int:
    """
    Calculate total number of unique orders.

    Args:
        sales_data: DataFrame with 'order_id' column.

    Returns:
        Count of unique orders.
    """
    return sales_data["order_id"].nunique()


def calculate_order_growth(
    current_orders: int,
    previous_orders: int
) -> float:
    """
    Calculate percentage order count growth between two periods.

    Args:
        current_orders: Order count for the current period.
        previous_orders: Order count for the previous period.

    Returns:
        Growth rate as a decimal.
        Returns NaN if previous_orders is zero.
    """
    if previous_orders == 0:
        return np.nan
    return (current_orders - previous_orders) / previous_orders


def calculate_average_order_value(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> float:
    """
    Calculate average order value (AOV).

    Args:
        sales_data: DataFrame with 'order_id' and price columns.
        price_col: Name of the column containing price values.

    Returns:
        Average order value as a float.
    """
    order_totals = sales_data.groupby("order_id")[price_col].sum()
    return order_totals.mean()


def calculate_order_status_distribution(
    orders: pd.DataFrame,
    year: Optional[int] = None
) -> pd.DataFrame:
    """
    Calculate distribution of order statuses.

    Args:
        orders: Orders DataFrame with 'order_status' column.
        year: Optional year to filter on (requires 'year' column).

    Returns:
        DataFrame with status counts and percentages.
    """
    if year is not None:
        if "year" not in orders.columns:
            orders = orders.copy()
            orders["year"] = pd.to_datetime(orders["order_purchase_timestamp"]).dt.year
        orders = orders[orders["year"] == year]

    status_counts = orders["order_status"].value_counts()
    status_pct = orders["order_status"].value_counts(normalize=True) * 100

    result = pd.DataFrame({
        "count": status_counts,
        "percentage": status_pct
    })

    return result.reset_index().rename(columns={"index": "order_status"})


# =============================================================================
# Product Metrics
# =============================================================================

def calculate_revenue_by_category(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> pd.DataFrame:
    """
    Calculate revenue by product category.

    Args:
        sales_data: DataFrame with 'product_category_name' and price columns.
        price_col: Name of the column containing price values.

    Returns:
        DataFrame with category revenue sorted descending.
    """
    category_revenue = (
        sales_data
        .groupby("product_category_name")[price_col]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    category_revenue.columns = ["category", "revenue"]
    return category_revenue


def calculate_category_market_share(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> pd.DataFrame:
    """
    Calculate market share percentage by product category.

    Args:
        sales_data: DataFrame with 'product_category_name' and price columns.
        price_col: Name of the column containing price values.

    Returns:
        DataFrame with category revenue and market share percentage.
    """
    category_revenue = calculate_revenue_by_category(sales_data, price_col)
    total_revenue = category_revenue["revenue"].sum()
    category_revenue["market_share_pct"] = (
        category_revenue["revenue"] / total_revenue * 100
    )
    return category_revenue


def calculate_items_per_order(sales_data: pd.DataFrame) -> float:
    """
    Calculate average number of items per order.

    Args:
        sales_data: DataFrame with 'order_id' and 'order_item_id' columns.

    Returns:
        Average items per order.
    """
    items_per_order = sales_data.groupby("order_id")["order_item_id"].count()
    return items_per_order.mean()


# =============================================================================
# Geographic Metrics
# =============================================================================

def calculate_revenue_by_state(
    sales_data: pd.DataFrame,
    price_col: str = "price"
) -> pd.DataFrame:
    """
    Calculate revenue by customer state.

    Args:
        sales_data: DataFrame with 'customer_state' and price columns.
        price_col: Name of the column containing price values.

    Returns:
        DataFrame with state revenue sorted descending.
    """
    state_revenue = (
        sales_data
        .groupby("customer_state")[price_col]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    state_revenue.columns = ["customer_state", "revenue"]
    return state_revenue


def calculate_orders_by_state(sales_data: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate order count by customer state.

    Args:
        sales_data: DataFrame with 'customer_state' and 'order_id' columns.

    Returns:
        DataFrame with state order counts sorted descending.
    """
    state_orders = (
        sales_data
        .groupby("customer_state")["order_id"]
        .nunique()
        .sort_values(ascending=False)
        .reset_index()
    )
    state_orders.columns = ["customer_state", "order_count"]
    return state_orders


# =============================================================================
# Customer Experience Metrics
# =============================================================================

def calculate_average_review_score(
    sales_data: pd.DataFrame,
    review_col: str = "review_score"
) -> float:
    """
    Calculate average review score.

    Args:
        sales_data: DataFrame with review_score column.
        review_col: Name of the column containing review scores.

    Returns:
        Average review score.
    """
    return sales_data[review_col].mean()


def calculate_review_distribution(
    sales_data: pd.DataFrame,
    review_col: str = "review_score"
) -> pd.DataFrame:
    """
    Calculate distribution of review scores.

    Args:
        sales_data: DataFrame with review_score column.
        review_col: Name of the column containing review scores.

    Returns:
        DataFrame with score counts and percentages.
    """
    # Get unique orders to avoid counting items multiple times
    unique_reviews = sales_data.drop_duplicates(subset=["order_id"])

    score_counts = unique_reviews[review_col].value_counts().sort_index()
    score_pct = unique_reviews[review_col].value_counts(normalize=True).sort_index() * 100

    result = pd.DataFrame({
        "count": score_counts,
        "percentage": score_pct
    })

    return result.reset_index().rename(columns={"index": review_col})


def calculate_average_delivery_time(
    sales_data: pd.DataFrame,
    delivery_col: str = "delivery_days"
) -> float:
    """
    Calculate average delivery time in days.

    Args:
        sales_data: DataFrame with delivery_days column.
        delivery_col: Name of the column containing delivery days.

    Returns:
        Average delivery time in days.
    """
    # Get unique orders to avoid counting items multiple times
    unique_orders = sales_data.drop_duplicates(subset=["order_id"])
    return unique_orders[delivery_col].mean()


def calculate_review_by_delivery_speed(
    sales_data: pd.DataFrame,
    delivery_col: str = "delivery_days",
    review_col: str = "review_score"
) -> pd.DataFrame:
    """
    Calculate average review scores by delivery time bucket.

    Args:
        sales_data: DataFrame with delivery_days and review_score columns.
        delivery_col: Name of the column containing delivery days.
        review_col: Name of the column containing review scores.

    Returns:
        DataFrame with average review by delivery speed category.
    """
    from data_loader import categorize_delivery_speed

    # Get unique orders
    unique_orders = sales_data.drop_duplicates(subset=["order_id"]).copy()

    unique_orders["delivery_category"] = unique_orders[delivery_col].apply(
        categorize_delivery_speed
    )

    result = (
        unique_orders
        .groupby("delivery_category")[review_col]
        .agg(["mean", "count"])
        .reset_index()
    )
    result.columns = ["delivery_category", "avg_review_score", "order_count"]

    # Order categories properly
    category_order = ["1-3 days", "4-7 days", "8+ days", "Unknown"]
    result["sort_order"] = result["delivery_category"].apply(
        lambda x: category_order.index(x) if x in category_order else 999
    )
    result = result.sort_values("sort_order").drop("sort_order", axis=1)

    return result


# =============================================================================
# Summary Metrics
# =============================================================================

def generate_kpi_summary(
    current_sales: pd.DataFrame,
    previous_sales: Optional[pd.DataFrame] = None,
    price_col: str = "price"
) -> dict:
    """
    Generate a summary of key performance indicators.

    Args:
        current_sales: Sales DataFrame for the current period.
        previous_sales: Optional sales DataFrame for comparison period.
        price_col: Name of the column containing price values.

    Returns:
        Dictionary containing KPI values and growth rates.
    """
    summary = {
        "total_revenue": calculate_total_revenue(current_sales, price_col),
        "total_orders": calculate_total_orders(current_sales),
        "average_order_value": calculate_average_order_value(current_sales, price_col),
        "avg_monthly_growth": calculate_average_monthly_growth(current_sales, price_col),
    }

    # Add comparison metrics if previous period data provided
    if previous_sales is not None:
        prev_revenue = calculate_total_revenue(previous_sales, price_col)
        prev_orders = calculate_total_orders(previous_sales)
        prev_aov = calculate_average_order_value(previous_sales, price_col)

        summary["revenue_growth"] = calculate_revenue_growth(
            summary["total_revenue"], prev_revenue
        )
        summary["order_growth"] = calculate_order_growth(
            summary["total_orders"], prev_orders
        )
        summary["aov_growth"] = (
            (summary["average_order_value"] - prev_aov) / prev_aov
            if prev_aov > 0 else np.nan
        )

    # Add review and delivery metrics if available
    if "review_score" in current_sales.columns:
        summary["avg_review_score"] = calculate_average_review_score(current_sales)

    if "delivery_days" in current_sales.columns:
        summary["avg_delivery_days"] = calculate_average_delivery_time(current_sales)

    return summary


def format_currency(value: float) -> str:
    """
    Format a numeric value as currency.

    Args:
        value: Numeric value to format.

    Returns:
        Formatted currency string (e.g., '$1,234,567.89').
    """
    return f"${value:,.2f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format a decimal value as a percentage string.

    Args:
        value: Decimal value (e.g., 0.15 for 15%).
        decimals: Number of decimal places.

    Returns:
        Formatted percentage string (e.g., '15.00%').
    """
    return f"{value * 100:.{decimals}f}%"
