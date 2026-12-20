"""Business Intelligence & Analytics Platform — Main Streamlit Entry Point."""

from pathlib import Path
import html
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from components.charts import (
    NEON_PALETTE,
    apply_chart_theme,
    plot_categorical_bar,
    plot_correlation_heatmap,
    plot_distribution_histogram,
    plot_revenue_vs_profit_scatter,
)
from components.dashboard import render_dashboard_page
from components.report_generator import (
    build_analysis_summary_text,
    build_pdf_report,
    export_dataframe_csv,
)
from modules.business_insights import generate_business_insights
from modules.data_processing import (
    clean_dataset,
    get_dataset_summary,
    load_sample_dataset,
    load_uploaded_file,
    validate_dataset,
)
from modules.exploratory_analysis import (
    get_categorical_analysis,
    get_correlation_matrix,
    get_descriptive_stats,
    get_missing_value_analysis,
)
from modules.predictive_analytics import (
    forecast_monthly_revenue,
    predict_single_record,
    train_performance_prediction_model,
    train_sales_prediction_model,
)
from modules.sales_analysis import (
    get_category_performance,
    get_monthly_sales_and_revenue,
    get_product_performance,
    get_top_and_low_products,
)

st.set_page_config(
    page_title="Business Intelligence & Analytics Platform",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PAGES = [
    "Dashboard",
    "Data Management",
    "EDA",
    "Sales & Revenue",
    "Predictive Analytics",
    "Insights Agent",
    "Reports",
]

SAMPLE_DATA_PATH = Path(__file__).parent / "data" / "sample_business_data.csv"


def load_css() -> None:
    """Load custom stylesheet and ambient Nexora background orbs."""
    css_path = Path(__file__).parent / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    st.markdown('<div class="nexora-bg"><i></i><i></i><i></i></div>', unsafe_allow_html=True)


def init_session_state() -> None:
    """Ensure a default dataset is loaded in session state."""
    if "active_page" not in st.session_state:
        st.session_state["active_page"] = PAGES[0]
    if "df" not in st.session_state:
        try:
            st.session_state["df"] = load_sample_dataset(SAMPLE_DATA_PATH)
            st.session_state["data_source"] = "Sample Business Dataset (750 records)"
        except Exception as exc:
            st.session_state["df"] = None
            st.session_state["data_source"] = f"Not loaded ({exc})"


def render_header() -> None:
    """Render styled 3D neon glassmorphism header banner with active dataset status."""
    df = st.session_state.get("df")
    source = html.escape(str(st.session_state.get("data_source", "No dataset")))
    row_info = f"{len(df):,} rows" if df is not None and not df.empty else "0 rows"

    st.markdown(
        f"""
        <div class="bi-header">
            <div class="bi-header-left">
                <div class="bi-stage" aria-hidden="true">
                    <div class="bi-stack">
                        <div class="bi-layer"></div>
                        <div class="bi-layer"></div>
                        <div class="bi-layer"></div>
                        <div class="bi-layer"></div>
                    </div>
                </div>
                <div>
                    <h1>Business Intelligence & Analytics Platform</h1>
                    <p>Transform raw business data into interactive KPIs, statistical insights, ML forecasts, and executive reports.</p>
                </div>
            </div>
            <div class="bi-badge">Dataset: {source} ({row_info})</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_top_navigation() -> str:
    """Render horizontal top navigation buttons and return the active page."""
    st.markdown('<div class="bi-nav-anchor"></div>', unsafe_allow_html=True)
    cols = st.columns(len(PAGES))
    for idx, page in enumerate(PAGES):
        btn_type = "primary" if st.session_state["active_page"] == page else "secondary"
        if cols[idx].button(page, key=f"nav_{page}", use_container_width=True, type=btn_type):
            st.session_state["active_page"] = page
            st.rerun()

    return st.session_state["active_page"]


def render_data_management_page() -> None:
    """Render Module 2: Data Upload & Management."""
    st.subheader("Data Upload & Management")
    st.caption("Upload your own CSV or Excel dataset, inspect schema and data quality, clean records, or use the built-in sample dataset.")

    col_upload, col_sample = st.columns([3, 1])
    with col_upload:
        uploaded_file = st.file_uploader(
            "Upload Business Dataset (.csv, .xlsx, .xls)",
            type=["csv", "xlsx", "xls"],
            help="Dataset must include Order ID, Order Date, Customer ID, Product Name, Category, Quantity, Unit Price, Revenue, Cost, Profit, and Region.",
        )
    with col_sample:
        st.write("")
        st.write("")
        if st.button("Load Sample Dataset", use_container_width=True):
            try:
                st.session_state["df"] = load_sample_dataset(SAMPLE_DATA_PATH)
                st.session_state["data_source"] = "Sample Business Dataset"
                st.success("Loaded built-in sample business dataset.")
            except Exception as exc:
                st.error(f"Failed to load sample dataset: {exc}")

    if uploaded_file is not None:
        df_uploaded, error_msg = load_uploaded_file(uploaded_file)
        if error_msg:
            st.error(error_msg)
        elif df_uploaded is not None:
            is_valid, validation_errors = validate_dataset(df_uploaded)
            if not is_valid:
                for err in validation_errors:
                    st.error(err)
            else:
                safe_filename = Path(uploaded_file.name).name
                st.session_state["df"] = df_uploaded
                st.session_state["data_source"] = f"Uploaded: {safe_filename}"
                st.success(f"Successfully loaded and validated '{safe_filename}'.")

    df = st.session_state.get("df")
    if df is None or df.empty:
        st.warning("No active dataset loaded. Please upload a valid file or click 'Load Sample Dataset'.")
        return

    st.markdown(f"**Active Dataset:** `{st.session_state.get('data_source', 'Unknown')}`")

    is_valid, validation_errors = validate_dataset(df)
    if is_valid:
        st.success("Dataset validation passed — all required columns and data types are valid.")
    else:
        for err in validation_errors:
            st.error(err)

    summary = get_dataset_summary(df)
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Rows", f"{summary['rows']:,}")
    m2.metric("Total Columns", summary["columns"])
    m3.metric("Missing Cells", f"{summary['total_missing']:,}")
    m4.metric("Duplicate Rows", f"{summary['duplicate_rows']:,}")

    with st.expander("Dataset Preview (First 20 Rows)", expanded=True):
        st.dataframe(df.head(20), use_container_width=True)

    with st.expander("Column Schema, Data Types & Missing Values", expanded=True):
        st.dataframe(summary["schema"], use_container_width=True, hide_index=True)

    st.markdown("### Data Cleaning Tools")
    c1, c2, c3 = st.columns([1, 2, 1])
    with c1:
        remove_dups = st.checkbox("Remove duplicate rows", value=True)
    with c2:
        missing_strategy = st.selectbox(
            "Missing value strategy",
            options=["drop", "fill_median", "fill_zero"],
            format_func=lambda x: {
                "drop": "Drop rows with missing values",
                "fill_median": "Fill numeric with median & text with mode",
                "fill_zero": "Fill numeric with 0 & text with 'Unknown'",
            }[x],
        )
    with c3:
        st.write("")
        if st.button("Apply Cleaning", type="primary", use_container_width=True):
            cleaned_df, report = clean_dataset(df, remove_duplicates=remove_dups, missing_strategy=missing_strategy)
            st.session_state["df"] = cleaned_df
            st.success(
                f"Cleaning complete: {report['initial_rows']} -> {report['final_rows']} rows "
                f"(Duplicates removed: {report['duplicates_removed']}, "
                f"Missing cells: {report['missing_cells_before']} -> {report['missing_cells_after']})."
            )
            st.rerun()


def render_eda_page(df) -> None:
    """Render Module 3: Exploratory Data Analysis."""
    st.subheader("Exploratory Data Analysis (EDA)")
    st.caption("Automated statistical summary, numerical & categorical distributions, correlation matrix, and missing value analysis.")

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    # 1. Descriptive Statistics
    st.markdown("### Descriptive Statistics (Numerical Features)")
    stats_df = get_descriptive_stats(df)
    if not stats_df.empty:
        st.dataframe(stats_df, use_container_width=True, hide_index=True)
    else:
        st.info("No numerical columns available for descriptive statistics.")

    # 2. Revenue & Profit Distribution + Numerical Explorer
    st.markdown("### Revenue, Profit & Numerical Distributions")
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if "Revenue" in num_cols and "Profit" in num_cols:
        col_r, col_p = st.columns(2)
        with col_r:
            st.plotly_chart(plot_distribution_histogram(df, "Revenue", color="#00F5FF"), use_container_width=True)
        with col_p:
            st.plotly_chart(plot_distribution_histogram(df, "Profit", color="#00FF9D"), use_container_width=True)

        st.plotly_chart(plot_revenue_vs_profit_scatter(df), use_container_width=True)
    elif num_cols:
        selected_num = st.selectbox("Select numerical column to inspect", options=num_cols)
        st.plotly_chart(plot_distribution_histogram(df, selected_num), use_container_width=True)

    # 3. Correlation Analysis & Missing Value Analysis
    c_corr, c_miss = st.columns([3, 2])
    with c_corr:
        st.markdown("### Correlation Analysis")
        corr_df = get_correlation_matrix(df)
        if not corr_df.empty:
            fig_heat = plot_correlation_heatmap(corr_df)
            st.pyplot(fig_heat, use_container_width=True)
        else:
            st.info("At least two numerical columns are required for correlation analysis.")

    with c_miss:
        st.markdown("### Missing Value Analysis")
        miss_df = get_missing_value_analysis(df)
        st.dataframe(miss_df, use_container_width=True, hide_index=True)
        total_missing = int(miss_df["Missing Count"].sum()) if not miss_df.empty else 0
        if total_missing == 0:
            st.success("Zero missing values detected across all columns.")
        else:
            st.warning(f"Detected {total_missing:,} missing cells. Use Data Management to clean them.")

    # 4. Categorical Data Analysis
    st.markdown("### Categorical Data Analysis")
    cat_results = get_categorical_analysis(df)
    if cat_results:
        selected_cat = st.selectbox("Select categorical column", options=list(cat_results.keys()))
        cat_table = cat_results[selected_cat]
        c_tab, c_chart = st.columns([1, 2])
        with c_tab:
            st.dataframe(cat_table, use_container_width=True, hide_index=True)
        with c_chart:
            st.plotly_chart(plot_categorical_bar(cat_table, selected_cat), use_container_width=True)
    else:
        st.info("No low-cardinality categorical columns found for breakdown.")


def render_sales_revenue_page(df) -> None:
    """Render Module 4: Sales & Revenue Analysis."""
    st.subheader("Sales & Revenue Analysis")
    st.caption("Analyze monthly sales & revenue trends, category profitability, and top vs. low-performing products.")

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    # 1. Monthly Sales & Revenue Trends
    st.markdown("### Monthly Sales & Revenue Trends")
    monthly = get_monthly_sales_and_revenue(df)
    if not monthly.empty:
        c_m1, c_m2 = st.columns(2)
        with c_m1:
            fig_rev = go.Figure()
            fig_rev.add_trace(
                go.Scatter(
                    x=monthly["Month"],
                    y=monthly["Revenue"],
                    mode="lines+markers",
                    name="Revenue",
                    line=dict(color="#00F5FF", width=3),
                    fill="tozeroy",
                    fillcolor="rgba(0, 245, 255, 0.12)",
                )
            )
            fig_rev.update_layout(
                title="Monthly Revenue Trend",
                xaxis_title="Month",
                yaxis_title="Revenue ($)",
                template="plotly_white",
                height=360,
                margin=dict(l=20, r=20, t=45, b=20),
            )
            st.plotly_chart(apply_chart_theme(fig_rev), use_container_width=True)

        with c_m2:
            fig_sales = px.bar(
                monthly,
                x="Month",
                y="Units Sold",
                title="Sales Volume (Units) by Month",
                color="Units Sold",
                color_continuous_scale=["#3B82F6", "#00F5FF", "#00FF9D"],
                template="plotly_dark",
                height=360,
            )
            fig_sales.update_layout(coloraxis_showscale=False, margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(apply_chart_theme(fig_sales), use_container_width=True)

        with st.expander("Monthly Performance Table", expanded=False):
            st.dataframe(monthly.drop(columns=["Month_dt"]), use_container_width=True, hide_index=True)
    else:
        st.info("Valid 'Order Date' values are required for monthly trend analysis.")

    # 2. Sales & Profit by Category
    st.markdown("### Category Sales & Profitability")
    cat_df = get_category_performance(df)
    if not cat_df.empty:
        c_c1, c_c2 = st.columns(2)
        with c_c1:
            fig_cat_sales = px.bar(
                cat_df,
                x="Category",
                y="Units Sold",
                color="Category",
                color_discrete_sequence=NEON_PALETTE,
                title="Sales (Units) by Category",
                template="plotly_dark",
                height=350,
            )
            fig_cat_sales.update_layout(showlegend=False, margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(apply_chart_theme(fig_cat_sales), use_container_width=True)

        with c_c2:
            fig_cat_profit = px.bar(
                cat_df,
                x="Category",
                y="Profit",
                color="Profit Margin (%)",
                color_continuous_scale=["#3B82F6", "#00F5FF", "#00FF9D"],
                title="Profit by Category (colored by Margin %)",
                template="plotly_dark",
                height=350,
            )
            fig_cat_profit.update_layout(margin=dict(l=20, r=20, t=45, b=20))
            st.plotly_chart(apply_chart_theme(fig_cat_profit), use_container_width=True)

        st.dataframe(cat_df, use_container_width=True, hide_index=True)

    # 3. Revenue by Product & Top/Low Performers
    st.markdown("### Product Revenue & Performance Ranking")
    prod_df = get_product_performance(df)
    if not prod_df.empty:
        fig_prod_rev = px.bar(
            prod_df.sort_values("Revenue", ascending=True),
            x="Revenue",
            y="Product Name",
            color="Category" if "Category" in prod_df.columns else None,
            color_discrete_sequence=NEON_PALETTE,
            orientation="h",
            title="Revenue by Product",
            template="plotly_dark",
            height=max(360, 32 * len(prod_df) + 80),
        )
        fig_prod_rev.update_layout(margin=dict(l=20, r=20, t=45, b=20))
        st.plotly_chart(apply_chart_theme(fig_prod_rev), use_container_width=True)

        max_n = min(10, len(prod_df))
        top_n_val = st.slider("Number of Top / Low products to compare", min_value=2, max_value=max(2, max_n), value=min(5, max_n))
        top_prods, low_prods = get_top_and_low_products(df, n=top_n_val)

        c_top, c_low = st.columns(2)
        with c_top:
            st.markdown(f"#### Top {top_n_val} Performing Products")
            st.dataframe(top_prods, use_container_width=True, hide_index=True)
        with c_low:
            st.markdown(f"#### Low {top_n_val} Performing Products")
            st.dataframe(low_prods, use_container_width=True, hide_index=True)


def _render_model_metrics(metrics: dict[str, float]) -> None:
    """Display MAE, MSE, and R² evaluation metrics."""
    m1, m2, m3 = st.columns(3)
    m1.metric("Mean Absolute Error (MAE)", f"{metrics['mae']:,.2f}")
    m2.metric("Mean Squared Error (MSE)", f"{metrics['mse']:,.2f}")
    m3.metric("R² Score", f"{metrics['r2']:.4f}")


def render_predictive_analytics_page(df) -> None:
    """Render Module 5: Machine Learning & Predictive Analytics."""
    st.subheader("Predictive Analytics (Machine Learning)")
    st.caption(
        "Train beginner-friendly Scikit-learn regression models on your active dataset for Sales Prediction, "
        "Revenue Forecasting, and Business Performance (Profit) Prediction."
    )

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    tab_sales, tab_forecast, tab_perf = st.tabs(
        ["1. Sales Prediction", "2. Revenue Forecasting", "3. Business Performance Prediction"]
    )

    categories = sorted(df["Category"].dropna().unique().tolist()) if "Category" in df.columns else ["General"]
    regions = sorted(df["Region"].dropna().unique().tolist()) if "Region" in df.columns else ["North"]

    # --- Tab 1: Sales Prediction ---
    with tab_sales:
        st.markdown("Predict order-level **Revenue** from Quantity, Unit Price, Month, Category, and Region.")
        model_choice_s = st.selectbox(
            "Select Algorithm",
            ["Random Forest Regressor", "Linear Regression"],
            key="sales_model_choice",
        )
        sales_bundle = train_sales_prediction_model(df, model_name=model_choice_s)
        if not sales_bundle["success"]:
            st.error(sales_bundle["error"])
        else:
            _render_model_metrics(sales_bundle["metrics"])
            fig_sp = px.scatter(
                sales_bundle["test_results"],
                x="Actual",
                y="Predicted",
                title=f"Actual vs. Predicted Revenue ({model_choice_s})",
                template="plotly_white",
                height=340,
            )
            max_val = float(max(sales_bundle["test_results"]["Actual"].max(), sales_bundle["test_results"]["Predicted"].max()))
            fig_sp.add_shape(type="line", x0=0, y0=0, x1=max_val, y1=max_val, line=dict(color="#ef4444", dash="dash"))
            st.plotly_chart(apply_chart_theme(fig_sp), use_container_width=True)

            st.markdown("#### Test a Custom Sales Prediction")
            c1, c2, c3, c4, c5 = st.columns(5)
            qty_in = c1.number_input("Quantity", min_value=1, max_value=500, value=5, key="sp_qty")
            price_in = c2.number_input("Unit Price ($)", min_value=1.0, max_value=50000.0, value=250.0, key="sp_price")
            month_in = c3.slider("Month", min_value=1, max_value=12, value=6, key="sp_month")
            cat_in = c4.selectbox("Category", options=categories, key="sp_cat")
            reg_in = c5.selectbox("Region", options=regions, key="sp_reg")

            if st.button("Predict Order Revenue", type="primary", key="btn_sp"):
                pred, err = predict_single_record(
                    sales_bundle,
                    {"Quantity": qty_in, "Unit Price": price_in, "Month_Num": month_in, "Category": cat_in, "Region": reg_in},
                )
                if err:
                    st.error(err)
                else:
                    st.success(f"Predicted Order Revenue: **${pred:,.2f}**")
                    st.session_state["last_prediction_summary"] = {
                        "sales_model": model_choice_s,
                        "sales_r2": sales_bundle["metrics"]["r2"],
                        "sales_mae": sales_bundle["metrics"]["mae"],
                    }

    # --- Tab 2: Revenue Forecasting ---
    with tab_forecast:
        st.markdown("Forecast future **Monthly Revenue** based on historical monthly totals.")
        fc1, fc2 = st.columns(2)
        fc_model = fc1.selectbox(
            "Select Forecasting Model",
            ["Linear Regression", "Random Forest Regressor"],
            key="fc_model_choice",
        )
        months_ahead = fc2.slider("Months to Forecast", min_value=1, max_value=12, value=3, key="fc_months")

        fc_res = forecast_monthly_revenue(df, months_ahead=months_ahead, model_name=fc_model)
        if not fc_res["success"]:
            st.error(fc_res["error"])
        else:
            _render_model_metrics(fc_res["metrics"])
            fc_df = fc_res["forecast_df"]
            fig_fc = px.line(
                fc_df,
                x="Month",
                y="Revenue",
                color="Type",
                markers=True,
                title=f"Historical & Forecasted Monthly Revenue ({fc_model})",
                color_discrete_map={"Historical": "#00F5FF", "Forecast": "#FF3CAC"},
                template="plotly_dark",
                height=360,
            )
            st.plotly_chart(apply_chart_theme(fig_fc), use_container_width=True)
            st.markdown("#### Forecasted Months")
            st.dataframe(fc_res["future_only"], use_container_width=True, hide_index=True)
            st.session_state["last_forecast_summary"] = {
                "model": fc_model,
                "metrics": fc_res["metrics"],
                "future": fc_res["future_only"].to_dict(orient="records"),
            }

    # --- Tab 3: Business Performance (Profit) Prediction ---
    with tab_perf:
        st.markdown("Predict order-level **Profit** (Business Performance) from Quantity, Unit Price, Cost, Category, and Region.")
        model_choice_p = st.selectbox(
            "Select Algorithm",
            ["Random Forest Regressor", "Linear Regression"],
            key="perf_model_choice",
        )
        perf_bundle = train_performance_prediction_model(df, model_name=model_choice_p)
        if not perf_bundle["success"]:
            st.error(perf_bundle["error"])
        else:
            _render_model_metrics(perf_bundle["metrics"])
            fig_pp = px.scatter(
                perf_bundle["test_results"],
                x="Actual",
                y="Predicted",
                title=f"Actual vs. Predicted Profit ({model_choice_p})",
                template="plotly_white",
                height=340,
            )
            max_p = float(max(perf_bundle["test_results"]["Actual"].max(), perf_bundle["test_results"]["Predicted"].max()))
            fig_pp.add_shape(type="line", x0=0, y0=0, x1=max_p, y1=max_p, line=dict(color="#10b981", dash="dash"))
            st.plotly_chart(apply_chart_theme(fig_pp), use_container_width=True)

            st.markdown("#### Test a Custom Profit Prediction")
            p1, p2, p3, p4, p5 = st.columns(5)
            p_qty = p1.number_input("Quantity", min_value=1, max_value=500, value=4, key="pp_qty")
            p_price = p2.number_input("Unit Price ($)", min_value=1.0, max_value=50000.0, value=300.0, key="pp_price")
            p_cost = p3.number_input("Cost ($)", min_value=0.0, max_value=500000.0, value=650.0, key="pp_cost")
            p_cat = p4.selectbox("Category", options=categories, key="pp_cat")
            p_reg = p5.selectbox("Region", options=regions, key="pp_reg")

            if st.button("Predict Profit", type="primary", key="btn_pp"):
                pred, err = predict_single_record(
                    perf_bundle,
                    {"Quantity": p_qty, "Unit Price": p_price, "Cost": p_cost, "Category": p_cat, "Region": p_reg},
                )
                if err:
                    st.error(err)
                else:
                    st.success(f"Predicted Order Profit: **${pred:,.2f}**")


def render_insights_agent_page(df) -> None:
    """Render Module 6: Rule-Based Business Insights Agent."""
    st.subheader("Business Insights Agent")
    st.caption("Automated rule-based analysis of revenue drivers, profitability gaps, trends, anomalies, and actionable recommendations.")

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    result = generate_business_insights(df)
    insights = result.get("insights", [])
    recommendations = result.get("recommendations", [])

    st.markdown("### Key Analytical Findings")
    if not insights:
        st.info("Not enough structured data to generate insights.")
    else:
        for item in insights:
            sev = item.get("severity", "info")
            msg = f"**[{item['topic']}] {item['title']}**\n\n{item['detail']}"
            if sev == "positive":
                st.success(msg)
            elif sev == "warning":
                st.warning(msg)
            else:
                st.info(msg)

    st.markdown("### Actionable Recommendations")
    if recommendations:
        for idx, rec in enumerate(recommendations, start=1):
            st.markdown(f"{idx}. {rec}")


def render_reports_page(df) -> None:
    """Render Module 7: Reports & Downloads."""
    st.subheader("Reports & Exports")
    st.caption("Filter your dataset, preview the executive analysis summary, and download CSV, Markdown, or PDF reports.")

    if df is None or df.empty:
        st.warning("No dataset loaded. Please visit **Data Management** to load or upload data.")
        return

    filtered_df = df.copy()
    with st.expander("Filter Data for Report & Export", expanded=True):
        f1, f2 = st.columns(2)
        if "Category" in filtered_df.columns:
            cats = sorted(filtered_df["Category"].dropna().unique().tolist())
            sel_cats = f1.multiselect("Filter by Category", options=cats, default=cats, key="rep_cats")
            if sel_cats:
                filtered_df = filtered_df[filtered_df["Category"].isin(sel_cats)]
        if "Region" in filtered_df.columns:
            regs = sorted(filtered_df["Region"].dropna().unique().tolist())
            sel_regs = f2.multiselect("Filter by Region", options=regs, default=regs, key="rep_regs")
            if sel_regs:
                filtered_df = filtered_df[filtered_df["Region"].isin(sel_regs)]

    if filtered_df.empty:
        st.warning("No records match the selected filters.")
        return

    st.info(f"Report scope: **{len(filtered_df):,}** records selected.")

    forecast_summary = st.session_state.get("last_forecast_summary")
    summary_text = build_analysis_summary_text(filtered_df, forecast_summary=forecast_summary)
    csv_bytes = export_dataframe_csv(filtered_df)
    pdf_bytes = build_pdf_report(filtered_df, forecast_summary=forecast_summary)

    d1, d2, d3 = st.columns(3)
    with d1:
        st.download_button(
            label="Download Filtered Dataset (CSV)",
            data=csv_bytes,
            file_name="filtered_business_data.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            label="Download Analysis Summary (MD)",
            data=summary_text.encode("utf-8"),
            file_name="business_analysis_summary.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with d3:
        st.download_button(
            label="Download Executive Report (PDF)",
            data=pdf_bytes,
            file_name="business_performance_report.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )

    with st.expander("Preview Analysis Summary", expanded=True):
        st.markdown(summary_text)


def main() -> None:
    """Application entry point."""
    load_css()
    init_session_state()
    render_header()
    active_page = render_top_navigation()
    st.divider()

    df = st.session_state.get("df")
    try:
        if active_page == "Dashboard":
            render_dashboard_page(df)
        elif active_page == "Data Management":
            render_data_management_page()
        elif active_page == "EDA":
            render_eda_page(df)
        elif active_page == "Sales & Revenue":
            render_sales_revenue_page(df)
        elif active_page == "Predictive Analytics":
            render_predictive_analytics_page(df)
        elif active_page == "Insights Agent":
            render_insights_agent_page(df)
        elif active_page == "Reports":
            render_reports_page(df)
    except Exception as exc:
        st.error(
            f"An unexpected error occurred while rendering **{active_page}**: {exc}. "
            "Please check your dataset in **Data Management**."
        )


if __name__ == "__main__":
    main()
