import pandas as pd

import matplotlib.pyplot as plt
#Load datasets
orders = pd.read_csv('data/olist_orders_dataset.csv')
order_items = pd.read_csv('data/olist_order_items_dataset.csv')
products = pd.read_csv('data/olist_products_dataset.csv')
customers = pd.read_csv('data/olist_customers_dataset.csv')
order_reviews =pd.read_csv('data/olist_order_reviews_dataset.csv')
print("All datasets loaded!")
#check data
print(orders.head())
orders.info()
#convert all timestamp columns to datetime
date_cols = [
    'order_purchase_timestamp',
    'order_approved_at',
    'order_delivered_carrier_date',
    'order_delivered_customer_date',
    'order_estimated_delivery_date'
]

for col in date_cols:
    orders[col] = pd.to_datetime(orders[col], errors='coerce')
    print(orders.dtypes)    #check conversion

      #handling nulls/delivery status
orders['delivery_status'] = orders.apply(
    lambda row: 'Canceled' if row['order_status']=='canceled'
                else ('Delivered' if pd.notnull(row['order_delivered_customer_date'])
                      else 'In Transit'),
    axis=1
)
print(orders['delivery_status'].value_counts())
      # Check duplicates in order_items
print(order_items.duplicated(subset=['order_id']).sum())  # How many duplicate order_ids

# Check duplicates based on order_id
duplicate_count = order_items.duplicated(subset=['order_id']).sum()
print(f"Duplicate order_ids: {duplicate_count}")

# Drop duplicates if needed
print("Duplicate order_ids before:", order_items.duplicated(subset=['order_id']).sum())
order_items = order_items.drop_duplicates(subset=['order_id'])
print("Duplicate order_ids after:", order_items.duplicated(subset=['order_id']).sum())

#check missing values
print("Missing product_id in order_items:", order_items['product_id'].isnull().sum())
print("Missing customer_id in orders:", orders['customer_id'].isnull().sum())
#check product_id consistency
invalid_products = order_items[~order_items['product_id'].isin(products['product_id'])]

print("Invalid product_ids:", len(invalid_products))

#check customer_id consistency
invalid_customers = orders[~orders['customer_id'].isin(customers['customer_id'])]

print("Invalid customer_ids:", len(invalid_customers))
# Merge orders + order_items
orders_items_merged = pd.merge(
    orders, order_items,
    on='order_id',
    how='left'
)

# Merge products
full_data = pd.merge(
    orders_items_merged, products,
    on='product_id',
    how='left'
)

# Merge customers
full_data = pd.merge(
    full_data, customers,
    on='customer_id',
    how='left'
)

print("Full data shape:", full_data.shape)
full_data.head()

# 1.Revenue Seasonality (Line Plot)
monthly_revenue = full_data.groupby(full_data['order_purchase_timestamp'].dt.to_period('M'))['price'].sum()

plt.figure(figsize=(12,6))
plt.plot(monthly_revenue.index.astype(str), monthly_revenue.values, marker='o', color='blue')
plt.axvline(x='2017-11', color='red', linestyle='--', label='Black Friday')
plt.text(len(monthly_revenue)-2, max(monthly_revenue)*0.95, "Nov (Black Friday)", color='red')
plt.title('Revenue Seasonality (Monthly)', fontsize=14, color='green')
plt.xlabel('Month', color='green')
plt.ylabel('Revenue (BRL)', color='green')
plt.xticks(rotation=45)
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

#2.Delivery accuracy histogram

# Drop rows with missing dates
full_data = full_data.dropna(subset=['order_delivered_customer_date', 'order_estimated_delivery_date'])

# Calculate delivery gap in days
full_data['delivery_gap'] = (
    full_data['order_delivered_customer_date'] - full_data['order_estimated_delivery_date']
).dt.days

# Plot histogram
plt.figure(figsize=(12,6))
plt.hist(full_data['delivery_gap'], bins=50, color='skyblue', edgecolor='black')

plt.title('Delivery Accuracy (Actual - Estimated)',color='green',size=14)
plt.xlabel('Delivery Gap (Days, Negative = Early, Positive = Late)', color='green', fontsize=12)
plt.ylabel('Number of Orders',color='green',size=12)

plt.grid(axis='y')
plt.tight_layout()
plt.show()

# Extra insights
print(full_data['delivery_gap'].describe())
print(full_data['delivery_gap'].skew())

early = (full_data['delivery_gap'] < 0).sum()
on_time = (full_data['delivery_gap'] == 0).sum()
late = (full_data['delivery_gap'] > 0).sum()

print(f"Early: {early}, On-time: {on_time}, Late: {late}")

#3.Category Popularity (Horizontal Bar Chart)
#Goal: Top 10 product categories by order volume.
top_categories = full_data['product_category_name'].value_counts().head(10)
plt.figure(figsize=(12,8))
plt.barh(top_categories.index[::-1], top_categories.values[::-1], color='green')
plt.title('Top 10 Product Categories by Order Volume', fontsize=14)
plt.xlabel('Number of Orders', fontsize=12)
plt.ylabel('Product Category', fontsize=12)
plt.tight_layout()
plt.show()

#1.Sales Velocity (Monthly Revenue – Line Plot)
# Convert to datetime (safe)
# Step 1: Convert Date Column
# =========================================
full_data['order_purchase_timestamp'] = pd.to_datetime(
    full_data['order_purchase_timestamp'], errors='coerce'
)

# Drop null dates
full_data = full_data.dropna(subset=['order_purchase_timestamp'])

# =========================================
# Step 2: Ensure Numeric Columns (IMPORTANT FIX)
# =========================================
full_data['price'] = pd.to_numeric(full_data['price'], errors='coerce')
full_data['freight_value'] = pd.to_numeric(full_data['freight_value'], errors='coerce')

# Fill missing values (optional but safe)
full_data['price'] = full_data['price'].fillna(0)
full_data['freight_value'] = full_data['freight_value'].fillna(0)

# =========================================
# Step 3: Create Total Revenue
# =========================================
full_data['total_revenue'] = full_data['price'] + full_data['freight_value']

# DEBUG CHECK (VERY IMPORTANT)
print("Sample values:")
print(full_data[['price', 'freight_value', 'total_revenue']].head())

print("\nSummary stats:")
print(full_data[['price', 'freight_value', 'total_revenue']].describe())

# =========================================
# Step 4: Create Month-Year Column
# =========================================
full_data['month_year'] = full_data['order_purchase_timestamp'].dt.to_period('M')

# =========================================
# Step 5: Monthly Aggregation
# =========================================
monthly_sales = full_data.groupby('month_year')['total_revenue'].sum()

# Convert index to string for plotting
monthly_sales.index = monthly_sales.index.astype(str)

print("\nMonthly Sales Preview:")
print(monthly_sales.head())

# =========================================
# Step 6: Plot Line Chart
# =========================================
plt.figure(figsize=(12,6))

# Convert to thousands for readability
monthly_sales_k = monthly_sales / 1000

# Use monthly_sales_k for the plot
plt.plot(monthly_sales_k.index.astype(str), monthly_sales_k.values, marker='o', color='blue')

# Highlight November (Black Friday)
plt.axvline(x='2017-11', color='red', linestyle='--', label='Nov Black Friday')
plt.text(len(monthly_sales_k)-2, max(monthly_sales_k)*0.95, "Nov (Black Friday)", color='red')
plt.legend()  # optional

plt.xticks(rotation=45)
plt.title('Sales Revenue (Monthly)', color='green', fontsize=14)
plt.xlabel('Month', color='green')
plt.ylabel('Revenue (Thousands BRL)', color='green', fontsize=12)
plt.grid(True)
plt.show()

#2.Logistics Health: Delivery Gap Histogram
full_data = full_data.dropna(subset=['order_delivered_customer_date','order_estimated_delivery_date'])
full_data['delivery_gap'] = (full_data['order_delivered_customer_date'] - full_data['order_estimated_delivery_date']).dt.days

early = (full_data['delivery_gap'] < 0).sum()
on_time = (full_data['delivery_gap'] == 0).sum()
late = (full_data['delivery_gap'] > 0).sum()
total_orders = len(full_data)

plt.figure(figsize=(12,6))
plt.hist(full_data['delivery_gap'], bins=50, edgecolor='black', color='skyblue')
plt.title('Logistics Health: Delivery Gap', fontsize=14)
plt.xlabel('Delivery Gap (Days, Negative = Early, Positive = Late)', fontsize=12)
plt.ylabel('Number of Orders', fontsize=12)
plt.grid(axis='y', linestyle='--', alpha=0.7)

# Add summary on chart
plt.text(full_data['delivery_gap'].max()*0.5, plt.gca().get_ylim()[1]*0.9, f"Early: {early} ({early/total_orders:.0%})")
plt.text(full_data['delivery_gap'].max()*0.5, plt.gca().get_ylim()[1]*0.85, f"On-time: {on_time} ({on_time/total_orders:.0%})")
plt.text(full_data['delivery_gap'].max()*0.5, plt.gca().get_ylim()[1]*0.8, f"Late: {late} ({late/total_orders:.0%})")
plt.tight_layout()
plt.show()

print("Skewness:", full_data['delivery_gap'].skew())
print(f"Early: {early}, On-time: {on_time}, Late: {late}")

#3.Customer Satisfaction
category_reviews = (
    full_data.merge(order_reviews[['order_id', 'review_score']], on='order_id', how='left')
             .groupby('product_category_name')['review_score']
             .mean()
             .nsmallest(10)  # directly get lowest 10
)

# Clean category names
category_reviews.index = category_reviews.index.str.replace('_', ' ').str.title()

# Plot Horizontal Bar Chart
plt.figure(figsize=(12,8))
bars = plt.barh(category_reviews.index, category_reviews.values, color='tomato')
plt.title('Lowest Rated Product Categories', fontsize=16, color='darkred')
plt.xlabel('Average Review Score', fontsize=12, color='darkred')
plt.ylabel('Product Category', fontsize=12, color='darkred')

# Add numeric labels
for bar in bars:
    plt.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2, f"{bar.get_width():.2f}", va='center')

plt.tight_layout()
plt.show()