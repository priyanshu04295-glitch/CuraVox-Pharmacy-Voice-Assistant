import streamlit as st
import sqlite3
import pandas as pd

DB_NAME = "pharmacy.db"

st.set_page_config(
    page_title="Pharmacy Dashboard",
    page_icon="💊",
    layout="wide"
)


# =========================
# DATABASE
# =========================

def get_data(query):
    conn = sqlite3.connect(DB_NAME)
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


# =========================
# SIDEBAR
# =========================

st.sidebar.title("💊 Pharmacy Assistant")

page = st.sidebar.selectbox(
    "Navigation",
    ["Dashboard", "Medicine Inventory", "Order Management"]
)


# =========================
# DASHBOARD
# =========================

if page == "Dashboard":

    st.title("📊 Dashboard Overview")

    medicines = get_data("SELECT * FROM medicines")
    orders = get_data("SELECT * FROM orders")

    total_medicines = len(medicines)

    total_stock = (
        medicines["quantity"].sum()
        if not medicines.empty else 0
    )

    total_orders = len(orders)

    total_revenue = (
        orders[orders["status"] != "cancelled"]["total"].sum()
        if not orders.empty else 0
    )

    # Statistics
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("💊 Medicines", total_medicines)
    col2.metric("📦 Total Stock", total_stock)
    col3.metric("📋 Total Orders", total_orders)
    col4.metric("💰 Revenue", f"${total_revenue:.2f}")

    # Revenue Chart
    st.subheader("📈 Revenue Overview")

    if not orders.empty:

        revenue_data = orders[
            orders["status"] != "cancelled"
        ]

        if not revenue_data.empty:

            revenue_by_medicine = revenue_data.groupby(
                "drug_name"
            )["total"].sum()

            st.bar_chart(revenue_by_medicine)

        else:
            st.info("No revenue data available.")

    else:
        st.info("No orders available.")

    # Low Stock Alert
    st.subheader("📦 Low Stock Alert")

    low_stock = medicines[
        medicines["quantity"] <= 10
    ]

    if not low_stock.empty:

        st.warning("⚠️ Low stock detected!")

        st.dataframe(
            low_stock[["name", "quantity"]],
            use_container_width=True,
            hide_index=True
        )

    else:
        st.success("All medicines have sufficient stock.")

    # =========================
    # ORDER STATUS CHART
    # =========================

    st.subheader("📊 Order Status Overview")

    if not orders.empty:

        status_counts = orders["status"].value_counts()

        st.bar_chart(status_counts)

    else:
        st.info("No orders available.")

    # Recent Orders
    st.subheader("📋 Recent Orders")

    if not orders.empty:

        st.dataframe(
            orders.tail(5),
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No orders yet.")


# =========================
# MEDICINE INVENTORY
# =========================

elif page == "Medicine Inventory":

    st.title("💊 Medicine Inventory")

    medicines = get_data(
        "SELECT * FROM medicines"
    )

    if not medicines.empty:

        # Search
        search = st.text_input(
            "🔍 Search medicine"
        )

        if search:

            medicines = medicines[
                medicines["name"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            ]

        # Inventory Table
        st.subheader("All Medicines")

        st.dataframe(
            medicines,
            use_container_width=True,
            hide_index=True
        )

        # =========================
        # RESTOCK MEDICINE
        # =========================

        st.subheader("➕ Restock Medicine")

        medicine_names = get_data(
            "SELECT name FROM medicines"
        )["name"].tolist()

        selected_medicine = st.selectbox(
            "Select Medicine",
            medicine_names
        )

        restock_quantity = st.number_input(
            "Quantity to Add",
            min_value=1,
            step=1
        )

        if st.button("Add Stock"):
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()

            cursor.execute(
                "UPDATE medicines SET quantity = quantity + ? WHERE name = ?",
                (int(restock_quantity), selected_medicine)
            )

            conn.commit()
            conn.close()

            st.success(
                f"Successfully added {restock_quantity} units of {selected_medicine}!"
            )

            st.rerun()

        # Low Stock
        st.subheader("⚠️ Low Stock Medicines")

        low_stock = medicines[
            medicines["quantity"] <= 10
        ]

        if not low_stock.empty:

            st.dataframe(
                low_stock[["name", "quantity"]],
                use_container_width=True,
                hide_index=True
            )

        else:
            st.success("No low-stock medicines.")

    else:
        st.info("No medicines found.")


# =========================
# ORDER MANAGEMENT
# =========================

elif page == "Order Management":

    st.title("📋 Order Management")

    orders = get_data(
        "SELECT * FROM orders"
    )

    if not orders.empty:

        # Status Filter
        st.subheader("🔎 Filter Orders")

        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "pending", "cancelled"]
        )

        if status_filter != "All":

            orders = orders[
                orders["status"] == status_filter
            ]

        # Orders Table
        st.subheader("All Orders")

        st.dataframe(
            orders,
            use_container_width=True,
            hide_index=True
        )

        # CSV Export
        csv_data = orders.to_csv(
            index=False
        )

        st.download_button(
            label="📥 Download Orders CSV",
            data=csv_data,
            file_name="pharmacy_orders.csv",
            mime="text/csv"
        )

        # Search Order
        st.subheader("🔍 Search Order")

        order_id = st.number_input(
            "Enter Order ID",
            min_value=1,
            step=1,
            key="search_order_id"
        )

        if st.button("Search Order"):

            all_orders = get_data(
                "SELECT * FROM orders"
            )

            result = all_orders[
                all_orders["id"] == order_id
            ]

            if not result.empty:

                st.success("Order found!")

                st.dataframe(
                    result,
                    use_container_width=True,
                    hide_index=True
                )

            else:
                st.error("Order not found.")

        # Cancel Order
        st.subheader("❌ Cancel Order")

        cancel_id = st.number_input(
            "Order ID to cancel",
            min_value=1,
            step=1,
            key="cancel_order_id"
        )

        if st.button("Cancel Order"):

            from pharmacy_functions import cancel_order

            result = cancel_order(
                int(cancel_id)
            )

            if result.get("success"):

                st.success(
                    result["message"]
                )

                st.rerun()

            else:

                st.error(
                    result["error"]
                )

    else:

        st.info("No orders available.")


# =========================
# FOOTER
# =========================

st.sidebar.markdown("---")

st.sidebar.caption(
    "Voice-Based Pharmacy Assistant"
)

st.sidebar.caption(
    "Powered by SQLite & Streamlit"
)