"""
Data Loader Module for E-commerce Analysis

This module provides functions for loading, cleaning, and preparing
e-commerce datasets for analysis.
"""

import pandas as pd
from typing import Tuple, Optional
from pathlib import Path


def load_raw_datasets(data_dir: str = "ecommerce_data") -> dict:
    """
    Load all raw datasets from the specified directory.

    Args:
        data_dir: Path to the directory containing the CSV files.

    Returns:
        Dictionary containing all loaded DataFrames with keys:
        - orders: Order information
        - order_items: Individual items within orders
        - products: Product catalog
        - customers: Customer information
        - reviews: Order reviews
        - payments: Payment information
    """
    data_path = Path(data_dir)

    datasets = {
        "orders": pd.read_csv(data_path / "orders_dataset.csv"),
        "order_items": pd.read_csv(data_path / "order_items_dataset.csv"),
        "products": pd.read_csv(data_path / "products_dataset.csv"),
        "customers": pd.read_csv(data_path / "customers_dataset.csv"),
        "reviews": pd.read_csv(data_path / "order_reviews_dataset.csv"),
        "payments": pd.read_csv(data_path / "order_payments_dataset.csv"),
    }

    return datasets


def convert_datetime_columns(orders: pd.DataFrame) -> pd.DataFrame:
    """
    Convert datetime string columns to pandas datetime objects.

    Args:
        orders: Orders DataFrame with timestamp columns as strings.

    Returns:
        Orders DataFrame with converted datetime columns.
    """
    orders = orders.copy()

    datetime_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for col in datetime_columns:
        if col in orders.columns:
            orders[col] = pd.to_datetime(orders[col], errors="coerce")

    return orders


def add_time_features(df: pd.DataFrame, timestamp_col: str) -> pd.DataFrame:
    """
    Add year, month, and quarter columns based on a timestamp column.

    Args:
        df: DataFrame containing the timestamp column.
        timestamp_col: Name of the timestamp column to extract features from.

    Returns:
        DataFrame with added year, month, and quarter columns.
    """
    df = df.copy()

    if timestamp_col not in df.columns:
        raise ValueError(f"Column '{timestamp_col}' not found in DataFrame")

    timestamp = pd.to_datetime(df[timestamp_col])
    df["year"] = timestamp.dt.year
    df["month"] = timestamp.dt.month
    df["quarter"] = timestamp.dt.quarter

    return df


def prepare_sales_data(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    status_filter: Optional[list] = None
) -> pd.DataFrame:
    """
    Merge orders and order_items to create a comprehensive sales dataset.

    Args:
        orders: Orders DataFrame with order-level information.
        order_items: Order items DataFrame with item-level details.
        status_filter: Optional list of order statuses to include.
            Default includes only 'delivered' orders.

    Returns:
        Merged sales DataFrame with time features added.
    """
    if status_filter is None:
        status_filter = ["delivered"]

    # Convert datetime columns
    orders = convert_datetime_columns(orders)

    # Select relevant columns for merging
    orders_subset = orders[[
        "order_id",
        "customer_id",
        "order_status",
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]].copy()

    items_subset = order_items[[
        "order_id",
        "order_item_id",
        "product_id",
        "seller_id",
        "price",
        "freight_value",
    ]].copy()

    # Merge datasets
    sales_data = pd.merge(items_subset, orders_subset, on="order_id")

    # Filter by status
    sales_data = sales_data[sales_data["order_status"].isin(status_filter)]

    # Add time features
    sales_data = add_time_features(sales_data, "order_purchase_timestamp")

    return sales_data


def filter_by_date_range(
    df: pd.DataFrame,
    start_year: int,
    start_month: int,
    end_year: int,
    end_month: int,
    timestamp_col: str = "order_purchase_timestamp"
) -> pd.DataFrame:
    """
    Filter DataFrame by a date range.

    Args:
        df: DataFrame to filter.
        start_year: Starting year (inclusive).
        start_month: Starting month (inclusive, 1-12).
        end_year: Ending year (inclusive).
        end_month: Ending month (inclusive, 1-12).
        timestamp_col: Name of the timestamp column to filter on.

    Returns:
        Filtered DataFrame containing only rows within the date range.
    """
    df = df.copy()

    timestamp = pd.to_datetime(df[timestamp_col])

    start_date = pd.Timestamp(year=start_year, month=start_month, day=1)
    # End date is the last day of the end month
    end_date = pd.Timestamp(year=end_year, month=end_month, day=1) + pd.offsets.MonthEnd(0)

    mask = (timestamp >= start_date) & (timestamp <= end_date)

    return df[mask]


def filter_by_year(
    df: pd.DataFrame,
    year: int,
    timestamp_col: str = "order_purchase_timestamp"
) -> pd.DataFrame:
    """
    Filter DataFrame by a specific year.

    Args:
        df: DataFrame to filter.
        year: Year to filter for.
        timestamp_col: Name of the timestamp column to filter on.

    Returns:
        Filtered DataFrame containing only rows from the specified year.
    """
    return filter_by_date_range(
        df,
        start_year=year,
        start_month=1,
        end_year=year,
        end_month=12,
        timestamp_col=timestamp_col
    )


def prepare_sales_with_products(
    sales_data: pd.DataFrame,
    products: pd.DataFrame
) -> pd.DataFrame:
    """
    Merge sales data with product information.

    Args:
        sales_data: Sales DataFrame with product_id column.
        products: Products DataFrame with product details.

    Returns:
        Sales DataFrame enriched with product category information.
    """
    products_subset = products[["product_id", "product_category_name"]].copy()

    return pd.merge(sales_data, products_subset, on="product_id", how="left")


def prepare_sales_with_customers(
    sales_data: pd.DataFrame,
    orders: pd.DataFrame,
    customers: pd.DataFrame
) -> pd.DataFrame:
    """
    Merge sales data with customer geographic information.

    Args:
        sales_data: Sales DataFrame with order_id column.
        orders: Orders DataFrame with customer_id mapping.
        customers: Customers DataFrame with geographic information.

    Returns:
        Sales DataFrame enriched with customer state information.
    """
    # Get customer_id from orders if not already present
    if "customer_id" not in sales_data.columns:
        orders_subset = orders[["order_id", "customer_id"]].copy()
        sales_data = pd.merge(sales_data, orders_subset, on="order_id", how="left")

    customers_subset = customers[["customer_id", "customer_state", "customer_city"]].copy()

    return pd.merge(sales_data, customers_subset, on="customer_id", how="left")


def prepare_sales_with_reviews(
    sales_data: pd.DataFrame,
    reviews: pd.DataFrame
) -> pd.DataFrame:
    """
    Merge sales data with review information.

    Args:
        sales_data: Sales DataFrame with order_id column.
        reviews: Reviews DataFrame with review scores.

    Returns:
        Sales DataFrame enriched with review scores.
    """
    reviews_subset = reviews[["order_id", "review_score"]].copy()

    return pd.merge(sales_data, reviews_subset, on="order_id", how="left")


def calculate_delivery_time(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate delivery time in days for each order.

    Args:
        df: DataFrame with order_purchase_timestamp and
            order_delivered_customer_date columns.

    Returns:
        DataFrame with added delivery_days column.
    """
    df = df.copy()

    purchase_time = pd.to_datetime(df["order_purchase_timestamp"])
    delivery_time = pd.to_datetime(df["order_delivered_customer_date"])

    df["delivery_days"] = (delivery_time - purchase_time).dt.days

    return df


def categorize_delivery_speed(days: int) -> str:
    """
    Categorize delivery time into buckets.

    Args:
        days: Number of days for delivery.

    Returns:
        Category string: '1-3 days', '4-7 days', or '8+ days'.
    """
    if pd.isna(days):
        return "Unknown"
    if days <= 3:
        return "1-3 days"
    if days <= 7:
        return "4-7 days"
    return "8+ days"


def get_date_range_string(
    start_year: int,
    start_month: int,
    end_year: int,
    end_month: int
) -> str:
    """
    Create a human-readable date range string.

    Args:
        start_year: Starting year.
        start_month: Starting month (1-12).
        end_year: Ending year.
        end_month: Ending month (1-12).

    Returns:
        Formatted date range string (e.g., 'Jan 2023 - Dec 2023').
    """
    month_names = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]

    start_str = f"{month_names[start_month - 1]} {start_year}"
    end_str = f"{month_names[end_month - 1]} {end_year}"

    if start_str == end_str:
        return start_str
    return f"{start_str} - {end_str}"
