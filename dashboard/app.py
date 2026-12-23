import streamlit as st
import plotly.express as px
import pandas as pd
import json
from pathlib import Path


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto | Night Owl Intelligence",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
DATA_DIR = BASE_DIR / "data" / "processed"


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data
def load_report(filename):

    file_path = REPORTS_DIR / filename

    if not file_path.exists():
        return None

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


@st.cache_data
def load_csv(filename):

    file_path = DATA_DIR / filename

    if not file_path.exists():
        return None

    return pd.read_csv(file_path)


# --------------------------------------------------
# FORMATTING FUNCTIONS
# --------------------------------------------------

def format_currency(value):
    return f"₹{value:,.2f}"


def format_number(value):
    return f"{value:,.0f}"


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🌙 Zippto Analytics")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Business Metrics",
        "Customer Intelligence",
        "Experiment Analysis",
        "Demand Forecasting",
        "Business Insights"
    ]
)

st.sidebar.divider()

st.sidebar.caption("Night delivery window: 00:00–04:00 IST")
st.sidebar.caption("Analysis period: Aug–Nov 2026")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🌙 Zippto Night Owl Intelligence")

st.markdown(
    """
    ### Nighttime Business Performance & Customer Intelligence

    Monitor business performance, customer behaviour,
    experiments, demand forecasts, and growth opportunities.
    """
)

st.divider()


# ==================================================
# EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.header("Executive Overview")

    metrics = load_report("business_metrics_summary.json")
    customers = load_report("customer_intelligence_summary.json")

    if metrics is None or customers is None:

        st.warning(
            "Required business metrics or customer intelligence "
            "reports are missing."
        )

    else:

        day_night = metrics["Q6_contribution_margin_by_daypart"]

        night_data = next(
            item for item in day_night
            if item["daypart"] == "Night"
        )

        total_orders = metrics["Q1_total_delivered_orders"]
        night_share = metrics["Q3_night_order_share_pct"]
        repeat_rate = metrics["Q8_night_repeat_rate_pct"]

        st.subheader("Business Performance at a Glance")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Delivered Orders",
            format_number(total_orders)
        )

        col2.metric(
            "Night Order Share",
            f"{night_share:.2f}%"
        )

        col3.metric(
            "Night Repeat Rate",
            f"{repeat_rate:.2f}%"
        )

        col4.metric(
            "Night Contribution / Order",
            format_currency(night_data["cm_per_order"])
        )

        st.caption(
            "Total delivered orders cover the full observation period. "
            "Day/night metrics cover the post-launch period."
        )

        st.divider()

        st.subheader("Key Business Findings")

        st.error(
            f"Nighttime operations generate a negative contribution "
            f"of {format_currency(night_data['cm_per_order'])} per order."
        )

        st.info(
            "Nighttime performance requires profitability improvements "
            "before further expansion."
        )

        st.markdown(
            """
            **Dashboard Sections**

            - Business Metrics: Orders, revenue and contribution.
            - Customer Intelligence: Segmentation and customer behaviour.
            - Experiment Analysis: Free delivery experiment results.
            - Demand Forecasting: Historical demand and forecasts.
            - Business Insights: Growth opportunities and recommendations.
            """
        )


# ==================================================
# BUSINESS METRICS DASHBOARD
# ==================================================

elif page == "Business Metrics":

    st.header("📊 Business Metrics Dashboard")

    metrics = load_report("business_metrics_summary.json")

    if metrics is None:

        st.error("Business metrics report not found.")

    else:

        # KPI CARDS

        st.subheader("Overall Business Performance")

        total_orders = metrics["Q1_total_delivered_orders"]
        night_share = metrics["Q3_night_order_share_pct"]
        repeat_rate = metrics["Q8_night_repeat_rate_pct"]

        day_night = metrics["Q6_contribution_margin_by_daypart"]

        day_data = next(
            item for item in day_night
            if item["daypart"] == "Day"
        )

        night_data = next(
            item for item in day_night
            if item["daypart"] == "Night"
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Delivered Orders",
            format_number(total_orders)
        )

        col2.metric(
            "Night Order Share",
            f"{night_share:.2f}%"
        )

        col3.metric(
            "Night Repeat Rate",
            f"{repeat_rate:.2f}%"
        )

        col4.metric(
            "Night Contribution / Order",
            format_currency(night_data["cm_per_order"]),
            delta=format_currency(
                night_data["cm_per_order"] - day_data["cm_per_order"]
            ),
            delta_color="inverse"
        )

        st.caption(
            "Total delivered orders cover the full observation period. "
            "Day/night metrics below cover the post-launch period."
        )

        st.divider()

        # DAY VS NIGHT PERFORMANCE

        st.subheader("Day vs Night Performance")

        aov_data = pd.DataFrame(metrics["Q4_aov_by_daypart"])
        delivery_data = pd.DataFrame(metrics["Q5_on_time_by_daypart"])

        col1, col2 = st.columns(2)

        with col1:

            fig = px.bar(
                aov_data,
                x="daypart",
                y="aov",
                color="daypart",
                text_auto=".2f",
                title="Average Order Value",
                labels={
                    "daypart": "Daypart",
                    "aov": "Average Order Value (₹)"
                }
            )

            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        with col2:

            fig = px.bar(
                delivery_data,
                x="daypart",
                y="on_time_pct",
                color="daypart",
                text_auto=".2f",
                title="On-Time Delivery Rate",
                labels={
                    "daypart": "Daypart",
                    "on_time_pct": "On-Time Delivery (%)"
                }
            )

            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

        # CONTRIBUTION MARGIN

        st.divider()

        st.subheader("Contribution Margin Analysis")

        col1, col2 = st.columns(2)

        with col1:

            cm_chart = pd.DataFrame(day_night)

            fig = px.bar(
                cm_chart,
                x="daypart",
                y="cm_per_order",
                color="daypart",
                text_auto=".2f",
                title="Contribution Margin per Order",
                labels={
                    "daypart": "Daypart",
                    "cm_per_order": "Contribution per Order (₹)"
                }
            )

            fig.add_hline(y=0, line_dash="dash")
            fig.update_layout(showlegend=False)

            st.plotly_chart(fig, use_container_width=True)

        with col2:

            fig = px.bar(
                cm_chart,
                x="daypart",
                y="cm_pct_of_gmv",
                color="daypart",
                text_auto=".2f",
                title="Contribution Margin as % of GMV",
                labels={
                    "daypart": "Daypart",
                    "cm_pct_of_gmv": "Contribution Margin (%)"
                }
            )

            fig.add_hline(y=0, line_dash="dash")
            fig.update_layout(showlegend=False)

            st.plotly_chart(fig, use_container_width=True)

        # CITY-WISE NET GMV

        st.divider()

        st.subheader("City-wise Business Performance")

        city_data = pd.DataFrame(metrics["Q2_net_gmv_by_city"])

        city_data = city_data.sort_values(
            "net_gmv",
            ascending=True
        )

        fig = px.bar(
            city_data,
            x="net_gmv",
            y="city",
            orientation="h",
            text_auto=",.0f",
            title="Net GMV by City",
            labels={
                "net_gmv": "Net GMV (₹)",
                "city": "City"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            city_data[
                ["city", "orders", "gross_gmv", "refund_gmv", "net_gmv"]
            ].style.format({
                "gross_gmv": "₹{:,.2f}",
                "refund_gmv": "₹{:,.2f}",
                "net_gmv": "₹{:,.2f}"
            }),
            use_container_width=True,
            hide_index=True
        )

        # NIGHTTIME CITY PROFITABILITY

        st.divider()

        st.subheader("Nighttime Profitability by City")

        night_city = pd.DataFrame(metrics["Q7_night_cm_by_city"])

        night_city = night_city.sort_values(
            "cm_per_night_order",
            ascending=True
        )

        fig = px.bar(
            night_city,
            x="city",
            y="cm_per_night_order",
            color="cm_per_night_order",
            text_auto=".2f",
            title="Night Contribution Margin per Order by City",
            labels={
                "city": "City",
                "cm_per_night_order": "Contribution per Order (₹)"
            },
            color_continuous_scale="RdYlGn"
        )

        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, use_container_width=True)

        # REFUND ANALYSIS

        st.divider()

        st.subheader("Refund Rate Analysis")

        refund_data = pd.DataFrame(
            metrics["Q9_refund_rate_by_daypart"]
        )

        fig = px.bar(
            refund_data,
            x="daypart",
            y="refund_rate_pct",
            color="daypart",
            text_auto=".2f",
            title="Refund Rate: Day vs Night",
            labels={
                "daypart": "Daypart",
                "refund_rate_pct": "Refund Rate (%)"
            }
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        # BUSINESS ALERTS

        st.divider()

        st.subheader("⚠️ Business Performance Alerts")

        night_cm = night_data["cm_per_order"]

        if night_cm < 0:

            st.error(
                "Nighttime operations currently have a negative "
                f"contribution margin of {format_currency(night_cm)} "
                "per order."
            )

        else:

            st.success(
                "Nighttime operations currently have a positive "
                f"contribution margin of {format_currency(night_cm)} "
                "per order."
            )

        refund_night = next(
            item for item in refund_data.to_dict("records")
            if item["daypart"] == "Night"
        )

        refund_day = next(
            item for item in refund_data.to_dict("records")
            if item["daypart"] == "Day"
        )

        if refund_night["refund_rate_pct"] > refund_day["refund_rate_pct"]:

            st.warning(
                f"Nighttime refund rate ({refund_night['refund_rate_pct']:.2f}%) "
                f"is higher than daytime refund rate "
                f"({refund_day['refund_rate_pct']:.2f}%)."
            )

        delivery_night = next(
            item for item in delivery_data.to_dict("records")
            if item["daypart"] == "Night"
        )

        delivery_day = next(
            item for item in delivery_data.to_dict("records")
            if item["daypart"] == "Day"
        )

        if delivery_night["on_time_pct"] > delivery_day["on_time_pct"]:

            st.success(
                f"Nighttime on-time delivery "
                f"({delivery_night['on_time_pct']:.2f}%) is higher "
                f"than daytime delivery ({delivery_day['on_time_pct']:.2f}%)."
            )

        best_city = night_city.iloc[-1]

        st.info(
            f"{best_city['city']} has the strongest nighttime contribution "
            f"per order among the four cities, at "
            f"{format_currency(best_city['cm_per_night_order'])}. "
            "Check its profitability before considering expansion."
        )

        # STORE NIGHT AUDIT

        st.divider()

        st.subheader("Store-Night Cost Audit")

        audit = metrics["store_night_audit"]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Night-Enabled Stores",
            audit["night_enabled_stores"]
        )

        col2.metric(
            "Store-Nights",
            audit["store_nights"]
        )

        col3.metric(
            "Total Fixed Cost",
            format_currency(audit["total_fixed_cost"])
        )

        col4.metric(
            "Zero-Order Store-Nights",
            audit["zero_order_store_nights"]
        )

        unallocated_cost = audit["unallocated_zero_order_cost"]

        if unallocated_cost == 0:

            st.success(
                "Store-night cost allocation is complete. "
                "No fixed costs remain unallocated."
            )

        else:

            st.warning(
                f"{format_currency(unallocated_cost)} in fixed costs "
                "remain unallocated due to zero-order store-nights."
            )


# ==================================================
# CUSTOMER INTELLIGENCE DASHBOARD
# ==================================================

elif page == "Customer Intelligence":

    st.header("👥 Customer Intelligence Dashboard")

    customer_report = load_report("customer_intelligence_summary.json")
    retention_report = load_report("customer_retention_summary.json")
    behavior_report = load_report("daytime_behavior_summary.json")

    segment_data = load_csv("customer_segment_summary.csv")
    city_data = load_csv("customer_city_summary.csv")
    retention_data = load_csv("monthly_customer_retention.csv")
    behavior_data = load_csv("daytime_behavior_summary.csv")

    if any(
        item is None
        for item in [
            customer_report,
            retention_report,
            behavior_report,
            segment_data,
            city_data,
            retention_data,
            behavior_data
        ]
    ):

        st.error(
            "One or more customer intelligence reports or datasets are missing. "
            "Please verify the files in reports/ and data/processed/."
        )

    else:

        opportunities = load_report("business_insights_summary.json")

        if opportunities is None:

            st.error("Business insights report is missing.")

        else:

            customer_opportunities = opportunities["customer_opportunities"]

            # CUSTOMER OVERVIEW

            st.subheader("Customer Overview")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Total Customers",
                format_number(customer_report["total_customers"])
            )

            col2.metric(
                "Purchasing Customers",
                format_number(customer_report["purchasing_customers"])
            )

            col3.metric(
                "Non-Purchasing Customers",
                format_number(customer_report["non_purchasing_customers"])
            )

            col4.metric(
                "Total Net Customer Spend",
                f"₹{customer_report['total_net_customer_spend'] / 10000000:.2f} Cr"
            )

            st.caption(
                "Customer-level metrics cover the full observation period. "
                "Net spend accounts for discounts, refunds and delivery fees."
            )

            st.divider()

            # CUSTOMER SEGMENTATION

            st.subheader("Customer Segmentation")

            segment_order = [
                "High Value",
                "Medium Value",
                "Low Value",
                "No Purchase"
            ]

            segment_data["customer_segment"] = pd.Categorical(
                segment_data["customer_segment"],
                categories=segment_order,
                ordered=True
            )

            segment_data = segment_data.sort_values("customer_segment")

            col1, col2 = st.columns(2)

            with col1:

                fig = px.pie(
                    segment_data,
                    names="customer_segment",
                    values="customers",
                    title="Customer Distribution by Segment",
                    hole=0.45
                )

                st.plotly_chart(fig, use_container_width=True)

            with col2:

                fig = px.bar(
                    segment_data,
                    x="customer_segment",
                    y="total_spend",
                    color="customer_segment",
                    text_auto=",.0f",
                    title="Total Customer Spend by Segment",
                    labels={
                        "customer_segment": "Customer Segment",
                        "total_spend": "Total Spend (₹)"
                    }
                )

                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

            st.markdown("**Customer Segment Details**")

            st.dataframe(
                segment_data[
                    [
                        "customer_segment",
                        "customers",
                        "orders",
                        "average_spend",
                        "total_spend"
                    ]
                ].style.format({
                    "customers": "{:,.0f}",
                    "orders": "{:,.0f}",
                    "average_spend": "₹{:,.2f}",
                    "total_spend": "₹{:,.2f}"
                }),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Segments are based on net spending among purchasing customers: "
                "High Value is the top 20%, Medium Value the middle 60%, "
                "and Low Value the bottom 20%. These are spend-based segments, "
                "not direct measures of profitability."
            )

            st.divider()

            # CITY-WISE CUSTOMER INTELLIGENCE

            st.subheader("City-wise Customer Intelligence")

            col1, col2 = st.columns(2)

            with col1:

                fig = px.bar(
                    city_data.sort_values("customers", ascending=False),
                    x="city",
                    y="customers",
                    color="city",
                    text_auto=",.0f",
                    title="Customer Distribution by City",
                    labels={
                        "city": "City",
                        "customers": "Customers"
                    }
                )

                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

            with col2:

                fig = px.bar(
                    city_data.sort_values("total_spend", ascending=False),
                    x="city",
                    y="total_spend",
                    color="city",
                    text_auto=",.2s",
                    title="Customer Spend by City",
                    labels={
                        "city": "City",
                        "total_spend": "Total Spend (₹)"
                    }
                )

                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, use_container_width=True)

            st.dataframe(
                city_data[
                    [
                        "city",
                        "customers",
                        "purchasing_customers",
                        "total_orders",
                        "total_spend",
                        "average_spend"
                    ]
                ].style.format({
                    "customers": "{:,.0f}",
                    "purchasing_customers": "{:,.0f}",
                    "total_orders": "{:,.0f}",
                    "total_spend": "₹{:,.2f}",
                    "average_spend": "₹{:,.2f}"
                }),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "City average spend is calculated across registered customers, "
                "including customers with no purchases."
            )

            st.divider()

            # DAY AND NIGHT CUSTOMER BEHAVIOUR

            st.subheader("Day vs Night Customer Behaviour")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Nighttime Customers",
                format_number(behavior_report["nighttime_customers"])
            )

            col2.metric(
                "Day & Night Customers",
                format_number(behavior_report["day_and_night_customers"])
            )

            col3.metric(
                "Night-Only Customers",
                format_number(behavior_report["night_only_customers"])
            )

            col4.metric(
                "Cross-Shopping Rate",
                f"{behavior_report['cross_shopping_rate_pct']:.2f}%"
            )

            col1, col2 = st.columns(2)

            with col1:

                behavior_chart = behavior_data[
                    behavior_data["behavior_segment"] != "No Purchase"
                ]

                fig = px.pie(
                    behavior_chart,
                    names="behavior_segment",
                    values="customers",
                    title="Purchasing Customers by Day/Night Behaviour",
                    hole=0.45
                )

                st.plotly_chart(fig, use_container_width=True)

            with col2:

                behavior_orders = behavior_data[
                    behavior_data["behavior_segment"] != "No Purchase"
                ].copy()

                behavior_orders = behavior_orders.melt(
                    id_vars=["behavior_segment"],
                    value_vars=["daytime_orders", "nighttime_orders"],
                    var_name="daypart",
                    value_name="orders"
                )

                behavior_orders["daypart"] = behavior_orders["daypart"].replace({
                    "daytime_orders": "Daytime",
                    "nighttime_orders": "Nighttime"
                })

                fig = px.bar(
                    behavior_orders,
                    x="behavior_segment",
                    y="orders",
                    color="daypart",
                    barmode="group",
                    title="Daytime vs Nighttime Orders by Customer Segment",
                    labels={
                        "behavior_segment": "Customer Behaviour",
                        "orders": "Orders",
                        "daypart": "Daypart"
                    }
                )

                st.plotly_chart(fig, use_container_width=True)

            st.markdown("**Customer Behaviour Details**")

            st.dataframe(
                behavior_data[
                    [
                        "behavior_segment",
                        "customers",
                        "total_orders",
                        "daytime_orders",
                        "nighttime_orders",
                        "daytime_spend",
                        "nighttime_spend"
                    ]
                ].style.format({
                    "customers": "{:,.0f}",
                    "total_orders": "{:,.0f}",
                    "daytime_orders": "{:,.0f}",
                    "nighttime_orders": "{:,.0f}",
                    "daytime_spend": "₹{:,.2f}",
                    "nighttime_spend": "₹{:,.2f}"
                }),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Behavioural spending accounts for merchandise GMV, "
                "discounts, attributed refunds and delivery fees. "
                "Refunds are attributed to the original order's daypart."
            )

            st.info(
                f"{behavior_report['cross_shopping_rate_pct']:.2f}% of nighttime "
                "customers also shop during the daytime, indicating strong "
                "cross-shopping behaviour."
            )

            st.divider()

            # CUSTOMER RETENTION

            st.subheader("Customer Retention & Repeat Purchases")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Repeat Customers",
                format_number(retention_report["repeat_customers"])
            )

            col2.metric(
                "One-Time Customers",
                format_number(retention_report["one_time_customers"])
            )

            col3.metric(
                "Overall Repeat Rate",
                f"{retention_report['overall_repeat_rate_pct']:.2f}%"
            )

            col4.metric(
                "Nighttime Repeat Rate",
                f"{retention_report['nighttime_repeat_rate_pct']:.2f}%"
            )

            repeat_comparison = pd.DataFrame({
                "Customer Group": ["Daytime", "Nighttime"],
                "Repeat Rate (%)": [
                    retention_report["daytime_repeat_rate_pct"],
                    retention_report["nighttime_repeat_rate_pct"]
                ]
            })

            fig = px.bar(
                repeat_comparison,
                x="Customer Group",
                y="Repeat Rate (%)",
                color="Customer Group",
                text_auto=".2f",
                title="Daytime vs Nighttime Repeat Purchase Rate"
            )

            fig.update_layout(showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

            st.divider()

            # MONTHLY COHORT RETENTION

            st.subheader("Monthly Customer Cohort Retention")

            pivot_retention = retention_data.pivot(
                index="cohort_month",
                columns="cohort_age",
                values="retention_pct"
            )

            fig = px.imshow(
                pivot_retention,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale="Blues",
                labels={
                    "x": "Months Since First Purchase",
                    "y": "First Purchase Cohort",
                    "color": "Retention (%)"
                },
                title="Customer Retention by First Purchase Cohort"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(
                retention_data.style.format({
                    "active_customers": "{:,.0f}",
                    "cohort_size": "{:,.0f}",
                    "retention_pct": "{:.2f}%"
                }),
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Cohorts are based on first observed purchase month, not signup "
                "month. November 2026 is a partial observation period. "
                "Retention may increase in later months when customers reactivate."
            )

            st.divider()

            # CUSTOMER OPPORTUNITIES

            st.subheader("🎯 Customer Growth Opportunities")

            opportunity_col1, opportunity_col2 = st.columns(2)

            with opportunity_col1:

                st.metric(
                    "Day-Only Customers",
                    format_number(customer_opportunities["day_only_customers"])
                )

                st.info(
                    "Potential opportunity: encourage selected daytime-only "
                    "customers to try nighttime delivery through targeted campaigns."
                )

            with opportunity_col2:

                st.metric(
                    "High-Value Customers",
                    format_number(customer_opportunities["high_value_customers"])
                )

                st.success(
                    "Prioritize high-value customer retention through personalized "
                    "offers, loyalty rewards and reliable service."
                )

            st.metric(
                "High-Value Customer Spend",
                f"₹{customer_opportunities['high_value_customer_spend'] / 10000000:.2f} Cr"
            )

            st.caption(
                "Customer opportunities are based on historical observed behaviour. "
                "Campaign performance should be validated through controlled tests."
            )


# ==================================================
# EXPERIMENT ANALYSIS DASHBOARD
# ==================================================

elif page == "Experiment Analysis":

    st.header("🧪 Free Delivery Experiment Analysis")

    experiment = load_report("experiment_results.json")
    weekly_data = load_csv("experiment_weekly_results.csv")

    if experiment is None or weekly_data is None:

        st.error(
            "Experiment report or weekly results file is missing."
        )

    else:

        groups = pd.DataFrame(experiment["group_results"])

        control = groups[
            groups["experiment_group"] == "control"
        ].iloc[0]

        treatment = groups[
            groups["experiment_group"] == "free_delivery"
        ].iloc[0]

        # EXPERIMENT OVERVIEW

        st.subheader("Experiment Overview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Assigned Users",
            format_number(experiment["assigned_users"])
        )

        col2.metric(
            "Control Group",
            format_number(experiment["group_sizes"]["control"])
        )

        col3.metric(
            "Free Delivery Group",
            format_number(experiment["group_sizes"]["free_delivery"])
        )

        st.caption("Experiment: Free Delivery vs Control")

        st.divider()

        # KEY PERFORMANCE INDICATORS

        st.subheader("Control vs Free Delivery")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Conversion Rate",
            f"{treatment['conversion_rate_pct']:.2f}%",
            delta=f"{experiment['treatment_lift_pct']['conversion_rate_lift_pct']:.2f}%"
        )

        col2.metric(
            "Orders per User",
            f"{treatment['orders_per_assigned_user']:.3f}",
            delta=f"{experiment['treatment_lift_pct']['orders_per_user_lift_pct']:.2f}%"
        )

        col3.metric(
            "GMV per User",
            format_currency(treatment["gmv_per_assigned_user"]),
            delta=f"{experiment['treatment_lift_pct']['gmv_per_user_lift_pct']:.2f}%"
        )

        col4.metric(
            "Contribution per User",
            format_currency(treatment["cm_per_assigned_user"]),
            delta=f"{experiment['treatment_lift_pct']['contribution_per_user_lift_pct']:.2f}%",
            delta_color="inverse"
        )

        st.divider()

        # COMPARISON CHARTS
        # Separate charts prevent incompatible units from sharing an axis.

        st.subheader("Performance Comparison")

        conversion_comparison = pd.DataFrame({
            "Experiment Group": ["Control", "Free Delivery"],
            "Conversion Rate (%)": [
                control["conversion_rate_pct"],
                treatment["conversion_rate_pct"]
            ]
        })

        fig = px.bar(
            conversion_comparison,
            x="Experiment Group",
            y="Conversion Rate (%)",
            color="Experiment Group",
            text_auto=".2f",
            title="Conversion Rate Comparison"
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        orders_comparison = pd.DataFrame({
            "Experiment Group": ["Control", "Free Delivery"],
            "Orders per User": [
                control["orders_per_assigned_user"],
                treatment["orders_per_assigned_user"]
            ]
        })

        fig = px.bar(
            orders_comparison,
            x="Experiment Group",
            y="Orders per User",
            color="Experiment Group",
            text_auto=".3f",
            title="Orders per Assigned User"
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        money_comparison = pd.DataFrame({
            "Experiment Group": ["Control", "Free Delivery"],
            "GMV per User (₹)": [
                control["gmv_per_assigned_user"],
                treatment["gmv_per_assigned_user"]
            ]
        })

        fig = px.bar(
            money_comparison,
            x="Experiment Group",
            y="GMV per User (₹)",
            color="Experiment Group",
            text_auto=".2f",
            title="GMV per Assigned User"
        )

        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        contribution_comparison = pd.DataFrame({
            "Experiment Group": ["Control", "Free Delivery"],
            "Contribution per User (₹)": [
                control["cm_per_assigned_user"],
                treatment["cm_per_assigned_user"]
            ]
        })

        fig = px.bar(
            contribution_comparison,
            x="Experiment Group",
            y="Contribution per User (₹)",
            color="Experiment Group",
            text_auto=".2f",
            title="Contribution per Assigned User"
        )

        fig.add_hline(y=0, line_dash="dash")
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

        comparison_metrics = pd.DataFrame({
            "Metric": [
                "Conversion Rate (%)",
                "Orders per User",
                "AOV (₹)",
                "GMV per User (₹)",
                "Contribution per User (₹)"
            ],
            "Control": [
                control["conversion_rate_pct"],
                control["orders_per_assigned_user"],
                control["aov"],
                control["gmv_per_assigned_user"],
                control["cm_per_assigned_user"]
            ],
            "Free Delivery": [
                treatment["conversion_rate_pct"],
                treatment["orders_per_assigned_user"],
                treatment["aov"],
                treatment["gmv_per_assigned_user"],
                treatment["cm_per_assigned_user"]
            ]
        })

        st.dataframe(
            comparison_metrics.style.format({
                "Control": "{:,.2f}",
                "Free Delivery": "{:,.2f}"
            }),
            use_container_width=True,
            hide_index=True
        )

        contribution_difference = (
            treatment["cm_per_assigned_user"]
            - control["cm_per_assigned_user"]
        )

        st.info(
            f"Absolute contribution change per assigned user: "
            f"{format_currency(contribution_difference)}."
        )

        st.divider()

        # WEEKLY PERFORMANCE

        st.subheader("Weekly Experiment Performance")

        weekly_orders = px.line(
            weekly_data,
            x="week",
            y="orders_per_assigned_user",
            color="experiment_group",
            markers=True,
            title="Weekly Orders per Assigned User",
            labels={
                "week": "Experiment Week",
                "orders_per_assigned_user": "Orders per User",
                "experiment_group": "Group"
            }
        )

        st.plotly_chart(weekly_orders, use_container_width=True)

        weekly_conversion = px.line(
            weekly_data,
            x="week",
            y="conversion_rate_pct",
            color="experiment_group",
            markers=True,
            title="Weekly Conversion Rate",
            labels={
                "week": "Experiment Week",
                "conversion_rate_pct": "Conversion Rate (%)",
                "experiment_group": "Group"
            }
        )

        st.plotly_chart(weekly_conversion, use_container_width=True)

        st.caption(
            "Weekly results are descriptive trends and do not constitute "
            "a formal treatment-by-week interaction test."
        )

        st.divider()

        # STATISTICAL SIGNIFICANCE

        st.subheader("Statistical Significance")

        conversion_test = experiment["conversion_statistical_test"]
        customer_tests = experiment["customer_level_statistical_tests"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Conversion p-value",
            f"{conversion_test['p_value']:.4f}"
        )

        col2.metric(
            "Night Orders p-value",
            f"{customer_tests['night_orders']['p_value']:.2e}"
        )

        col3.metric(
            "Night Contribution p-value",
            f"{customer_tests['night_contribution']['p_value']:.2e}"
        )

        st.markdown("**Conversion Rate: 95% Confidence Intervals**")

        ci = conversion_test["confidence_intervals_pct"]

        ci_data = pd.DataFrame({
            "Group": ["Control", "Free Delivery"],
            "Lower Bound": [
                ci["control"][0],
                ci["free_delivery"][0]
            ],
            "Upper Bound": [
                ci["control"][1],
                ci["free_delivery"][1]
            ]
        })

        st.dataframe(
            ci_data.style.format({
                "Lower Bound": "{:.3f}%",
                "Upper Bound": "{:.3f}%"
            }),
            use_container_width=True,
            hide_index=True
        )

        if conversion_test["p_value"] < 0.05:

            st.success(
                "The conversion rate difference is statistically significant."
            )

        else:

            st.warning(
                "The conversion rate difference is not statistically significant "
                "at the 5% significance level."
            )

        st.divider()

        # BUSINESS INTERPRETATION

        st.subheader("Business Interpretation")

        st.info(
            f"Orders per assigned user changed by "
            f"{experiment['treatment_lift_pct']['orders_per_user_lift_pct']:.2f}%."
        )

        st.info(
            f"GMV per assigned user changed by "
            f"{experiment['treatment_lift_pct']['gmv_per_user_lift_pct']:.2f}%."
        )

        if contribution_difference < 0:

            st.error(
                f"Contribution per assigned user decreased by "
                f"{format_currency(abs(contribution_difference))}."
            )

        else:

            st.success(
                f"Contribution per assigned user increased by "
                f"{format_currency(contribution_difference)}."
            )

        st.info(
            "The experiment increased ordering activity and GMV per assigned "
            "user, but reduced contribution per assigned user. The conversion "
            "rate difference was not statistically significant."
        )

        st.subheader("Final Recommendation")

        st.warning(
            """
            Do not introduce universal free delivery based on these results.

            Recommended actions:

            1. Test free delivery for selected customer segments.
            2. Introduce minimum basket values.
            3. Prioritize high-value and repeat nighttime customers.
            4. Monitor contribution per customer, not just order growth.
            5. Run further controlled experiments before scaling.
            """
        )


# ==================================================
# DEMAND FORECASTING DASHBOARD
# ==================================================

elif page == "Demand Forecasting":

    st.header("📈 Demand Forecasting Dashboard")

    forecast_report = load_report("demand_forecasting_summary.json")

    forecast_data = load_csv("seven_day_demand_forecast.csv")
    city_data = load_csv("city_demand_summary.csv")
    hourly_data = load_csv("hourly_demand.csv")

    if any(
        item is None
        for item in [
            forecast_report,
            forecast_data,
            city_data,
            hourly_data
        ]
    ):

        st.error(
            "One or more demand forecasting reports or datasets are missing."
        )

    else:

        # HISTORICAL DEMAND OVERVIEW

        st.subheader("Historical Demand Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Observed Days",
            forecast_report["total_observed_days"]
        )

        col2.metric(
            "Total Orders",
            format_number(forecast_report["total_orders"])
        )

        col3.metric(
            "Average Daily Orders",
            format_number(forecast_report["average_daily_orders"])
        )

        col4.metric(
            "Average Night Orders",
            format_number(forecast_report["average_daily_night_orders"])
        )

        st.caption(
            "Historical dataset: August 3–November 22, 2026."
        )

        st.divider()

        # MODEL PERFORMANCE

        st.subheader("Forecast Model Performance")

        model_metrics = forecast_report["forecast_metrics"]

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Forecast Model",
            forecast_report["forecast_model"]
        )

        col2.metric(
            "MAE",
            f"{model_metrics['mae']:.2f}"
        )

        col3.metric(
            "RMSE",
            f"{model_metrics['rmse']:.2f}"
        )

        col4.metric(
            "WAPE",
            f"{model_metrics['wape_pct']:.2f}%"
        )

        st.caption(
            f"Training period: {model_metrics['training_days']} days | "
            f"Testing period: {model_metrics['testing_days']} days"
        )

        st.info(
            "MAE measures average absolute prediction error. "
            "RMSE penalizes larger errors, while WAPE measures total "
            "absolute error relative to actual demand."
        )

        st.divider()

        # SEVEN-DAY FORECAST

        st.subheader("Seven-Day Demand Forecast")

        forecast_data["forecast_date"] = pd.to_datetime(
            forecast_data["forecast_date"]
        )

        forecast_data = forecast_data.sort_values("forecast_date")

        fig = px.line(
            forecast_data,
            x="forecast_date",
            y="predicted_orders",
            markers=True,
            text="predicted_orders",
            title="Predicted Daily Orders",
            labels={
                "forecast_date": "Forecast Date",
                "predicted_orders": "Predicted Orders"
            }
        )

        fig.update_traces(textposition="top center")

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            forecast_data.style.format({
                "predicted_orders": "{:,.0f}"
            }),
            use_container_width=True,
            hide_index=True
        )

        st.warning(
            "Historical forecast: November 23–29, 2026. "
            "These predictions were generated using data ending November 22, "
            "2026. They are not current operational forecasts."
        )

        st.divider()

        # CITY-WISE DEMAND

        st.subheader("City-wise Demand Analysis")

        city_data = city_data.sort_values(
            "total_orders",
            ascending=False
        )

        col1, col2 = st.columns(2)

        with col1:

            fig = px.bar(
                city_data,
                x="city",
                y="total_orders",
                color="city",
                text_auto=",.0f",
                title="Total Orders by City",
                labels={
                    "city": "City",
                    "total_orders": "Total Orders"
                }
            )

            fig.update_layout(showlegend=False)

            st.plotly_chart(fig, use_container_width=True)

        with col2:

            fig = px.bar(
                city_data,
                x="city",
                y="average_daily_orders",
                color="city",
                text_auto=".1f",
                title="Average Daily Orders by City",
                labels={
                    "city": "City",
                    "average_daily_orders": "Average Daily Orders"
                }
            )

            fig.update_layout(showlegend=False)

            st.plotly_chart(fig, use_container_width=True)

        st.markdown("**City Demand Details**")

        st.dataframe(
            city_data.style.format({
                "total_orders": "{:,.0f}",
                "average_daily_orders": "{:,.2f}",
                "average_night_orders": "{:,.2f}",
                "highest_daily_orders": "{:,.0f}"
            }),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "City averages are calculated by the forecasting pipeline. "
            "Check the city-date aggregation for missing zero-order dates "
            "before interpreting these averages."
        )

        st.divider()

        # HOURLY DEMAND

        st.subheader("Hourly Demand Distribution")

        hourly_data = hourly_data.sort_values("order_hour_ist")

        fig = px.bar(
            hourly_data,
            x="order_hour_ist",
            y="total_orders",
            color="daypart",
            text_auto=",.0f",
            title="Orders by Hour (IST)",
            labels={
                "order_hour_ist": "Hour of Day (IST)",
                "total_orders": "Total Orders",
                "daypart": "Daypart"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

        # NIGHTTIME HOURLY DEMAND

        night_hourly = hourly_data[
            hourly_data["daypart"] == "Night"
        ]

        st.markdown("**Nighttime Demand: 00:00–04:00 IST**")

        fig = px.bar(
            night_hourly,
            x="order_hour_ist",
            y="total_orders",
            text_auto=",.0f",
            title="Nighttime Orders by Hour",
            labels={
                "order_hour_ist": "Hour (IST)",
                "total_orders": "Nighttime Orders"
            }
        )

        st.plotly_chart(fig, use_container_width=True)

        st.divider()

        # BUSINESS INTERPRETATION

        st.subheader("Demand Planning Insights")

        busiest_city = city_data.iloc[0]

        busiest_hour = hourly_data.loc[
            hourly_data["total_orders"].idxmax()
        ]

        st.success(
            f"{busiest_city['city']} has the highest total order volume "
            f"with {busiest_city['total_orders']:,.0f} orders."
        )

        st.info(
            f"The busiest observed hour is "
            f"{int(busiest_hour['order_hour_ist']):02d}:00 IST, "
            f"with {busiest_hour['total_orders']:,.0f} orders."
        )

        st.markdown(
            """
            **Operational Recommendations**

            - Align rider availability with hourly demand.
            - Plan inventory using city-level demand patterns.
            - Monitor nighttime demand separately from daytime demand.
            - Use forecast accuracy metrics when evaluating future models.
            - Refresh forecasts when new daily observations become available.
            """
        )


# ==================================================
# BUSINESS INSIGHTS
# ==================================================

elif page == "Business Insights":

    st.header("Business Insights & Opportunities")

    insights = load_report("business_insights_summary.json")

    if insights is None:

        st.error("Business insights report not found.")

    else:

        customer_opportunities = insights["customer_opportunities"]

        st.subheader("Customer Growth Opportunities")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Customers",
            format_number(customer_opportunities["total_customers"])
        )

        col2.metric(
            "Nighttime Customers",
            format_number(customer_opportunities["nighttime_customers"])
        )

        col3.metric(
            "Day-Only Customers",
            format_number(customer_opportunities["day_only_customers"])
        )

        st.divider()

        st.subheader("High-Value Customer Opportunity")

        col1, col2 = st.columns(2)

        col1.metric(
            "High-Value Customers",
            format_number(customer_opportunities["high_value_customers"])
        )

        col2.metric(
            "High-Value Customer Spend",
            f"₹{customer_opportunities['high_value_customer_spend'] / 10000000:.2f} Cr"
        )

        st.divider()

        st.subheader("Business Recommendations")

        recommendations = [
            (
                "Nighttime Customer Retention",
                "Introduce targeted loyalty incentives for repeat nighttime customers."
            ),
            (
                "Day-to-Night Conversion",
                "Encourage selected daytime-only customers to explore nighttime delivery."
            ),
            (
                "High-Value Customer Retention",
                "Prioritize personalized offers and reliable service for high-value customers."
            ),
            (
                "Free Delivery Strategy",
                "Avoid universal free delivery. Test targeted promotions and minimum basket values."
            ),
            (
                "City-Level Optimization",
                "Develop city-specific campaigns and evaluate profitability before expanding."
            )
        ]

        for title, description in recommendations:

            with st.expander(title):
                st.write(description)

        st.info(
            "These recommendations are hypotheses based on historical observed "
            "behaviour and experiment results. Validate proposed actions through "
            "controlled experiments and ongoing contribution-margin monitoring."
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Zippto Night Owl Intelligence | Data Analytics Project | 2026"
)