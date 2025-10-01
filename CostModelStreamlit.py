# Import the required libraries
import streamlit as st
from snowflake.snowpark.context import get_active_session
import pandas as pd
from datetime import date, timedelta

# Get the current Snowpark session
session = get_active_session()

# Set the page configuration to a wide layout
st.set_page_config(layout="wide")

# --- Function to get data from Snowflake ---
@st.cache_data
def get_query_cost_data(start_date: date, end_date: date):
    """
    Fetches aggregated query and cost data by user and role from Snowflake
    for a specified date range.
    """
    try:
        # Note: QUERY_ATTRIBUTION_HISTORY is a preview view and may have a delay.
        query = f"""
        SELECT
            qh.USER_NAME,
            qh.ROLE_NAME,
            SUM(qh.ALLOCATED_CREDITS_USED_COMPUTE) AS TOTAL_CREDITS_CONSUMED
        FROM
            Novo.Cost_per_query.sf_credits_by_query  AS qh
       
        WHERE
            to_date(qh.START_TIME) BETWEEN '{start_date}' AND '{end_date}'
        GROUP BY
            qh.USER_NAME,
            qh.ROLE_NAME
        ORDER BY
            TOTAL_CREDITS_CONSUMED DESC
        LIMIT 20;
        """
        
        # Execute the query and return the data as a Pandas DataFrame
        df = session.sql(query).to_pandas()
        return df

    except Exception as e:
        st.error(f"Error fetching data from Snowflake: {e}")
        return pd.DataFrame()

# --- Streamlit App UI and Logic ---

def main():
    st.title("❄️ Snowflake Query Cost Dashboard")
    st.markdown("This dashboard analyzes query history and cost attribution to visualize credits consumed by user and role.")

    # Add a date slicer to the sidebar
    with st.sidebar:
        st.header("Date Range Slicer")
        today = date.today()
        seven_days_ago = today - timedelta(days=7)
        ninety_days_ago = today - timedelta(days=90)
        date_range = st.slider(
            "Select date range",
            min_value=ninety_days_ago,
            max_value=today,
            value=(seven_days_ago, today),
            format="YYYY/MM/DD"
        )
        start_date, end_date = date_range
        
        # Ensure the start date is before the end date
        if start_date > end_date:
            st.error("Error: Start date must be before end date.")
            return

    # Fetch data from Snowflake using the cached function
    cost_df = get_query_cost_data(start_date, end_date)

    if not cost_df.empty:
        st.header(f"Top 20 Users by Credits Consumed ({start_date} to {end_date})")

        # Display the raw data in an interactive table
        st.dataframe(cost_df, use_container_width=True)

        # Create an interactive bar chart to visualize the data
        st.subheader("Credits Consumed by User and Role")
        st.bar_chart(cost_df, x="USER_NAME", y="TOTAL_CREDITS_CONSUMED", color="ROLE_NAME")
        
    else:
        st.warning(
            "Could not load data. "
            "Please ensure your Snowflake role has sufficient privileges to access "
            "'SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY' and 'SNOWFLAKE.ACCOUNT_USAGE.QUERY_ATTRIBUTION_HISTORY'."
        )

if __name__ == "__main__":
    main()
