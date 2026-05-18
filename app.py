import streamlit as st
import pandas as pd
import plotly.express as px
from openai import OpenAI

# =====================================================
# GROQ CONFIG
# =====================================================

client = OpenAI(
    api_key="KEY",
    base_url="https://api.groq.com/openai/v1"
)

# =====================================================
# PAGE CONFIG
# =====================================================

st.set_page_config(
    page_title="Financial Intelligence Dashboard",
    layout="wide"
)

st.title("Financial Intelligence & Spend Monitoring Dashboard")

st.markdown(
    "AI-Driven Financial Analytics & Reconciliation Platform"
)

# =====================================================
# FILE UPLOAD
# =====================================================

uploaded_file = st.file_uploader(
    "Upload Excel or CSV File",
    type=["xlsx", "csv"]
)

# =====================================================
# MAIN DASHBOARD
# =====================================================

if uploaded_file is not None:

    # =====================================================
    # READ FILE
    # =====================================================

    try:

        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)

        else:
            df = pd.read_excel(uploaded_file)

        st.success("File uploaded successfully!")

    except Exception as e:

        st.error("Error reading uploaded file")

        st.code(str(e))

        st.stop()

    # =====================================================
    # CLEAN COLUMN NAMES
    # =====================================================

    df.columns = df.columns.str.strip()

    # =====================================================
    # CREATE CALCULATED COLUMNS
    # =====================================================

    df["Variance"] = (
        df["Budget Amount"]
        - df["Inv Amount USD"]
    )

    df["Utilization %"] = (
        df["Inv Amount USD"]
        / df["Budget Amount"]
    ) * 100

    # =====================================================
    # SIDEBAR FILTERS
    # =====================================================

    st.sidebar.header("Filters")

    selected_year_range = st.sidebar.slider(
        "Select Fiscal Year Range",
        int(df["Fiscal Year"].min()),
        int(df["Fiscal Year"].max()),
        (
            int(df["Fiscal Year"].min()),
            int(df["Fiscal Year"].max())
        )
    )

    view_type = st.sidebar.radio(
        "View Type",
        ["Monthly", "Quarterly", "Yearly"]
    )

    selected_vendors = st.sidebar.multiselect(
        "Vendor Name",
        df["Vendor Name"].unique(),
        default=df["Vendor Name"].unique()
    )

    # =====================================================
    # FILTER DATA
    # =====================================================

    filtered_df = df[
        (df["Fiscal Year"] >= selected_year_range[0]) &
        (df["Fiscal Year"] <= selected_year_range[1]) &
        (df["Vendor Name"].isin(selected_vendors))
    ]

    # =====================================================
    # KPI SECTION
    # =====================================================

    total_budget = filtered_df["Budget Amount"].sum()

    total_spend = filtered_df["Inv Amount USD"].sum()

    total_variance = filtered_df["Variance"].sum()

    avg_utilization = filtered_df["Utilization %"].mean()

    invoice_count = filtered_df["Invoice #"].count()

    col1, col2, col3, col4, col5 = st.columns(5)

    col1.metric(
        "Total Budget",
        f"${total_budget:,.0f}"
    )

    col2.metric(
        "Total Spend",
        f"${total_spend:,.0f}"
    )

    col3.metric(
        "Total Variance",
        f"${total_variance:,.0f}"
    )

    col4.metric(
        "Utilization %",
        f"{avg_utilization:.2f}%"
    )

    col5.metric(
        "Invoice Count",
        invoice_count
    )

    # =====================================================
    # MAIN CHARTS
    # =====================================================

    left, right = st.columns(2)

    # =====================================================
    # TREND CHART
    # =====================================================

    with left:

        st.subheader("Spend Trend")

        if view_type == "Yearly":

            trend_df = (
                filtered_df.groupby("Fiscal Year")
                ["Inv Amount USD"]
                .sum()
                .reset_index()
            )

            x_col = "Fiscal Year"

        elif view_type == "Quarterly":

            trend_df = (
                filtered_df.groupby(
                    ["Fiscal Year", "Fiscal Quarter"]
                )["Inv Amount USD"]
                .sum()
                .reset_index()
            )

            trend_df["Period"] = (
                trend_df["Fiscal Year"].astype(str)
                + " - "
                + trend_df["Fiscal Quarter"]
            )

            x_col = "Period"

        else:

            trend_df = (
                filtered_df.groupby("Fiscal Period")
                ["Inv Amount USD"]
                .sum()
                .reset_index()
            )

            x_col = "Fiscal Period"

        fig = px.line(
            trend_df,
            x=x_col,
            y="Inv Amount USD",
            markers=True,
            title="Spend Trend"
        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

    # =====================================================
    # BUDGET VS ACTUAL
    # =====================================================

    with right:

        st.subheader("Budget vs Actual Spend")

        variance_df = (
            filtered_df.groupby("Vendor Name")
            [["Budget Amount", "Inv Amount USD"]]
            .sum()
            .reset_index()
        )

        fig2 = px.bar(
            variance_df,
            x="Vendor Name",
            y=["Budget Amount", "Inv Amount USD"],
            barmode="group",
            title="Budget vs Actual"
        )

        st.plotly_chart(
            fig2,
            width="stretch"
        )

    # =====================================================
    # UTILIZATION INSIGHTS
    # =====================================================

    st.subheader("Variance & Utilization Insights")

    quarter_summary = (
        filtered_df.groupby("Fiscal Quarter")
        [["Budget Amount", "Inv Amount USD"]]
        .sum()
        .reset_index()
    )

    for _, row in quarter_summary.iterrows():

        utilization = (
            row["Inv Amount USD"]
            / row["Budget Amount"]
        ) * 100

        if utilization >= 90:

            st.error(
                f"{row['Fiscal Quarter']} has OVERSPEND risk ({utilization:.2f}% utilization)"
            )

        elif utilization >= 70:

            st.success(
                f"{row['Fiscal Quarter']} utilization is GOOD ({utilization:.2f}%)"
            )

        else:

            st.warning(
                f"{row['Fiscal Quarter']} utilization is LOW ({utilization:.2f}%)"
            )

    # =====================================================
    # AI GENERATED INSIGHTS
    # =====================================================

    st.subheader("AI Generated Financial Insights")

    try:

        ai_summary = (
            filtered_df.groupby("Vendor Name")
            [["Budget Amount", "Inv Amount USD", "Variance"]]
            .sum()
            .to_string()
        )

        insight_prompt = f"""
        You are an enterprise financial analyst.

        Analyze the following financial summary:

        {ai_summary}

        Generate:
        1. Overspend risks
        2. Underutilized quarters
        3. Vendor observations
        4. Variance insights
        5. Executive recommendations

        Keep insights short and professional.
        """

        insight_response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "user",
                    "content": insight_prompt
                }
            ]
        )

        st.write(
            insight_response.choices[0].message.content
        )

    except Exception as e:

        st.error("AI Insights unavailable")

        st.code(str(e))

    # =====================================================
    # HEATMAP
    # =====================================================

    st.subheader("Vendor Utilization Heatmap")

    heatmap_df = filtered_df.pivot_table(
        index="Vendor Name",
        columns="Fiscal Quarter",
        values="Utilization %",
        aggfunc="mean"
    )

    fig3 = px.imshow(
        heatmap_df,
        text_auto=True,
        aspect="auto",
        title="Vendor Utilization Heatmap"
    )

    st.plotly_chart(
        fig3,
        width="stretch"
    )

    # =====================================================
    # TOP VENDORS
    # =====================================================

    st.subheader("Top Vendor Spend")

    top_vendor_df = (
        filtered_df.groupby("Vendor Name")
        ["Inv Amount USD"]
        .sum()
        .reset_index()
        .sort_values(
            by="Inv Amount USD",
            ascending=False
        )
    )

    fig4 = px.pie(
        top_vendor_df,
        names="Vendor Name",
        values="Inv Amount USD",
        title="Vendor Contribution"
    )

    st.plotly_chart(
        fig4,
        width="stretch"
    )

    # =====================================================
    # AI CHATBOT
    # =====================================================

    st.subheader("Ask Finance AI")

    question = st.text_input(
        "Ask financial questions..."
    )

    if st.button("Generate AI Response"):

        try:

            summary = (
                filtered_df.groupby("Vendor Name")
                [["Budget Amount", "Inv Amount USD", "Variance"]]
                .sum()
                .to_string()
            )

            prompt = f"""
            You are a financial analytics assistant.

            Financial Summary:

            {summary}

            User Question:
            {question}

            Respond in:
                - short bullet points
                - max 5 points
                - each point under 15 words
                - include percentages if possible
                - no long explanations
                - no paragraphs
                - executive dashboard style
            """

            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            st.write(
                response.choices[0].message.content
            )

        except Exception as e:

            st.error("AI service unavailable")

            st.code(str(e))

    # =====================================================
    # DETAILED TABLE
    # =====================================================

    st.subheader("Detailed Transactions")

    st.dataframe(
        filtered_df,
        width="stretch"
    )