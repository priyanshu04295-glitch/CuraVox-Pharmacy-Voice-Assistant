import streamlit as st
import pandas as pd
import sqlite3

from pharmacy_functions import DB_NAME, cancel_order


# =========================
# PAGE CONFIGURATION
# =========================

st.set_page_config(
    page_title="Pharmacy Assistant Dashboard",
    page_icon="💊",
    layout="wide"
)


# =========================
# DATABASE FUNCTIONS
# =========================

def get_data(query, params=()):
    conn = sqlite3.connect(DB_NAME)

    try:
        df = pd.read_sql_query(query, conn, params=params)
        return df

    finally:
        conn.close()


def execute_query(query, params=()):
    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        conn.commit()

    finally:
        conn.close()


# =========================
# SIDEBAR
# =========================

st.sidebar.title("💊 Pharmacy Assistant")

page = st.sidebar.selectbox(
    "Navigation",
    [
        "Dashboard",
        "Medicine Inventory",
        "Order Management"
    ]
)

st.sidebar.markdown("---")

st.sidebar.info(
    "Pharmacy Management System\n\n"
    "Voice-Based Pharmacy Assistant"
)


# =========================
# DASHBOARD PAGE
# =========================

if page == "Dashboard":

    st.title("💊 Pharmacy Management Dashboard")

    # Fetch data
    medicines = get_data(
        "SELECT * FROM medicines"
    )

    orders = get_data(
        "SELECT * FROM orders"
    )

    # Calculate statistics
    total_medicines = len(medicines)

    total_stock = (
        medicines["quantity"].sum()
        if not medicines.empty
        else 0
    )

    total_orders = len(orders)

    total_revenue = (
        orders.loc[
            orders["status"] == "pending",
            "total"
        ].sum()
        if not orders.empty
        else 0
    )

    # =========================
    # STATISTICS CARDS
    # =========================

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "💊 Total Medicines",
        total_medicines
    )

    col2.metric(
        "📦 Total Stock",
        total_stock
    )

    col3.metric(
        "🛒 Total Orders",
        total_orders
    )

    col4.metric(
        "💰 Total Revenue",
        f"₹{total_revenue:.2f}"
    )

    st.markdown("---")

    # =========================
    # REVENUE CHART
    # =========================

    st.subheader("📈 Revenue by Medicine")

    if not orders.empty:

        revenue_data = orders[
            orders["status"] == "pending"
        ].groupby("drug_name")["total"].sum()

        if not revenue_data.empty:

            st.bar_chart(revenue_data)

        else:

            st.info("No revenue data available.")

    else:

        st.info("No orders available.")

    # =========================
    # LOW STOCK ALERT
    # =========================

    st.subheader("⚠️ Low Stock Alert")

    low_stock = medicines[
        medicines["quantity"] < 10
    ]

    if not low_stock.empty:

        st.warning(
            "Some medicines have low stock!"
        )

        st.dataframe(
            low_stock[
                ["name", "quantity"]
            ],
            use_container_width=True
        )

    else:

        st.success(
            "All medicines have sufficient stock."
        )

    st.markdown("---")

    # =========================
    # ORDER STATUS CHART
    # =========================

    st.subheader("📊 Order Status Overview")

    if not orders.empty:

        status_counts = orders[
            "status"
        ].value_counts()

        st.bar_chart(status_counts)

    else:

        st.info("No orders available.")

    # =========================
    # RECENT ORDERS
    # =========================

    st.subheader("🕒 Recent Orders")

    if not orders.empty:

        recent_orders = orders.tail(5)

        st.dataframe(
            recent_orders,
            use_container_width=True
        )

    else:

        st.info("No orders placed yet.")


# =========================
# MEDICINE INVENTORY PAGE
# =========================

elif page == "Medicine Inventory":

    st.title("💊 Medicine Inventory")

    medicines = get_data(
        "SELECT * FROM medicines"
    )

    # =========================
    # SEARCH
    # =========================

    search = st.text_input(
        "🔍 Search Medicine"
    )

    if search:

        medicines = medicines[
            medicines["name"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    st.subheader("📋 Medicine Stock")

    st.dataframe(
        medicines,
        use_container_width=True
    )

    # =========================
    # LOW STOCK
    # =========================

    st.subheader("⚠️ Low Stock Medicines")

    all_medicines = get_data(
        "SELECT * FROM medicines"
    )

    low_stock = all_medicines[
        all_medicines["quantity"] < 10
    ]

    if not low_stock.empty:

        st.dataframe(
            low_stock[
                ["name", "quantity"]
            ],
            use_container_width=True
        )

    else:

        st.success(
            "No low-stock medicines."
        )

    st.markdown("---")

    # =========================
    # RESTOCK MEDICINE
    # =========================

    st.subheader("➕ Restock Medicine")

    medicine_names = get_data(
        "SELECT name FROM medicines"
    )["name"].tolist()

    if medicine_names:

        selected_medicine = st.selectbox(
            "Select Medicine",
            medicine_names
        )

        restock_quantity = st.number_input(
            "Quantity to Add",
            min_value=1,
            step=1
        )

        if st.button("➕ Add Stock"):

            execute_query(
                """
                UPDATE medicines
                SET quantity = quantity + ?
                WHERE name = ?
                """,
                (
                    int(restock_quantity),
                    selected_medicine
                )
            )

            st.success(
                f"Successfully added {restock_quantity} units "
                f"of {selected_medicine}!"
            )

            st.rerun()

    else:

        st.warning(
            "No medicines available."
        )


# =========================
# ORDER MANAGEMENT PAGE
# =========================

elif page == "Order Management":

    st.title("📦 Order Management")

    orders = get_data(
        "SELECT * FROM orders"
    )

    # =========================
    # STATUS FILTER
    # =========================

    status_filter = st.selectbox(
        "Filter Orders by Status",
        [
            "All",
            "pending",
            "cancelled"
        ]
    )

    if status_filter != "All":

        orders = orders[
            orders["status"] == status_filter
        ]

    # =========================
    # SEARCH ORDER
    # =========================

    search_order = st.text_input(
        "🔍 Search Order ID"
    )

    if search_order:

        try:

            order_id = int(search_order)

            orders = orders[
                orders["id"] == order_id
            ]

        except ValueError:

            st.warning(
                "Please enter a valid numeric Order ID."
            )

    # =========================
    # DISPLAY ORDERS
    # =========================

    st.subheader("📋 Orders")

    if not orders.empty:

        st.dataframe(
            orders,
            use_container_width=True
        )

    else:

        st.info(
            "No orders found."
        )

    # =========================
    # CSV EXPORT
    # =========================

    st.subheader("📥 Export Orders")

    if not orders.empty:

        csv_data = orders.to_csv(
            index=False
        )

        st.download_button(
            label="📥 Download Orders CSV",
            data=csv_data,
            file_name="pharmacy_orders.csv",
            mime="text/csv"
        )

    # =========================
    # CANCEL ORDER
    # =========================

    st.markdown("---")

    st.subheader("❌ Cancel Order")

    cancel_order_id = st.number_input(
        "Enter Order ID",
        min_value=1,
        step=1
    )

    if st.button("Cancel Order"):

        result = cancel_order(
            int(cancel_order_id)
        )

        if isinstance(result, dict):

            if result.get("success"):

                st.success(
                    result.get(
                        "message",
                        "Order cancelled successfully."
                    )
                )

            else:

                st.error(
                    result.get(
                        "message",
                        "Unable to cancel order."
                    )
                )

        else:

            st.write(result)

        st.rerun()


# =========================
# FOOTER
# =========================

st.sidebar.markdown("---")

st.sidebar.caption(
    "Made with ❤️ using Streamlit"
)