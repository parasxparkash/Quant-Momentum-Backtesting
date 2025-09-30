# ============================================================================
# QUANTITATIVE MOMENTUM BACKTESTER (QMB) v1.2
# ============================================================================
# A complete framework for backtesting momentum-based investment strategies
# with support for aggressive/defensive asset allocation and canary assets
#
# Author: Paras Parkash
# ============================================================================

# Import required libraries
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib.ticker as mtick
from matplotlib.patches import Patch
import plotly.express as px
from datetime import datetime, date
import pickle
import os
import sys
import csv

# ============================================================================
# SECTION 1: APPLICATION CONFIGURATION AND INITIALIZATION
# ============================================================================
# This section handles the initial setup of the Streamlit application including:
# - Session state initialization for storing results
# - Page configuration settings (title, icon, layout)
# - Toast message display for user notifications
# - Font configuration for matplotlib charts

# Initialize session state for storing results
if 'saved_results' not in st.session_state:
    st.session_state.saved_results = []

# Configure page settings
st.set_page_config(
    page_title="Quantitative Momentum Backtester (QMB) v1.2",
    page_icon="📈",
    layout="wide"
)

# Display toast message if one exists from previous session
if 'toast_message' in st.session_state:
    st.toast(st.session_state.toast_message, icon="✅")
    del st.session_state.toast_message

# ============================================================================
# SECTION 2: FONT CONFIGURATION FOR MATPLOTLIB VISUALIZATIONS
# ============================================================================
# This section configures matplotlib font settings for proper rendering of charts:
# - Removes Korean font setup from original code (not needed for English version)
# - Uses default matplotlib fonts for cross-platform compatibility
# - Fixes minus sign display issues in plots

plt.rc('axes', unicode_minus=False)  # Fix minus sign display

# ============================================================================
# SECTION 3: STOCK LIST DATA LOADING FUNCTIONS
# ============================================================================
# This section contains functions for loading stock/ETF data from CSV files:
# - Implements caching for improved performance (1 hour TTL)
# - Handles file not found and encoding errors gracefully
# - Creates formatted display columns for user-friendly ticker selection
# - Supports both .py script and compiled .exe execution modes

@st.cache_data(ttl=3600)  # Cache for 1 hour to improve performance
def load_stock_list(filename='NASDAQ_Stocks.csv'):
    """
    Load the list of available stocks/ETFs from CSV file.
    
    This function reads the specified CSV file and creates a formatted display
    column combining the ticker symbol and full name for user-friendly selection
    in the Streamlit interface. Results are cached for improved performance.
    
    The function handles both standalone Python script execution and compiled
    executable (.exe) scenarios by detecting the appropriate application path.
    
    Args:
        filename (str): Name of the CSV file to load (default: 'NASDAQ_Stocks.csv')
        
    Returns:
        pandas.DataFrame: DataFrame with columns: Ticker, Name, display (formatted)
        
    Raises:
        FileNotFoundError: If the specified CSV file is not found
        UnicodeDecodeError: If there's an encoding issue with the CSV file
    """
    try:
        # Determine application path based on execution mode
        # For compiled executables (sys.frozen=True), use executable directory
        # For Python scripts, use script directory
        if getattr(sys, 'frozen', False):
            application_path = os.path.dirname(sys.executable)
        else:
            application_path = os.path.dirname(os.path.abspath(__file__))
        
        # Construct full path to CSV file
        csv_path = os.path.join(application_path, filename)
        
        # Read CSV file with UTF-8 encoding
        df = pd.read_csv(csv_path, encoding='utf-8')
        
        # Create display column for user-friendly selection: "TICKER - Full Name"
        df['display'] = df['Ticker'] + ' - ' + df['Name']
        return df
        
    except FileNotFoundError:
        # Handle case where CSV file is missing - critical error that stops execution
        st.error(f"❌ '{filename}' file not found. This file is required for the application to run. Please place it in the same folder as the program.")
        st.stop() # Stop execution if the file is not found
        return None
    except UnicodeDecodeError:
        # Handle encoding issues with CSV file
        st.error("CSV file encoding error. Please save the file as 'CSV UTF-8' format.")
        st.stop()  # Stop execution if there's an encoding error
        return None

# ============================================================================
# SECTION 4: STOCK LIST SELECTION AND MANAGEMENT
# ============================================================================
# This section handles the user interface for selecting and managing stock lists:
# - Provides a sidebar selector for choosing between NASDAQ and Nifty 50 stock lists
# - Implements session state management for consistent behavior across app reruns
# - Adds functionality for users to add/delete tickers temporarily during their session
# - Displays current stock list contents for user reference

# Initialize session state for stock list selection
# This ensures consistent behavior across app reruns
if 'selected_stock_list' not in st.session_state:
    st.session_state.selected_stock_list = 'NASDAQ_Stocks.csv'

# Sidebar stock list selector
# Provides users with the ability to switch between different stock universes
with st.sidebar.expander("📊 Select Stock List", expanded=True):
    st.markdown("**Available Stock Lists:**")
    # Define available stock lists with user-friendly names
    stock_list_options = {
        'NASDAQ Stocks': 'NASDAQ_Stocks.csv',      # US technology-focused stocks
        'Nifty 50 Stocks': 'Nifty50_Stocks.csv'      # India's leading 50 companies
    }
    
    # Display options as radio buttons for intuitive selection
    choice = st.radio(
        "Choose a stock list:",
        options=list(stock_list_options.keys()),
        index=list(stock_list_options.values()).index(st.session_state.selected_stock_list) if st.session_state.selected_stock_list in stock_list_options.values() else 0,
        help="Select which stock list to use for the backtest"
    )
    
    # Update session state when selection changes
    # This triggers a reload of the appropriate stock list
    selected_file = stock_list_options[choice]
    if selected_file != st.session_state.selected_stock_list:
        st.session_state.selected_stock_list = selected_file
        # Clear cache to force reload of stock list
        load_stock_list.clear()
        st.rerun()

# ============================================================================
# STEP 2: LOAD SELECTED STOCK LIST
# ============================================================================

# Load ETF/stock list based on user selection
# The stock list is now required for the application to function
# Using session state ensures we load the correct list based on user selection
etf_df = load_stock_list(st.session_state.selected_stock_list)

# Verify that the stock list was loaded successfully
# This is a critical check as the application cannot function without valid stock data
if etf_df is None or etf_df.empty:
    st.error("❌ Critical Error: Stock list could not be loaded. Application cannot continue without a valid stock list file.")
    st.stop()

# ============================================================================
# SECTION 5: SIDEBAR - BACKTEST CONFIGURATION
# ============================================================================
# This section provides the user interface for configuring backtest parameters:
# - Date range selection for analysis period
# - Initial capital and monthly contribution inputs for Dollar-Cost Averaging
# - Benchmark selection from available stocks/ETFs
# - Engine settings for data frequency, rebalancing, transaction costs, and risk-free rate

st.sidebar.title("📈 Quantitative Momentum Backtester")
st.sidebar.markdown(f"**Selected Stock List:** `{st.session_state.selected_stock_list.replace('_', ' ').replace('.csv', '')}`")
# ============================================================================
# STEP 3: BASIC BACKTEST SETTINGS
# ============================================================================

st.sidebar.header("1. 📅 Basic Settings")

# Date range selection for backtest period
# Users can select custom start and end dates for their analysis
start_date = st.sidebar.date_input(
    "Start Date",
    date.today() - pd.DateOffset(days=2),
    min_value=pd.to_datetime('2010-01-01').date(),
    max_value=date.today() - pd.DateOffset(days=2),
    help="Beginning of the backtest period. Data will be fetched from this date forward."
)
end_date = st.sidebar.date_input(
    "End Date",
    date.today(),
    min_value=start_date,
    help="End of the backtest period. Today's date by default."
)

# Initial capital input for the backtest
# This represents the starting portfolio value
initial_capital = st.sidebar.number_input(
    "Initial Capital",
    value=10000,
    min_value=0,
    step=1000,
    help="Starting total assets for the backtest. Currency is determined by selected assets."
)
st.sidebar.markdown(
    f"<p style='text-align: right; color: #555; margin-top: -10px; margin-bottom: 10px;'>"
    f"{initial_capital:,.0f}</p>",
    unsafe_allow_html=True
)

# Monthly contribution for dollar-cost averaging strategy
# Allows users to simulate regular investments over time
monthly_contribution = st.sidebar.number_input(
    "Monthly Additional Investment",
    value=0,
    min_value=0,
    step=100,
    help="Amount to invest additionally at each monthly rebalancing (Dollar-Cost Averaging)."
)
st.sidebar.markdown(
    f"<p style='text-align: right; color: #555; margin-top: -10px;'>"
    f"{monthly_contribution:,.0f}</p>",
    unsafe_allow_html=True
)

# Benchmark selection
if etf_df is not None:
    benchmark_options = etf_df['display'].tolist()
    # Look for common benchmark ETFs, with fallback to first available option
    # Adjust benchmarks based on selected stock list
    if st.session_state.selected_stock_list == 'Nifty50_Stocks.csv':
        # For Nifty 50, look for Indian market benchmarks
        possible_benchmarks = ['NIFTY', 'SENSEX', 'RELIANCE', 'TCS', 'HDFCBANK']
    else:
        # For NASDAQ, look for US market benchmarks
        possible_benchmarks = ['SPY', 'QQQ', 'IWM', 'VTI', 'VOO']
    
    default_benchmark = None
    
    for bench_ticker in possible_benchmarks:
        default_benchmark = next((opt for opt in benchmark_options if bench_ticker in opt), None)
        if default_benchmark:
            break
    
    # If no common benchmark found, use first available option
    if default_benchmark is None:
        default_benchmark = benchmark_options[0] if benchmark_options else ""
    
    selected_benchmark_display = st.sidebar.selectbox(
        "Benchmark Selection",
        options=benchmark_options,
        index=benchmark_options.index(default_benchmark) if default_benchmark in benchmark_options else 0,
        help="Select the benchmark index to compare strategy performance."
    )
    benchmark_ticker = selected_benchmark_display.split(' - ')[0]
else:
    # This should not happen as the stock list is now required
    st.error("❌ Critical Error: Stock list could not be loaded for benchmark selection. Application cannot continue.")
    st.stop()

# ============================================================================
# SECTION 5: ENGINE CONFIGURATION
# ============================================================================

st.sidebar.header("2. ⚙️ Execution Engine Settings")

# Data frequency selection
backtest_type = st.sidebar.radio(
    "Backtest Data Frequency",
    ('Daily', 'Monthly'),
    index=1,
    help="Choose the time unit for backtesting:\n- Daily: Uses daily data\n- Monthly: Uses monthly data"
)

# Rebalancing frequency
rebalance_freq = st.sidebar.radio(
    "Rebalancing Frequency",
    ('Monthly', 'Quarterly'),
    index=0,
    help="Select how often to rebalance the portfolio asset weights."
)

# Rebalancing day logic
rebalance_day_help = """
Determines the rebalancing timing. Example for February portfolio:

**End of Month:**
- **Decision Point:** January 31 (last trading day of January)
- **Data Used:** All data up to January 31
- **Result:** Use "January's report card" to plan February. Most standard approach.

**Start of Month:**
- **Decision Point:** February 1 (first trading day of February)
- **Data Used:** All data up to February 1
- **Result:** Include "February 1's performance" in the February plan.
"""

rebalance_day = st.sidebar.radio(
    "Rebalancing Reference Day",
    ('End of Month', 'Start of Month'),
    index=0,
    help=rebalance_day_help
)

# Transaction costs simulation for realistic backtesting
# Models real-world trading expenses (fees, slippage)
transaction_cost = st.sidebar.slider(
    "Transaction Cost (%)",
    0.0, 1.0, 0.1, 0.01,
    help="Simulate transaction costs (fees, slippage) on buy/sell. One-way basis."
)

# Risk-free rate for performance benchmarking
# Used in Sharpe Ratio calculations to measure excess returns
risk_free_rate = st.sidebar.slider(
    "Risk-Free Rate (%)",
    0.0, 5.0, 1.5, 0.1,
    help="Risk-free rate for Sharpe Ratio calculation. Typically US short-term treasury yield."
)

# ============================================================================
# SECTION 6: TICKER MANAGEMENT
# ============================================================================

with st.sidebar.expander("🔧 Ticker Management"):
    st.info("💡 Add or delete tickers for temporary session use")
    
    st.markdown("### 📋 Current Stock List")
    current_stocks_df = load_stock_list(st.session_state.selected_stock_list)
    
    if current_stocks_df is not None:
        # Show the first 10 stocks in the list as a preview
        st.dataframe(current_stocks_df.head(10), height=200)
        st.caption(f"📊 Displaying 10 of {len(current_stocks_df)} available stocks")
    else:
        # This should not happen as the stock list is now required
        st.error("❌ Critical Error: Stock list could not be loaded for ticker management. Application cannot continue.")
        st.stop()

    # Add new ticker
    st.markdown("---")
    st.markdown("###### Add New Ticker")
    
    with st.form(key='add_ticker_form', clear_on_submit=True):
        new_ticker = st.text_input("Ticker to add (e.g., TSLA)").strip().upper()
        new_name = st.text_input("Stock/ETF name (e.g., Tesla Inc.)").strip()
        
        submitted = st.form_submit_button("Add Ticker")
        
        if submitted:
            if new_ticker and new_name:
                # Determine file path
                if getattr(sys, 'frozen', False):
                    application_path = os.path.dirname(sys.executable)
                else:
                    application_path = os.path.dirname(os.path.abspath(__file__))
                csv_path = os.path.join(application_path, st.session_state.selected_stock_list)

                # Check for duplicates by reading file directly
                try:
                    df_from_disk = pd.read_csv(csv_path, encoding='utf-8')
                except FileNotFoundError:
                    df_from_disk = pd.DataFrame(columns=['Ticker'])
                
                if new_ticker not in df_from_disk['Ticker'].str.upper().values:
                    try:
                        file_exists = os.path.exists(csv_path)
                        
                        with open(csv_path, 'a', newline='', encoding='utf-8') as f:
                            writer = csv.writer(f)
                            if not file_exists or os.path.getsize(csv_path) == 0:
                                writer.writerow(['Ticker', 'Name'])
                            writer.writerow([new_ticker, new_name])
                        
                        st.success(f"'{new_name}' ({new_ticker}) added successfully!")
                        load_stock_list.clear()
                        
                        # Store current selections before rerun
                        st.session_state.temp_selection_agg = st.session_state.selected_aggressive
                        st.session_state.temp_selection_def = st.session_state.selected_defensive
                        st.session_state.temp_selection_can = st.session_state.selected_canary
                        st.rerun()
                        
                    except Exception as e:
                        st.error(f"Error writing to file: {e}")
                else:
                    st.error(f"'{new_ticker}' already exists.")
            else:
                st.warning("Please enter both ticker and name.")

    # Delete existing tickers
    if current_stocks_df is not None and not current_stocks_df.empty:
        st.markdown("---")
        st.markdown("###### Delete Existing Tickers")
        
        tickers_to_delete = st.multiselect(
            "Select tickers to delete:",
            options=current_stocks_df['Ticker'].tolist()
        )
        
        if st.button("Delete Tickers"):
            if tickers_to_delete:
                try:
                    updated_df = current_stocks_df[
                        ~current_stocks_df['Ticker'].isin(tickers_to_delete)
                    ]
                    
                    if getattr(sys, 'frozen', False):
                        application_path = os.path.dirname(sys.executable)
                    else:
                        application_path = os.path.dirname(os.path.abspath(__file__))
                    csv_path = os.path.join(application_path, st.session_state.selected_stock_list)

                    updated_df.to_csv(csv_path, index=False, encoding='utf-8')
                    st.success(f"Deleted {len(tickers_to_delete)} ticker(s)!")
                    
                    load_stock_list.clear()
                    
                    # Store current selections before rerun
                    st.session_state.temp_selection_agg = st.session_state.selected_aggressive
                    st.session_state.temp_selection_def = st.session_state.selected_defensive
                    st.session_state.temp_selection_can = st.session_state.selected_canary
                    st.rerun()

                except Exception as e:
                    st.error(f"Error modifying file: {e}")
            else:
                st.warning("Please select tickers to delete first.")

# ============================================================================
# SECTION 7: ASSET CLASS CONFIGURATION
# ============================================================================

st.sidebar.header("3. 🏢 Asset Class Settings")

if etf_df is not None:
    display_list = etf_df['display'].tolist()

    # Restore temporary selections after rerun
    if 'temp_selection_agg' in st.session_state:
        st.session_state.selected_aggressive = st.session_state.temp_selection_agg
        del st.session_state.temp_selection_agg
    if 'temp_selection_def' in st.session_state:
        st.session_state.selected_defensive = st.session_state.temp_selection_def
        del st.session_state.temp_selection_def
    if 'temp_selection_can' in st.session_state:
        st.session_state.selected_canary = st.session_state.temp_selection_can
        del st.session_state.temp_selection_can

    # Default asset selections - using stocks from our selected stock list
    # Adjust defaults based on which stock list is selected
    if st.session_state.selected_stock_list == 'Nifty50_Stocks.csv':
        # For Nifty 50, use Indian market-relevant defaults
        default_canary_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['RELIANCE', 'HDFC', 'ICICI', 'SBI'])
        ][:1]  # Take first match or empty list
        
        default_aggressive_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['TCS', 'INFY', 'HDFCBANK', 'RELIANCE', 'LT', 'ITC', 'AXISBANK', 'BHARTIARTL'])
        ][:8]  # Take up to 8 matches
        
        default_defensive_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['SBI', 'HDFC', 'ICICI', 'RELIANCE'])
        ][:2]  # Take up to 2 matches
    else:
        # For NASDAQ, use technology-focused defaults
        default_canary_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['TIP', 'BOND', 'TIPS'])
        ][:1]  # Take first match or empty list
        
        default_aggressive_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'TSLA', 'GOOGL', 'META', 'PEP', 'COST', 'QCOM'])
        ][:8]  # Take up to 8 matches
        
        default_defensive_list = [
            d for d in display_list
            if any(keyword in d.upper() for keyword in ['IEF', 'TLT', 'BIL', 'BOND', 'TREASURY'])
        ][:2]  # Take up to 2 matches

    # Asset selection popovers
    with st.sidebar.expander("Select Canary Assets"):
        st.multiselect(
            "Search Canary Assets",
            display_list,
            default=st.session_state.get('selected_canary', default_canary_list),
            key='selected_canary'
        )
        
    with st.sidebar.expander("Select Aggressive Assets"):
        st.multiselect(
            "Search Aggressive Assets",
            display_list,
            default=st.session_state.get('selected_aggressive', default_aggressive_list),
            key='selected_aggressive'
        )
        
    with st.sidebar.expander("Select Defensive Assets"):
        st.multiselect(
            "Search Defensive Assets",
            display_list,
            default=st.session_state.get('selected_defensive', default_defensive_list),
            key='selected_defensive'
        )

    # Extract tickers from selections
    aggressive_tickers = [s.split(' - ')[0] for s in st.session_state.selected_aggressive]
    defensive_tickers = [s.split(' - ')[0] for s in st.session_state.selected_defensive]
    canary_tickers = [s.split(' - ')[0] for s in st.session_state.selected_canary]

    # Display selected assets
    with st.sidebar.expander("✅ Selected Assets List", expanded=True):
        st.markdown("**Canary**")
        st.info(f"{', '.join(canary_tickers) if canary_tickers else 'None'}")
        st.markdown("**Aggressive**")
        st.success(f"{', '.join(aggressive_tickers) if aggressive_tickers else 'None'}")
        st.markdown("**Defensive**")
        st.warning(f"{', '.join(defensive_tickers) if defensive_tickers else 'None'}")
        
else:
    # This should not happen as the stock list is now required
    st.error("❌ Critical Error: Stock list could not be loaded. Application cannot continue.")
    st.stop()

# ============================================================================
# SECTION 8: SIGNAL CONFIGURATION
# ============================================================================

st.sidebar.header("4. 📊 Signal Settings")

momentum_type_help = """
- **13612U**: Average returns over 1, 3, 6, 12 months for stable signal (HAA strategy default)
- **Average Momentum**: Average returns over user-specified periods
- **Relative Momentum**: Select asset with highest return over specified period (good for trending markets)
"""

momentum_type = st.sidebar.selectbox(
    "Momentum Type", 
    ('13612U', 'Average Momentum', 'Relative Momentum'), 
    help=momentum_type_help
)

momentum_periods_str = st.sidebar.text_input(
    "Momentum Periods (months, comma-separated)", 
    value='1, 3, 6, 12',
    help="""
    - **13612U**: This input is ignored
    - **Average Momentum**: Enter periods to use, comma-separated (e.g., 3, 6, 9)
    - **Relative Momentum**: Only first value is used (e.g., '6' for 6-month relative momentum)
    """
)

# Parse momentum periods
try:
    momentum_periods = [int(p.strip()) for p in momentum_periods_str.split(',')]
except (ValueError, AttributeError):
    momentum_periods = [1, 3, 6, 12]  # Default fallback

# ============================================================================
# SECTION 9: PORTFOLIO CONSTRUCTION STRATEGY
# ============================================================================

st.sidebar.header("5. 🎯 Portfolio Construction Strategy")

use_canary = st.sidebar.toggle(
    "Use Canary Assets (Risk-On/Off)", 
    value=True,
    help="When checked, invest in aggressive assets only when canary momentum is positive. "
         "When unchecked, always invest within aggressive assets only."
)

use_hybrid_protection = st.sidebar.toggle(
    "Use Hybrid Protection", 
    value=True,
    help="When checked, replace aggressive assets with negative momentum with defensive assets."
)

top_n_aggressive = st.sidebar.number_input(
    "Aggressive Assets Top N", 
    min_value=1, 
    max_value=10, 
    value=4,
    help="Select top N aggressive assets with highest momentum."
)

top_n_defensive = st.sidebar.number_input(
    "Defensive Assets Top N", 
    min_value=1, 
    max_value=10, 
    value=1,
    help="Select top N defensive assets with highest momentum."
)

# Minimum allocation for each asset
min_allocation = st.sidebar.number_input(
    "Minimum Asset Allocation (%)",
    min_value=0.0,
    max_value=100.0,
    value=0.0,
    step=0.1,
    help="Set minimum percentage allocation for each asset in the portfolio."
)

weighting_scheme = st.sidebar.selectbox(
    "Asset Allocation Method",
    ('Equal Weight', 'Market Cap Weight', 'Risk Parity', 'Mean Variance Optimization'),
    help="Determine how to weight selected assets."
)

# ============================================================================
# SECTION 10: UNIT AND INTEGRATION TESTING FACILITY
# ============================================================================
# This section provides comprehensive testing capabilities to verify that all
# components of the application are working correctly. It includes both unit
# tests for individual functions and integration tests for complete workflows.

with st.sidebar.expander("🧪 Testing Facility"):
    st.info("Comprehensive Unit and Integration Tests")
    st.write("This section provides testing capabilities to verify the application is working correctly.")
    
    # Unit tests for individual functions
    st.markdown("#### 🔬 Unit Tests")
    
    # Test data loading functions
    if st.button("Run Data Loading Tests"):
        with st.spinner('Running data loading tests...'):
            # Test 1: Check if stock list loads correctly
            try:
                test_stock_list = load_stock_list(st.session_state.selected_stock_list)
                if test_stock_list is not None and not test_stock_list.empty:
                    st.success(f"✅ Stock list '{st.session_state.selected_stock_list}' loaded successfully")
                else:
                    st.error("❌ Stock list failed to load")
            except Exception as e:
                st.error(f"❌ Stock list loading failed: {str(e)}")
            
            # Test 2: Check if we can get price data for sample tickers
            try:
                sample_tickers = ['AAPL', 'MSFT'] if st.session_state.selected_stock_list == 'NASDAQ_Stocks.csv' else ['RELIANCE.NS', 'TCS.NS']
                sample_prices, failed, culprit = get_price_data(
                    sample_tickers,
                    pd.to_datetime('2023-01-01').date(),
                    pd.to_datetime('2023-12-31').date()
                )
                if sample_prices is not None:
                    success_count = len([t for t in sample_tickers if t in sample_prices.columns])
                    st.success(f"✅ Price data fetching works ({success_count}/{len(sample_tickers)} tickers loaded)")
                else:
                    st.error("❌ Price data fetching failed")
            except Exception as e:
                st.error(f"❌ Price data fetching failed: {str(e)}")
    
    # Test calculation functions
    if st.button("Run Calculation Tests"):
        with st.spinner('Running calculation tests...'):
            try:
                # Test momentum calculation functions
                test_stock_list = load_stock_list(st.session_state.selected_stock_list)
                if test_stock_list is not None and not test_stock_list.empty:
                    sample_tickers = test_stock_list['Ticker'].head(3).tolist()
                    sample_prices, _, _ = get_price_data(
                        sample_tickers,
                        pd.to_datetime('2023-01-01').date(),
                        pd.to_datetime('2023-03-31').date()
                    )
                    if sample_prices is not None and not sample_prices.empty:
                        # Test full momentum calculation
                        config_test = {
                            'momentum_params': {
                                'type': '13612U',
                                'periods': [1, 3, 6, 12]
                            }
                        }
                        momentum_test = calculate_full_momentum(sample_prices, config_test)
                        if momentum_test is not None:
                            st.success("✅ Full momentum calculations work")
                        else:
                            st.error("❌ Full momentum calculations failed")
                        
                        # Test signal calculation
                        signal_test = calculate_signals(sample_prices, config_test)
                        if signal_test is not None and not signal_test.empty:
                            st.success("✅ Signal calculations work")
                        else:
                            st.error("❌ Signal calculations failed")
                    else:
                        st.error("❌ Sample price data unavailable for calculation testing")
            except Exception as e:
                st.error(f"❌ Calculation tests failed: {str(e)}")
    
    # Test portfolio construction functions
    if st.button("Run Portfolio Construction Tests"):
        with st.spinner('Running portfolio construction tests...'):
            try:
                # Test portfolio construction function
                test_stock_list = load_stock_list(st.session_state.selected_stock_list)
                if test_stock_list is not None and not test_stock_list.empty:
                    sample_tickers = test_stock_list['Ticker'].head(5).tolist()
                    sample_prices, _, _ = get_price_data(
                        sample_tickers,
                        pd.to_datetime('2023-01-01').date(),
                        pd.to_datetime('2023-03-31').date()
                    )
                    if sample_prices is not None and not sample_prices.empty:
                        # Create mock momentum scores for testing
                        mock_momentum = pd.DataFrame(
                            np.random.randn(len(sample_prices), len(sample_tickers)),
                            index=sample_prices.index,
                            columns=sample_tickers
                        )
                        
                        # Test configuration
                        config_test = {
                            'portfolio_params': {
                                'use_canary': True,
                                'use_hybrid_protection': True,
                                'top_n_aggressive': 3,
                                'top_n_defensive': 1,
                                'weighting': 'Equal Weight'
                            },
                            'tickers': {
                                'AGGRESSIVE': sample_tickers[:3],
                                'DEFENSIVE': sample_tickers[3:],
                                'CANARY': sample_tickers[:1]
                            }
                        }
                        
                        # Test portfolio construction
                        weights_test, mode_test = construct_portfolio(
                            mock_momentum,
                            config_test,
                            sample_tickers
                        )
                        if weights_test is not None and mode_test is not None:
                            st.success("✅ Portfolio construction works")
                        else:
                            st.error("❌ Portfolio construction failed")
                    else:
                        st.error("❌ Sample price data unavailable for portfolio testing")
            except Exception as e:
                st.error(f"❌ Portfolio construction tests failed: {str(e)}")
    
    # Integration tests for complete workflows
    st.markdown("#### 🔄 Integration Tests")
    
    if st.button("Run Complete Workflow Test"):
        with st.spinner('Running complete workflow test...'):
            try:
                # Test a minimal backtest workflow
                test_stock_list = load_stock_list(st.session_state.selected_stock_list)
                if test_stock_list is not None and not test_stock_list.empty:
                    # Select a few sample tickers
                    sample_tickers = test_stock_list['Ticker'].head(4).tolist()
                    
                    # Get price data
                    prices_test, failed_test, culprit_test = get_price_data(
                        sample_tickers,
                        pd.to_datetime('2023-01-01').date(),
                        pd.to_datetime('2023-06-30').date()
                    )
                    
                    if prices_test is not None and not prices_test.empty:
                        st.success(f"✅ Data pipeline works ({len(sample_tickers) - len(failed_test)} of {len(sample_tickers)} tickers loaded)")
                        
                        # Test momentum calculation
                        config_test = {
                            'momentum_params': {
                                'type': '13612U',
                                'periods': [1, 3, 6, 12]
                            }
                        }
                        momentum_scores_test = calculate_full_momentum(prices_test, config_test)
                        if momentum_scores_test is not None:
                            st.success("✅ Momentum calculation pipeline works")
                            
                            # Test portfolio construction
                            portfolio_config_test = {
                                'portfolio_params': {
                                    'use_canary': False,  # Simplify for test
                                    'use_hybrid_protection': True,
                                    'top_n_aggressive': 2,
                                    'top_n_defensive': 1,
                                    'weighting': 'Equal Weight'
                                },
                                'tickers': {
                                    'AGGRESSIVE': sample_tickers[:2],
                                    'DEFENSIVE': sample_tickers[2:],
                                    'CANARY': []
                                }
                            }
                            
                            weights_test, mode_test = construct_portfolio(
                                momentum_scores_test,
                                portfolio_config_test,
                                sample_tickers
                            )
                            
                            if weights_test is not None and not weights_test.empty:
                                st.success("✅ Portfolio construction pipeline works")
                                
                                # Test performance calculation
                                returns_test = prices_test.pct_change().fillna(0)
                                portfolio_returns_test = (weights_test.shift(1) * returns_test).sum(axis=1)
                                
                                if not portfolio_returns_test.empty:
                                    st.success("✅ Performance calculation pipeline works")
                                    st.success("🎉 Complete workflow test passed!")
                                else:
                                    st.error("❌ Performance calculation failed")
                            else:
                                st.error("❌ Portfolio construction failed")
                        else:
                            st.error("❌ Momentum calculation failed")
                    else:
                        st.error("❌ Data loading failed for workflow test")
                else:
                    st.error("❌ Stock list unavailable for workflow test")
            except Exception as e:
                st.error(f"❌ Complete workflow test failed: {str(e)}")
    
    st.markdown("#### 📊 Test Summary")
    st.write("The testing facility runs various checks to ensure all application components function correctly:")
    st.markdown("""
    - **Unit Tests**: Individual function verification
    - **Integration Tests**: Complete workflow validation
    - **Data Pipeline Tests**: End-to-end data flow verification
    """)

# ============================================================================
# SECTION 11: CONFIGURATION CHANGE DETECTION
# ============================================================================

def gather_current_config():
    """Collect all current sidebar settings into a dictionary."""
    return {
        'start_date': start_date,
        'end_date': end_date,
        'initial_capital': initial_capital,
        'monthly_contribution': monthly_contribution,
        'benchmark': benchmark_ticker,
        'backtest_type': backtest_type,
        'rebalance_freq': rebalance_freq,
        'rebalance_day': rebalance_day,
        'transaction_cost': transaction_cost / 100,
        'risk_free_rate': risk_free_rate / 100,
        'min_allocation': min_allocation,
        'tickers': {
            'AGGRESSIVE': aggressive_tickers,
            'DEFENSIVE': defensive_tickers,
            'CANARY': canary_tickers
        },
        'momentum_params': {
            'type': momentum_type,
            'periods': momentum_periods
        },
        'portfolio_params': {
            'use_canary': use_canary,
            'use_hybrid_protection': use_hybrid_protection,
            'top_n_aggressive': top_n_aggressive,
            'top_n_defensive': top_n_defensive,
            'weighting': weighting_scheme
        }
    }

current_config = gather_current_config()

# Detect configuration changes
if 'last_run_config' in st.session_state:
    settings_are_different = (st.session_state.last_run_config != current_config)
    st.session_state.settings_changed = settings_are_different

    if settings_are_different and not st.session_state.get('toast_shown', False):
        st.toast("⚙️ Settings have been changed!", icon="💡")
        st.session_state.toast_shown = True
else:
    st.session_state.settings_changed = False

# ============================================================================
# SECTION 12: DATA FETCHING FUNCTIONS
# ============================================================================

@st.cache_data(ttl=3600)
def get_price_data(tickers, start, end):
    """
    Download historical price data for given tickers.
    
    This function fetches historical price data from Yahoo Finance for the specified
    tickers within the given date range. It handles missing data and identifies
    tickers that may start trading later than others (culprit tickers).
    
    Args:
        tickers: List of ticker symbols
        start: Start date
        end: End date
        
    Returns:
        tuple: (prices DataFrame, list of failed tickers, list of culprit tickers)
    """
    try:
        # Download with auto_adjust=False to get 'Adj Close' column
        raw_data = yf.download(
            tickers,
            start=start,
            end=end,
            progress=False,
            auto_adjust=False
        )
        
        if raw_data.empty:
            st.error("Failed to download data.")
            return None, None, None

        # Prefer Adj Close, fallback to Close
        if 'Adj Close' in raw_data.columns:
            prices = raw_data['Adj Close'].copy()
        else:
            st.warning("'Adj Close' not available for some tickers, using 'Close' instead.")
            prices = raw_data['Close'].copy()
        
        # Remove rows with all NaN values
        prices.dropna(axis=0, how='all', inplace=True)
        
        # Identify successful and failed tickers
        successful_tickers = [
            t for t in tickers 
            if t in prices.columns and not prices[t].isnull().all()
        ]
        failed_tickers = [t for t in tickers if t not in successful_tickers]

        # Find "culprit" tickers (those starting latest)
        if not successful_tickers:
            return pd.DataFrame(), failed_tickers, []

        start_dates = {
            ticker: prices[ticker].first_valid_index() 
            for ticker in successful_tickers
        }
        
        valid_start_dates = [d for d in start_dates.values() if pd.notna(d)]
        
        if not valid_start_dates:
            return prices[successful_tickers].dropna(axis=0, how='any'), failed_tickers, []

        actual_latest_start = max(valid_start_dates)
        
        # Only consider as "culprit" if significantly later than user's requested start
        user_start_date_first_trading_day = prices.index[0]
        culprit_tickers = []
        
        if actual_latest_start > user_start_date_first_trading_day:
            culprit_tickers = [
                ticker for ticker, date in start_dates.items() 
                if date == actual_latest_start
            ]

        # Return data with all rows having complete data
        final_prices = prices[successful_tickers].dropna(axis=0, how='any')

        return final_prices, failed_tickers, culprit_tickers
        
    except Exception as e:
        st.error(f"Error downloading data: {e}")
        return None, None, None

# ============================================================================
# SECTION 13: MOMENTUM CALCULATION FUNCTIONS
# ============================================================================

def calculate_full_momentum(prices, config):
    """
    Calculate momentum scores for entire period (for visualization).
    
    This function computes momentum scores based on the selected momentum type
    and periods specified in the configuration. It supports multiple momentum
    calculation methods including the 13612U method and custom period averaging.
    
    Args:
        prices: DataFrame of historical prices
        config: Configuration dictionary
        
    Returns:
        DataFrame of momentum scores
    """
    mom_type = config['momentum_params']['type']
    
    if mom_type == '13612U':
        mom_periods = [1, 3, 6, 12]
    else:
        mom_periods = config['momentum_params'].get('periods', [1, 3, 6, 12])

    # Calculate returns for each period (approximate: 1 month ≈ 21 trading days)
    returns_dfs = []
    for month in mom_periods:
        returns_dfs.append(prices.pct_change(periods=month * 21).fillna(0))
        
    # Average all period returns
    if not returns_dfs:
        return pd.DataFrame(0, index=prices.index, columns=prices.columns)
        
    full_momentum_scores = sum(returns_dfs) / len(returns_dfs)
    return full_momentum_scores

def calculate_signals(prices, config):
    """
    Calculate momentum signals at rebalancing dates.
    
    Args:
        prices: DataFrame of historical prices
        config: Configuration dictionary
        
    Returns:
        DataFrame of momentum scores at rebalancing dates
    """
    prices_copy = prices.copy()
    
    # Determine rebalancing dates based on frequency and day option
    day_option = 'last' if config['rebalance_day'] == 'End of Month' else 'first'
    
    if config['rebalance_freq'] == 'Quarterly':
        prices_copy['year_quarter'] = prices_copy.index.to_period('Q').strftime('%Y-Q%q')
        rebal_dates = prices_copy.drop_duplicates('year_quarter', keep=day_option).index
    else:  # Monthly
        prices_copy['year_month'] = prices_copy.index.strftime('%Y-%m')
        rebal_dates = prices_copy.drop_duplicates('year_month', keep=day_option).index

    momentum_scores = pd.DataFrame(index=rebal_dates, columns=prices.columns)
    mom_type = config['momentum_params']['type']

    # Set momentum periods based on type
    if mom_type == '13612U':
        mom_periods = [1, 3, 6, 12]
    else:
        mom_periods = config['momentum_params']['periods']

    # Calculate momentum scores
    if mom_type in ['13612U', 'Average Momentum']:
        for date in rebal_dates:
            returns = []
            for month in mom_periods:
                past_date = date - pd.DateOffset(months=month)
                
                if past_date < prices.index[0]:
                    returns.append(pd.Series(0.0, index=prices.columns))
                    continue
                    
                past_price_idx = prices.index.get_indexer([past_date], method='nearest')[0]
                returns.append(prices.loc[date] / prices.iloc[past_price_idx] - 1)
                
            if returns:
                valid_returns = [r for r in returns if not r.empty]
                if valid_returns:
                    momentum_scores.loc[date] = sum(valid_returns) / len(valid_returns)
                else:
                    momentum_scores.loc[date] = 0.0
    
    elif mom_type == 'Relative Momentum':
        if not mom_periods:
            st.error("Momentum periods not set.")
            return pd.DataFrame()
            
        period_days = mom_periods[0] * 21
        momentum_scores = prices.pct_change(periods=period_days)
        momentum_scores = momentum_scores.loc[rebal_dates].fillna(0)
            
    return momentum_scores.astype(float)

# ============================================================================
# SECTION 14: PORTFOLIO CONSTRUCTION FUNCTION
# ============================================================================

def construct_portfolio(momentum_scores, config, successful_tickers):
    """
    Construct portfolio weights based on momentum signals and strategy rules.
    
    This function implements the core portfolio construction logic based on:
    - Risk-on/risk-off signals from canary assets
    - Top N selection of aggressive and defensive assets
    - Hybrid protection (replacing negative momentum assets with defensive ones)
    - Multiple weighting schemes with minimum allocation criteria
    
    Args:
        momentum_scores: DataFrame of momentum scores at rebalancing dates
        config: Configuration dictionary
        successful_tickers: List of valid tickers
        
    Returns:
        tuple: (target_weights DataFrame, investment_mode Series)
    """
    # Extract asset lists
    canary_assets = [t for t in config['tickers']['CANARY'] if t in successful_tickers]
    aggressive_assets = [t for t in config['tickers']['AGGRESSIVE'] if t in successful_tickers]
    defensive_assets = [t for t in config['tickers']['DEFENSIVE'] if t in successful_tickers]
    
    params = config['portfolio_params']
    min_allocation = config.get('min_allocation', 0.0) / 100.0  # Convert percentage to decimal
    
    # Initialize output DataFrames
    target_weights = pd.DataFrame(
        index=momentum_scores.index,
        columns=momentum_scores.columns
    ).fillna(0.0)
    
    investment_mode = pd.Series(index=momentum_scores.index, dtype=str)

    # Process each rebalancing date
    for date in momentum_scores.index:
        # Get best defensive assets
        best_defensive_assets = []
        if defensive_assets:
            best_defensive_scores = momentum_scores.loc[date, defensive_assets].dropna()
            if not best_defensive_scores.empty:
                best_defensive_assets = best_defensive_scores.nlargest(
                    params['top_n_defensive']
                ).index.tolist()
        
        # Determine risk-on/risk-off state using canary
        is_risk_on = True
        if params['use_canary'] and canary_assets:
            canary_score = momentum_scores.loc[date, canary_assets].mean()
            if canary_score <= 0:
                is_risk_on = False

        # Construct portfolio based on risk state
        if is_risk_on:
            investment_mode.loc[date] = 'Aggressive'
            top_aggressive_assets = momentum_scores.loc[date, aggressive_assets].dropna().nlargest(
                params['top_n_aggressive']
            )
            
            if not top_aggressive_assets.empty:
                # Apply selected weighting scheme - unified implementation
                def apply_weighting_scheme(assets, scheme):
                    if scheme == 'Equal Weight':
                        weight_per_asset = 1.0 / len(assets)
                        return {asset: weight_per_asset for asset in assets.index}
                    elif scheme == 'Market Cap Weight':
                        # Placeholder for market cap weighting (would need market cap data)
                        weight_per_asset = 1.0 / len(assets)
                        return {asset: weight_per_asset for asset in assets.index}
                    elif scheme == 'Risk Parity':
                        # Placeholder for risk parity weighting (would need volatility data)
                        weight_per_asset = 1.0 / len(assets)
                        return {asset: weight_per_asset for asset in assets.index}
                    elif scheme == 'Mean Variance Optimization':
                        # Use mean variance optimization
                        if len(assets) > 1:
                            # Get returns for top assets
                            asset_returns = momentum_scores.loc[:, assets.index].pct_change().fillna(0)
                            mv_results = mean_variance_optimization(asset_returns)
                            return dict(zip(assets.index, mv_results['weights']))
                        else:
                            weight_per_asset = 1.0 / len(assets)
                            return {asset: weight_per_asset for asset in assets.index}
                    return None

                weights = apply_weighting_scheme(top_aggressive_assets, params['weighting'])

                # Apply weights with hybrid protection if enabled
                for asset, base_weight in weights.items():
                    # Apply hybrid protection if enabled
                    if params['use_hybrid_protection'] and momentum_scores.loc[date, asset] <= 0:
                        if best_defensive_assets:
                            for def_asset in best_defensive_assets:
                                target_weights.loc[date, def_asset] += (
                                    base_weight / len(best_defensive_assets)
                                )
                    else:
                        target_weights.loc[date, asset] = base_weight
                        
                # Apply minimum allocation constraint
                if min_allocation > 0:
                    for asset in target_weights.columns:
                        if target_weights.loc[date, asset] > 0:
                            target_weights.loc[date, asset] = max(
                                target_weights.loc[date, asset], 
                                min_allocation
                            )
                            
                    # Renormalize weights to sum to 1
                    total_weight = target_weights.loc[date].sum()
                    if total_weight > 0:
                        target_weights.loc[date] = target_weights.loc[date] / total_weight
            else:
                # No valid aggressive assets, switch to defensive
                investment_mode.loc[date] = 'Defensive'
                if best_defensive_assets:
                    for def_asset in best_defensive_assets:
                        target_weights.loc[date, def_asset] = 1.0 / len(best_defensive_assets)
        else:
            # Risk-off: use defensive assets
            investment_mode.loc[date] = 'Defensive'
            if best_defensive_assets:
                for def_asset in best_defensive_assets:
                    target_weights.loc[date, def_asset] = 1.0 / len(best_defensive_assets)
                
    return target_weights, investment_mode

# ============================================================================
# SECTION 15: PERFORMANCE CALCULATION FUNCTIONS
# ============================================================================

def calculate_cumulative_returns_with_dca(returns_series, initial_capital, 
                                          monthly_contribution, contribution_dates):
    """
    Calculate cumulative asset value incorporating dollar-cost averaging.
    
    Args:
        returns_series: Series of portfolio returns
        initial_capital: Starting capital amount
        monthly_contribution: Amount to add each period
        contribution_dates: Dates when contributions occur
        
    Returns:
        Series of cumulative portfolio values
    """
    portfolio_values = []
    current_capital = initial_capital

    # Convert to set for fast lookup
    contribution_dates_set = set(contribution_dates)

    for date, ret in returns_series.items():
        # Apply return to current capital
        current_capital *= (1 + ret)
        
        # Add contribution if this is a contribution date
        if date in contribution_dates_set and monthly_contribution > 0:
            current_capital += monthly_contribution
            
        portfolio_values.append(current_capital)
    
    return pd.Series(portfolio_values, index=returns_series.index)

def get_mdd_details(series):
    """
    Calculate maximum drawdown and its start/end dates.
    
    Args:
        series: Series of portfolio values
        
    Returns:
        tuple: (mdd_value, mdd_start_date, mdd_end_date)
    """
    rolling_max = series.cummax()
    drawdown = (series - rolling_max) / rolling_max
    mdd_value = drawdown.min()
    mdd_end_date = drawdown.idxmin()
    
    # Find when the peak occurred before the trough
    pre_trough_series = series.loc[:mdd_end_date]
    mdd_start_date = pre_trough_series.idxmax()
    
    return mdd_value, mdd_start_date, mdd_end_date

def format_large_number(num, symbol='$'):
    """
    Format large numbers with K, M, B suffixes.
    
    Args:
        num: Number to format
        symbol: Currency symbol
        
    Returns:
        Formatted string
    """
    if abs(num) >= 1_000_000:
        return f"{symbol}{num / 1_000_000:.1f}B"
    elif abs(num) >= 1_000_000:
        return f"{symbol}{num / 1_000_000:.1f}M"
    elif abs(num) >= 1_000:
        return f"{symbol}{num / 1_000:.1f}K"
    else:
        return f"{symbol}{num:,.0f}"

# ============================================================================
# SECTION 15.5: MEAN VARIANCE OPTIMIZATION FUNCTIONS
# ============================================================================

def mean_variance_optimization(returns_df, target_return=None):
    """
    Perform mean-variance optimization to find optimal portfolio weights.
    
    Args:
        returns_df: DataFrame of asset returns
        target_return: Target return for optimization (optional)
        
    Returns:
        dict: Optimal weights and statistics
    """
    # Calculate expected returns and covariance matrix
    expected_returns = returns_df.mean()
    cov_matrix = returns_df.cov()
    
    # Number of assets
    n_assets = len(expected_returns)
    
    # Initialize equal weights as default
    weights = np.array([1/n_assets] * n_assets)
    
    # Placeholder for optimization - in a full implementation, this would use scipy.optimize
    # For now, we'll return equal weights with calculated stats
    
    # Calculate portfolio return and volatility
    portfolio_return = np.sum(weights * expected_returns)
    portfolio_volatility = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
    
    # Calculate Sharpe ratio (assuming risk-free rate = 0 for simplicity)
    sharpe_ratio = portfolio_return / portfolio_volatility if portfolio_volatility > 0 else 0
    
    return {
        'weights': weights,
        'return': portfolio_return,
        'volatility': portfolio_volatility,
        'sharpe_ratio': sharpe_ratio
    }

# ============================================================================
# SECTION 16: MAIN PAGE TITLE AND FILE UPLOAD
# ============================================================================

st.markdown("<a id='top'></a>", unsafe_allow_html=True)
st.title("📈 Quantitative Momentum Backtester (QMB) v1.2")
st.markdown("""
**Welcome to the Quantitative Momentum Backtester (QMB)** - A comprehensive tool for testing momentum-based investment strategies.
This framework supports aggressive/defensive asset allocation, canary assets for risk management, and various momentum calculation methods.
""")

# Display toast message if exists
if 'toast_message' in st.session_state:
    st.toast(st.session_state.toast_message, icon="💾")
    del st.session_state.toast_message

# ============================================================================
# SECTION 17: BACKTEST EXECUTION BUTTON
# ============================================================================

run_button_clicked = st.button("Run Backtest", type="primary")

# Warning if settings changed but not yet run
if st.session_state.get('settings_changed', False) and not run_button_clicked:
    st.warning("⚙️ Settings have changed. Run backtest again to see latest results!")

# Execute backtest when button is clicked or when settings changed
if run_button_clicked or (st.session_state.get('settings_changed', False) and 'last_run_config' in st.session_state):
    if not run_button_clicked and st.session_state.get('settings_changed', False):
        st.info("🔄 Auto-running backtest due to parameter changes...")
    # Update configuration state
    st.session_state.last_run_config = current_config
    st.session_state.settings_changed = False
    st.session_state.toast_shown = False
    
    config = current_config
    
    # Prepare ticker list
    all_tickers = sorted(list(set(
        aggressive_tickers + defensive_tickers + canary_tickers + [benchmark_ticker]
    )))
    
    # Determine currency symbol based on tickers
    if any(ticker.endswith('.KS') for ticker in all_tickers):
        currency_symbol = '₩'
    else:
        currency_symbol = '$'
    
    with st.spinner('Loading data and running backtest...'):
        # Download price data
        prices, failed_tickers, culprit_tickers = get_price_data(
            all_tickers, 
            config['start_date'], 
            config['end_date']
        )
        
        if prices is None:
            st.error("Data loading failed. Stopping backtest.")
            st.stop()

        # Calculate momentum signals
        momentum_scores = calculate_signals(prices, config)
        if momentum_scores.empty:
            st.error("Momentum signal calculation failed.")
            st.stop()
        
        # Construct portfolio
        target_weights, investment_mode = construct_portfolio(
            momentum_scores, 
            config, 
            prices.columns.tolist()
        )
        
        # Calculate returns based on data frequency
        returns_freq = config['backtest_type'].split(' ')[0]
        
        if returns_freq == 'Monthly':
            rebal_dates = momentum_scores.index
            prices_rebal = prices.loc[rebal_dates]
            returns_rebal = prices_rebal.pct_change()
            
            # Calculate turnover and transaction costs
            turnover = (target_weights.shift(1) - target_weights).abs().sum(axis=1) / 2
            costs = turnover * config['transaction_cost']
            
            # Portfolio returns = weighted returns - costs
            portfolio_returns = (target_weights.shift(1) * returns_rebal).sum(axis=1) - costs
            portfolio_returns = portfolio_returns.fillna(0)
            
            benchmark_returns = returns_rebal[config['benchmark']].fillna(0)
            
        else:  # Daily
            # Forward fill weights for daily data
            daily_weights = target_weights.reindex(prices.index, method='ffill').fillna(0)
            
            # Mark rebalancing dates
            rebal_dates_series = pd.Series(index=prices.index, data=False)
            rebal_dates_series.loc[target_weights.index] = True
            
            # Calculate turnover and costs (only on rebalancing days)
            turnover = (daily_weights.shift(1) - daily_weights).abs().sum(axis=1) / 2
            costs = turnover * config['transaction_cost']
            
            daily_returns = prices.pct_change().fillna(0)
            portfolio_returns = (
                (daily_weights.shift(1) * daily_returns).sum(axis=1) - 
                costs.where(rebal_dates_series, 0)
            )
            benchmark_returns = daily_returns[config['benchmark']]

        # Calculate cumulative returns with DCA
        contribution_dates = target_weights.index
        cumulative_returns = calculate_cumulative_returns_with_dca(
            portfolio_returns, 
            config['initial_capital'], 
            config['monthly_contribution'], 
            contribution_dates
        )
        benchmark_cumulative = calculate_cumulative_returns_with_dca(
            benchmark_returns, 
            config['initial_capital'], 
            config['monthly_contribution'], 
            contribution_dates
        )
        
        # Calculate growth without DCA (for metrics)
        initial_cap = config['initial_capital']
        strategy_growth = (1 + portfolio_returns).cumprod() * initial_cap
        benchmark_growth = (1 + benchmark_returns).cumprod() * initial_cap

        # Calculate drawdowns
        strategy_dd = (strategy_growth / strategy_growth.cummax() - 1)
        benchmark_dd = (benchmark_growth / benchmark_growth.cummax() - 1)
        
        # Calculate time period
        first_valid_date = cumulative_returns.first_valid_index()
        years = (
            (cumulative_returns.index[-1] - first_valid_date).days / 365.25 
            if first_valid_date is not None else 0
        )
        
        # Initialize metrics
        cagr, bm_cagr, mdd, bm_mdd = (0,) * 4
        volatility, bm_volatility = (0,) * 2
        sharpe_ratio, bm_sharpe_ratio = (0,) * 2
        win_rate, bm_win_rate = (0,) * 2
        
        # Calculate performance metrics
        if years > 0:
            cagr = (strategy_growth.iloc[-1] / initial_cap) ** (1 / years) - 1
            bm_cagr = (benchmark_growth.iloc[-1] / initial_cap) ** (1 / years) - 1
            
            mdd, mdd_start, mdd_end = get_mdd_details(strategy_growth)
            bm_mdd, bm_mdd_start, bm_mdd_end = get_mdd_details(benchmark_growth)
            
            trading_periods = 12 if returns_freq == 'Monthly' else 252
            rf_rate = config['risk_free_rate']
            
            volatility = portfolio_returns.std() * np.sqrt(trading_periods)
            bm_volatility = benchmark_returns.std() * np.sqrt(trading_periods)
            
            sharpe_ratio = (
                (cagr - rf_rate) / volatility 
                if volatility != 0 else 0
            )
            bm_sharpe_ratio = (
                (bm_cagr - rf_rate) / bm_volatility 
                if bm_volatility != 0 else 0
            )
            
            win_rate = (
                (portfolio_returns > 0).sum() / len(portfolio_returns) 
                if len(portfolio_returns) > 0 else 0
            )
            bm_win_rate = (
                (benchmark_returns > 0).sum() / len(benchmark_returns) 
                if len(benchmark_returns) > 0 else 0
            )

        # Calculate contribution details
        total_months = len(target_weights.index)
        num_contributions = total_months - 1 if total_months > 0 else 0
        
        # Store results in session state
        st.session_state['results'] = {
            'prices': prices,
            'failed_tickers': failed_tickers,
            'culprit_tickers': culprit_tickers,
            'config': config,
            'currency_symbol': currency_symbol,
            'etf_df': etf_df,
            'momentum_scores': momentum_scores,
            'timeseries': {
                'portfolio_value': cumulative_returns,
                'benchmark_value': benchmark_cumulative,
                'strategy_growth': strategy_growth,
                'benchmark_growth': benchmark_growth,
                'strategy_drawdown': strategy_dd,
                'benchmark_drawdown': benchmark_dd
            },
            'investment_mode': investment_mode,
            'target_weights': target_weights,
            'initial_cap': initial_cap,
            'metrics': {
                'final_assets': cumulative_returns.iloc[-1],
                'total_contribution': config['initial_capital'] + (
                    config['monthly_contribution'] * num_contributions
                ),
                'total_profit': cumulative_returns.iloc[-1] - (
                    config['initial_capital'] + 
                    (config['monthly_contribution'] * num_contributions)
                ),
                'cagr': cagr,
                'mdd': mdd,
                'mdd_start': mdd_start,
                'mdd_end': mdd_end,
                'volatility': volatility,
                'sharpe_ratio': sharpe_ratio,
                'win_rate': win_rate,
                'bm_final_assets': benchmark_cumulative.iloc[-1],
                'bm_total_contribution': config['initial_capital'] + (
                    config['monthly_contribution'] * num_contributions
                ),
                'bm_total_profit': benchmark_cumulative.iloc[-1] - (
                    config['initial_capital'] + 
                    (config['monthly_contribution'] * num_contributions)
                ),
                'bm_cagr': bm_cagr,
                'bm_mdd': bm_mdd,
                'bm_mdd_start': bm_mdd_start,
                'bm_mdd_end': bm_mdd_end,
                'bm_volatility': bm_volatility,
                'bm_sharpe_ratio': bm_sharpe_ratio,
                'bm_win_rate': bm_win_rate,
            },
            'portfolio_returns': portfolio_returns,
            'benchmark_returns': benchmark_returns
        }
        
        # Clean up temporary state
        if 'backtest_save_name' in st.session_state:
            del st.session_state.backtest_save_name
        
        st.session_state.result_selector = "--- New Backtest Execution ---"

    # Clean up file upload state
    if 'last_uploaded_file_id' in st.session_state:
        del st.session_state['last_uploaded_file_id']

    st.rerun()

# ============================================================================
# SECTION 18: RESULTS DISPLAY TABS
# ============================================================================

tab1, tab2 = st.tabs(["🚀 New Backtest Results", "📊 Saved Results Comparison"])

# ============================================================================
# TAB 1: NEW BACKTEST RESULTS
# ============================================================================

with tab1:
    st.header("🚀 Backtest Results")
    st.divider()

    # File upload section
    st.subheader("View Saved .pkl File Results")
    uploaded_file_tab1 = st.file_uploader(
        "Upload a .pkl file to view detailed results.",
        type=['pkl'],
        key="uploader_tab1"
    )

    if uploaded_file_tab1 is not None:
        # Create unique file ID to prevent redundant loading
        current_file_id = f"{uploaded_file_tab1.name}-{uploaded_file_tab1.size}"
        
        # Only load if this is a new file
        if current_file_id != st.session_state.get('last_uploaded_file_id'):
            try:
                loaded_data = pickle.load(uploaded_file_tab1)
                st.session_state['results'] = loaded_data
                st.session_state.last_uploaded_file_id = current_file_id
                
                st.session_state.toast_message = (
                    f"'{uploaded_file_tab1.name}' loaded successfully."
                )
                st.rerun()
                
            except Exception as e:
                st.error(f"Error reading file: {e}")
                
    st.divider()

    # Display results if available
    if 'results' in st.session_state and st.session_state['results']:
        results = st.session_state['results']
        
        st.subheader(f"📑 Results Summary: {results.get('name', 'New Backtest')}")

        # Extract data from results
        prices = results['prices']
        failed_tickers = results['failed_tickers']
        culprit_tickers = results.get('culprit_tickers', [results.get('culprit_ticker')])
        config = results['config']
        currency_symbol = results['currency_symbol']
        etf_df = results['etf_df']
        
        timeseries = results['timeseries']
        cumulative_returns = timeseries['portfolio_value']
        benchmark_cumulative = timeseries['benchmark_value']
        strategy_growth = timeseries['strategy_growth']
        benchmark_growth = timeseries['benchmark_growth']
        
        investment_mode = results['investment_mode']
        target_weights = results['target_weights']
        initial_cap = results['initial_cap']
        metrics = results['metrics']
        portfolio_returns = results['portfolio_returns']
        benchmark_returns = results['benchmark_returns']

        # Configuration expander
        with st.expander("1. Backtest Configuration"):
            display_config = config.copy()
            
            # Convert datetime objects to strings for JSON display
            if isinstance(display_config.get('start_date'), datetime):
                display_config['start_date'] = display_config['start_date'].strftime('%Y-%m-%d')
            if isinstance(display_config.get('end_date'), datetime):
                display_config['end_date'] = display_config['end_date'].strftime('%Y-%m-%d')
            display_config.pop('tickers', None)
            
            st.json(display_config)
        
        # ====================================================================
        # Data Loading Information
        # ====================================================================
        
        st.header("1. Data Loading Information")
        
        actual_start_date_str = prices.index[0].strftime('%Y-%m-%d')
        requested_start_date_str = pd.to_datetime(config['start_date']).strftime('%Y-%m-%d')

        # Display warning if data starts later due to specific tickers
        if culprit_tickers:
            culprit_names = []
            for ticker in culprit_tickers:
                name = ticker
                if etf_df is not None:
                    match = etf_df[etf_df['Ticker'] == ticker]
                    if not match.empty:
                        name = match.iloc[0]['Name']
                culprit_names.append(f"'{name}'({ticker})")

            if len(culprit_tickers) == 1:
                culprits_str = culprit_names[0]
                reason_str = "'s data starts latest"
            else:
                culprits_str = ', '.join(culprit_names)
                reason_str = " etc. start latest"
            
            st.warning(
                f"⚠️ {culprits_str} {reason_str}, "
                f"backtest starts from **{actual_start_date_str}** "
                f"when all assets are available."
            )
        
        # Info if start date adjusted due to weekends/holidays
        elif actual_start_date_str > requested_start_date_str:
            st.info(
                f"💡 Backtest starts from **{actual_start_date_str}**, "
                f"the first trading day of the requested period."
            )

        # Display failed tickers if any
        if failed_tickers:
            st.warning(f"Failed to download: {', '.join(failed_tickers)}")
        
        # Data preview
        with st.expander("Data Preview (Last 5 Days)"):
            display_df = prices.tail().copy()
            
            # Replace ticker symbols with full names
            new_column_names = []
            for ticker in display_df.columns:
                full_name = ticker
                if etf_df is not None:
                    match = etf_df[etf_df['Ticker'] == ticker]
                    if not match.empty:
                        full_name = match.iloc[0]['Name']
                new_column_names.append(full_name)
            
            display_df.columns = new_column_names
            st.dataframe(display_df.style.format("{:,.0f}"))
        
        # ====================================================================
        # Asset Class Information
        # ====================================================================
        
        st.subheader("Asset Class Information")
        config_tickers = config.get('tickers', {})
        
        # Display benchmark
        benchmark_ticker = config.get('benchmark')
        if benchmark_ticker:
            st.markdown("**Benchmark**")
            benchmark_name = benchmark_ticker
            
            if etf_df is not None:
                match = etf_df[etf_df['Ticker'] == benchmark_ticker]
                if not match.empty:
                    benchmark_name = match.iloc[0]['Name']
            
            display_benchmark = (
                f"{benchmark_ticker} - {benchmark_name}" 
                if benchmark_ticker != benchmark_name 
                else benchmark_ticker
            )
            
            st.markdown(
                f'<div style="background-color: #f0f2f6; border-radius: 0.25rem; '
                f'padding: 0.75rem; color: #31333F; margin-bottom: 1rem;">'
                f'{display_benchmark}</div>',
                unsafe_allow_html=True
            )
        
        # Helper function to format asset lists
        def format_asset_list(ticker_list, df):
            """Format ticker list with full names."""
            if not ticker_list:
                return "None"
            
            formatted_items = []
            for ticker in ticker_list:
                full_name = ticker
                if df is not None:
                    match = df[df['Ticker'] == ticker]
                    if not match.empty:
                        full_name = match.iloc[0]['Name']
                
                display_item = (
                    f"{ticker} - {full_name}" 
                    if ticker != full_name 
                    else ticker
                )
                formatted_items.append(display_item)
            
            return ", \n".join(formatted_items)

        # Display asset classes
        canary_list = config_tickers.get('CANARY', [])
        aggressive_list = config_tickers.get('AGGRESSIVE', [])
        defensive_list = config_tickers.get('DEFENSIVE', [])
        
        st.markdown("**Canary Assets**")
        st.info(format_asset_list(canary_list, etf_df))
        
        st.markdown("**Aggressive Assets**")
        st.success(format_asset_list(aggressive_list, etf_df))
        
        st.markdown("**Defensive Assets**")
        st.warning(format_asset_list(defensive_list, etf_df))
        
        # ====================================================================
        # Signal Momentum Analysis
        # ====================================================================
        
        st.header("2. Signal Momentum")
        
        st.subheader("📊 Canary Momentum Trend vs. Benchmark Price")
        
        # Get necessary data
        prices = results.get('prices')
        config = results.get('config')
        
        if prices is None or config is None:
            st.warning("Required data (prices, config) not found in results.")
        else:
            # Calculate full momentum scores
            full_momentum_scores = calculate_full_momentum(prices, config)
        
            # Resample based on backtest type and rebalancing day
            backtest_type = config.get('backtest_type', 'Daily')
            rebalance_day = config.get('rebalance_day', 'End of Month')
        
            if backtest_type == 'Monthly':
                if rebalance_day == 'Start of Month':
                    display_momentum = full_momentum_scores.resample('MS').first()
                    display_prices = prices.resample('MS').first()
                else:  # End of Month
                    display_momentum = full_momentum_scores.resample('M').last()
                    display_prices = prices.resample('M').last()
            else:  # Daily
                display_momentum = full_momentum_scores
                display_prices = prices
        
            # Extract canary momentum and benchmark price
            canary_tickers = config['tickers']['CANARY']
            benchmark_ticker = config['benchmark']
        
            if canary_tickers and benchmark_ticker in display_prices.columns:
                canary_momentum = display_momentum[canary_tickers].mean(axis=1)
                benchmark_price = display_prices[benchmark_ticker]
        
                # Create dual-axis chart
                fig_mom, ax_mom = plt.subplots(figsize=(10, 5))
                ax_price = ax_mom.twinx()
        
                # Left axis: Canary momentum
                ax_mom.plot(
                    canary_momentum.index, 
                    canary_momentum,
                    label=f'Canary Momentum ({",".join(canary_tickers)})',
                    color='blue',
                    linewidth=1.0
                )
                ax_mom.set_ylabel('Canary Momentum Score', fontsize=12)
                ax_mom.tick_params(axis='y')
        
                # Right axis: Benchmark price
                ax_price.plot(
                    benchmark_price.index,
                    benchmark_price,
                    label=f'Benchmark Price ({benchmark_ticker})',
                    color='grey',
                    linewidth=1.0
                )
                ax_price.set_ylabel(f'{benchmark_ticker} Price', fontsize=12)
                ax_price.tick_params(axis='y')

                # Add shading for positive momentum periods
                is_positive = canary_momentum >= 0
                start_date = None
                
                for i in range(len(is_positive)):
                    if is_positive[i] and (i == 0 or not is_positive[i-1]):
                        start_date = canary_momentum.index[i]
                    elif not is_positive[i] and (i > 0 and is_positive[i-1]) and start_date:
                        end_date = canary_momentum.index[i]
                        ax_mom.axvspan(start_date, end_date, facecolor='lightgreen', alpha=0.3)
                        start_date = None
                
                if start_date:
                    ax_mom.axvspan(start_date, canary_momentum.index[-1], 
                                   facecolor='lightgreen', alpha=0.3)
        
                ax_mom.axhline(0, color='red', linestyle=':', linewidth=1.0)
                ax_mom.set_title('Canary Momentum vs. Benchmark Price', fontsize=16)
                ax_mom.set_xlabel('Date', fontsize=12)
                ax_mom.grid(True, which="both", ls="--", linewidth=0.5)
        
                lines, labels = ax_mom.get_legend_handles_labels()
                lines2, labels2 = ax_price.get_legend_handles_labels()
                ax_mom.legend(lines + lines2, labels + labels2, loc='upper left')
                
                st.pyplot(fig_mom)
            else:
                st.warning("Canary or benchmark asset data not found.")

        # Component Momentum Scores
        st.subheader("📊 Component Momentum Scores")

        momentum_scores = results.get('momentum_scores')
        config = results.get('config')

        if momentum_scores is not None and config is not None:
            # Remove duplicate tickers
            aggressive_tickers = config['tickers']['AGGRESSIVE']
            defensive_tickers = config['tickers']['DEFENSIVE']
            
            combined_assets = aggressive_tickers + defensive_tickers
            unique_assets = list(dict.fromkeys(combined_assets))
            
            # Filter to assets that exist in momentum scores
            assets_to_show = [t for t in unique_assets if t in momentum_scores.columns]
            
            if assets_to_show:
                scores_to_display = momentum_scores[assets_to_show]

                # Data table (last 12 months)
                with st.expander("View Detailed Momentum Scores (Last 12 Months)"):
                    end_date = scores_to_display.index.max()
                    start_date = end_date - pd.DateOffset(months=12)
                    recent_scores = scores_to_display[scores_to_display.index >= start_date]
                    sorted_recent_scores = recent_scores.sort_index(ascending=False)
                    
                    if not sorted_recent_scores.empty:
                        df_to_display = sorted_recent_scores.copy()
                        
                        # Replace ticker columns with full names if available
                        if etf_df is not None:
                            ticker_to_name_map = pd.Series(
                                etf_df.Name.values,
                                index=etf_df.Ticker
                            ).to_dict()
                            df_to_display.rename(columns=ticker_to_name_map, inplace=True)

                        st.dataframe(
                            df_to_display.style
                            .format("{:.3f}")
                            .background_gradient(cmap='viridis', axis=1)
                        )
                    else:
                        st.dataframe(sorted_recent_scores)

                # Interactive Plotly chart
                df_melted = scores_to_display.reset_index().rename(columns={'index': 'Date'})
                df_melted = df_melted.melt(
                    id_vars='Date',
                    var_name='Ticker',
                    value_name='Momentum Score'
                )

                # Merge with full names
                if etf_df is not None:
                    df_merged = pd.merge(
                        df_melted,
                        etf_df[['Ticker', 'Name']],
                        on='Ticker',
                        how='left'
                    )
                else:
                    df_merged = df_melted.copy()
                    df_merged['Name'] = df_merged['Ticker']

                # Create Plotly line chart
                fig_interactive = px.line(
                    df_merged,
                    x='Date',
                    y='Momentum Score',
                    color='Name',
                    title='Component Momentum Score Trends',
                    labels={
                        'Date': 'Date',
                        'Momentum Score': 'Momentum Score',
                        'Name': 'Asset Name'
                    },
                    hover_name='Name',
                    custom_data=['Ticker']
                )
                
                # Customize hover template
                fig_interactive.update_traces(
                    hovertemplate=(
                        "<b>%{hovertext}</b><br><br>" +
                        "Ticker: %{customdata[0]}<br>" +
                        "Momentum Score: %{y:.3f}<br>" +
                        "Date: %{x|%Y-%m-%d}" +
                        "<extra></extra>"
                    )
                )

                fig_interactive.add_hline(y=0, line_dash="dot", line_color="red")
                fig_interactive.update_layout(legend_title_text='Asset Name')
                
                st.plotly_chart(fig_interactive, use_container_width=True)
                
            else:
                st.info("No momentum data available for aggressive or defensive assets.")
        else:
            st.warning("Momentum score data not found in results file.")
            # ====================================================================
            # Mean Variance Optimization
            # ====================================================================
            
            st.subheader("📊 Mean Variance Optimization")
            
            # Generate mean variance optimization chart
            if prices is not None and not prices.empty:
                # Calculate returns
                returns_df = prices.pct_change().dropna()
                
                # Perform mean variance optimization
                mv_results = mean_variance_optimization(returns_df)
                
                # Create efficient frontier plot (simplified)
                fig_mv, ax_mv = plt.subplots(figsize=(10, 6))
                
                # Plot individual assets
                asset_returns = returns_df.mean() * 252  # Annualized
                asset_vols = returns_df.std() * np.sqrt(252)  # Annualized
                
                scatter = ax_mv.scatter(asset_vols, asset_returns, c=asset_returns/asset_vols, cmap='viridis')
                ax_mv.set_xlabel('Volatility (Annualized)')
                ax_mv.set_ylabel('Return (Annualized)')
                ax_mv.set_title('Mean-Variance Optimization - Efficient Frontier')
                
                # Add colorbar
                cbar = plt.colorbar(scatter, ax=ax_mv)
                cbar.set_label('Sharpe Ratio')
                
                # Add asset labels
                for i, asset in enumerate(returns_df.columns):
                    ax_mv.annotate(asset, (asset_vols.iloc[i], asset_returns.iloc[i]),
                                  xytext=(5, 5), textcoords='offset points', fontsize=8)
                
                st.pyplot(fig_mv)
            else:
                st.warning("Price data not available for mean variance optimization.")
            
            # ====================================================================
            # Portfolio Weight Distribution Histogram
            # ====================================================================
            
            st.subheader("📊 Portfolio Weight Distribution")
            
            # Generate portfolio weight distribution histogram
            if target_weights is not None and not target_weights.empty:
                # Flatten all weights and remove zeros
                all_weights = target_weights.values.flatten()
                non_zero_weights = all_weights[all_weights > 0]
                
                if len(non_zero_weights) > 0:
                    fig_hist, ax_hist = plt.subplots(figsize=(10, 6))
                    ax_hist.hist(non_zero_weights, bins=30, edgecolor='black', alpha=0.7)
                    ax_hist.set_xlabel('Portfolio Weight')
                    ax_hist.set_ylabel('Frequency')
                    ax_hist.set_title('Distribution of Portfolio Weights Across Rebalancing Periods')
                    ax_hist.grid(True, alpha=0.3)
                    st.pyplot(fig_hist)
                    
                    # Show statistics
                    st.markdown(f"""
                    **Weight Statistics:**
                    - Mean: {np.mean(non_zero_weights):.2%}
                    - Median: {np.median(non_zero_weights):.2%}
                    - Std Dev: {np.std(non_zero_weights):.2%}
                    - Min: {np.min(non_zero_weights):.2%}
                    - Max: {np.max(non_zero_weights):.2%}
                    """)
                else:
                    st.info("No portfolio weights available for distribution analysis.")
            else:
                st.warning("Target weights not available for distribution analysis.")
    
        # ====================================================================
        # Backtest Results
        # ====================================================================
        
        st.header("3. Backtest Results")
        
        # Info about DCA interpretation
        if config['monthly_contribution'] > 0:
            with st.expander("💡 How to interpret DCA results? (Click to view)"):
                st.markdown("""
                | Metric | Changed? | Reason |
                | :--- | :--- | :--- |
                | **Final Assets, Cumulative/Drawdown Charts** | **Changed** | Reflects both gains and **additional principal** (actual account balance) |
                | **CAGR, MDD, Annual/Monthly Returns** | **Unchanged** | Pure strategy performance excluding additional principal effect |
                """)
        
        # Performance Summary
        st.subheader("📈 Performance Summary")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("##### **Strategy**")

            # Analysis period
            start_date_str = results['prices'].index[0].strftime('%Y-%m-%d')
            end_date_str = results['prices'].index[-1].strftime('%Y-%m-%d')
            st.metric(
                "Analysis Period",
                f"{start_date_str} ~ {end_date_str}",
                help="Actual analysis period where data exists."
            )
        
            # Engine settings summary
            engine_settings_str = (
                f"{config['backtest_type']} | "
                f"{config['rebalance_freq']} Rebalancing ({config['rebalance_day']}) | "
                f"Transaction Cost: {config['transaction_cost']:.2%} | "
                f"Risk-Free: {config['risk_free_rate']:.2%}"
            )
            st.markdown(
                f"<p style='font-size: 0.85em; color: #555; margin-top: -10px;'>"
                f"{engine_settings_str}</p>",
                unsafe_allow_html=True
            )

            # Calculate profit percentage
            total_profit = metrics['total_profit']
            total_contribution = metrics['total_contribution']
            profit_percentage = (
                (total_profit / total_contribution) 
                if total_contribution != 0 else 0
            )
            profit_delta = (
                f"P&L: {currency_symbol}{total_profit:,.0f} ({profit_percentage:.2%})"
            )
            
            st.metric(
                "Final Assets",
                f"{currency_symbol}{metrics['final_assets']:,.0f}",
                profit_delta
            )
            st.metric(
                "Total Investment Principal",
                f"{currency_symbol}{metrics['total_contribution']:,.0f}"
            )
            
            # Investment breakdown
            if config['monthly_contribution'] > 0:
                num_contributions = (
                    len(target_weights.index) - 1 
                    if len(target_weights.index) > 0 else 0
                )
                breakdown_str = (
                    f"(Initial: {currency_symbol}{config['initial_capital']:,.0f} + "
                    f"Additional: {currency_symbol}{config['monthly_contribution']:,.0f} "
                    f"x {num_contributions} times)"
                )
                st.markdown(
                    f"<p style='font-size: 0.8em; color: #555; margin-top: -10px;'>"
                    f"{breakdown_str}</p>",
                    unsafe_allow_html=True
                )
            
            st.metric(
                "CAGR (Compound Annual Growth Rate)",
                f"{metrics['cagr']:.2%}",
                help="Annualized compound return excluding cash flows (additional deposits)."
            )
            
            mdd_help = (
                f"Period: {metrics['mdd_start'].strftime('%Y-%m-%d')} ~ "
                f"{metrics['mdd_end'].strftime('%Y-%m-%d')}"
            )
            st.metric(
                "MDD (Maximum Drawdown)",
                f"{metrics['mdd']:.2%}",
                help=mdd_help
            )
            
            volatility_help = (
                "Measure of return fluctuation; higher values indicate greater price risk. "
                "Calculated as annualized standard deviation of returns."
            )
            sharpe_help = (
                "Excess return over risk-free rate divided by volatility. "
                "Higher values indicate better risk-adjusted returns."
            )
            
            st.metric(
                "Volatility",
                f"{metrics['volatility']:.2%}",
                help=volatility_help
            )
            st.metric(
                "Sharpe Ratio",
                f"{metrics['sharpe_ratio']:.2f}",
                help=sharpe_help
            )
            st.metric(
                "Win Rate",
                f"{metrics['win_rate']:.2%}",
                help="Percentage of periods (daily/monthly) with positive returns."
            )
        
        with col2:
            st.markdown(f"##### **Benchmark ({config['benchmark']})")
        
            # Analysis period (benchmark)
            start_date_str = results['prices'].index[0].strftime('%Y-%m-%d')
            end_date_str = results['prices'].index[-1].strftime('%Y-%m-%d')
            st.metric(
                "Analysis Period",
                f"{start_date_str} ~ {end_date_str}"
            )
            
            # Transparent placeholder for alignment
            st.markdown(
                f"<p style='font-size: 0.85em; color: transparent; margin-top: -10px;'>"
                f"&nbsp;</p>",
                unsafe_allow_html=True
            )
            
            # Benchmark profit percentage
            bm_total_profit = metrics['bm_total_profit']
            bm_total_contribution = metrics['bm_total_contribution']
            bm_profit_percentage = (
                (bm_total_profit / bm_total_contribution) 
                if bm_total_contribution != 0 else 0
            )
            bm_profit_delta = (
                f"P&L: {currency_symbol}{bm_total_profit:,.0f} "
                f"({bm_profit_percentage:.2%})"
            )
        
            st.metric(
                "Final Assets",
                f"{currency_symbol}{metrics['bm_final_assets']:,.0f}",
                bm_profit_delta
            )
            st.metric(
                "Total Investment Principal",
                f"{currency_symbol}{metrics['bm_total_contribution']:,.0f}"
            )
        
            # Investment breakdown (benchmark)
            if config['monthly_contribution'] > 0:
                num_contributions = (
                    len(target_weights.index) - 1 
                    if len(target_weights.index) > 0 else 0
                )
                breakdown_str = (
                    f"(Initial: {currency_symbol}{config['initial_capital']:,.0f} + "
                    f"Additional: {currency_symbol}{config['monthly_contribution']:,.0f} "
                    f"x {num_contributions} times)"
                )
                st.markdown(
                    f"<p style='font-size: 0.8em; color: #555; margin-top: -10px;'>"
                    f"{breakdown_str}</p>",
                    unsafe_allow_html=True
                )
        
            st.metric(
                "CAGR (Compound Annual Growth Rate)",
                f"{metrics['bm_cagr']:.2%}"
            )
        
            bm_mdd_help = (
                f"{metrics['bm_mdd_start'].strftime('%Y-%m-%d')} ~ "
                f"{metrics['bm_mdd_end'].strftime('%Y-%m-%d')}"
            )
            st.metric(
                "MDD (Maximum Drawdown)",
                f"{metrics['bm_mdd']:.2%}",
                help=bm_mdd_help
            )
        
            st.metric("Volatility", f"{metrics['bm_volatility']:.2%}")
            st.metric("Sharpe Ratio", f"{metrics['bm_sharpe_ratio']:.2f}")
            st.metric("Win Rate", f"{metrics['bm_win_rate']:.2%}")
        
        # ====================================================================
        # Cumulative Returns Chart
        # ====================================================================
        
        st.subheader("📊 Cumulative Returns Chart")
        
        fig, ax = plt.subplots(figsize=(10, 5))
        
        # Add background shading for aggressive/defensive periods
        if not investment_mode.empty:
            mode_changes = investment_mode.loc[
                investment_mode.shift(1) != investment_mode
            ].index.tolist()
            
            if investment_mode.index[0] not in mode_changes:
                mode_changes.insert(0, investment_mode.index[0])
                
            for i in range(len(mode_changes)):
                start_interval = mode_changes[i]
                end_interval = (
                    mode_changes[i+1] 
                    if i+1 < len(mode_changes) 
                    else cumulative_returns.index[-1]
                )
                mode = investment_mode.loc[start_interval]
                color = 'lightgreen' if mode == 'Aggressive' else 'lightyellow'
                ax.axvspan(start_interval, end_interval, facecolor=color, alpha=0.3)
        
        # Plot lines
        line1, = ax.plot(
            cumulative_returns.index,
            cumulative_returns,
            label='Strategy',
            color='royalblue',
            linewidth=1.0
        )
        line2, = ax.plot(
            benchmark_cumulative.index,
            benchmark_cumulative,
            label='Benchmark',
            color='grey',
            linewidth=1.0
        )
        
        # Legend
        legend_handles = [
            line1,
            line2,
            Patch(facecolor='lightgreen', label='Aggressive'),
            Patch(facecolor='lightyellow', label='Defensive')
        ]
        
        ax.set_title('Cumulative Value Over Time', fontsize=16)
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Portfolio Value', fontsize=12)
        
        # Format y-axis with currency
        formatter = mtick.FuncFormatter(
            lambda y, _: format_large_number(y, symbol=currency_symbol)
        )
        ax.yaxis.set_major_formatter(formatter)
        
        ax.legend(handles=legend_handles, loc='upper left', fontsize=10)
        ax.grid(True, which="both", ls="--", linewidth=0.5)
        
        st.pyplot(fig)
        
        st.markdown("---")
        
        # ====================================================================
        # Detailed Analysis
        # ====================================================================
        
        st.header("🔬 Detailed Analysis")
        
        # Annual Returns
        st.subheader("📅 Annual Returns")
        
        col1_annual, col2_annual = st.columns([1, 2])
        
        returns_freq = config['backtest_type'].split(' ')[0]
        
        # Convert to monthly if using daily data
        if returns_freq == 'Daily':
            monthly_pf_returns_for_annual = portfolio_returns.resample('M').apply(
                lambda x: (1 + x).prod() - 1
            )
            monthly_bm_returns_for_annual = benchmark_returns.resample('M').apply(
                lambda x: (1 + x).prod() - 1
            )
        else:
            monthly_pf_returns_for_annual = portfolio_returns
            monthly_bm_returns_for_annual = benchmark_returns
        
        # Calculate annual returns
        annual_returns = monthly_pf_returns_for_annual.resample('A').apply(
            lambda x: (1 + x).prod() - 1
        ).to_frame(name="Strategy")
        
        bm_annual_returns = monthly_bm_returns_for_annual.resample('A').apply(
            lambda x: (1 + x).prod() - 1
        ).to_frame(name="Benchmark")
        
        annual_df = pd.concat([annual_returns, bm_annual_returns], axis=1)
        annual_df.index = annual_df.index.year
        annual_df.index = annual_df.index.astype(str)
        annual_df.index.name = "Date"
        
        with col1_annual:
            st.dataframe(annual_df.style.format("{:.2%}"))
            
        with col2_annual:
            fig2, ax2 = plt.subplots(figsize=(10, 5))
            annual_df.plot(kind='bar', ax=ax2, color=['royalblue', 'grey'])
            ax2.set_title('Annual Returns', fontsize=16)
            ax2.set_xlabel('Year', fontsize=12)
            ax2.set_ylabel('Return', fontsize=12)
            ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
            ax2.tick_params(axis='x', rotation=45)
            ax2.grid(axis='y', linestyle='--', linewidth=0.5)
            st.pyplot(fig2)
        
        # Drawdown Chart
        st.subheader("📉 Drawdown Trend")
        
        strategy_dd = (strategy_growth / strategy_growth.cummax() - 1)
        benchmark_dd = (benchmark_growth / benchmark_growth.cummax() - 1)
        
        fig3, ax3 = plt.subplots(figsize=(10, 5))
        ax3.plot(
            strategy_dd.index,
            strategy_dd,
            label='Strategy Drawdown',
            color='royalblue',
            linewidth=1.0
        )
        ax3.plot(
            benchmark_dd.index,
            benchmark_dd,
            label='Benchmark Drawdown',
            color='grey',
            linewidth=1.0
        )
        ax3.fill_between(strategy_dd.index, strategy_dd, 0, color='royalblue', alpha=0.1)
        ax3.set_title('Drawdown Over Time', fontsize=16)
        ax3.set_xlabel('Date', fontsize=12)
        ax3.set_ylabel('Drawdown', fontsize=12)
        ax3.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
        ax3.legend(loc='lower right', fontsize=10)
        ax3.grid(True, which="both", ls="--", linewidth=0.5)
        st.pyplot(fig3)
        
        # Monthly Returns Heatmap
        st.subheader("🗓️ Monthly Returns Heatmap")
        
        if not monthly_pf_returns_for_annual.empty:
            heatmap_df = monthly_pf_returns_for_annual.to_frame(name='Return').copy()
            heatmap_df['Year'] = heatmap_df.index.year
            heatmap_df['Month'] = heatmap_df.index.month
            heatmap_pivot = heatmap_df.pivot_table(
                index='Year',
                columns='Month',
                values='Return',
                aggfunc='sum'
            )
            heatmap_pivot.columns = [
                'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'
            ]
            monthly_avg = heatmap_pivot.mean()
            heatmap_pivot.loc['Average'] = monthly_avg
            
            st.dataframe(
                heatmap_pivot.style
                .format("{:.2%}", na_rep="")
                .background_gradient(cmap='RdYlGn', axis=None)
            )
        
        # Asset Contribution Analysis
        st.subheader("💎 Individual Asset Contribution Analysis")
        
        with st.spinner('Calculating individual asset contributions...'):
            target_weights = results.get('target_weights')
            prices = results.get('prices')
            config = results.get('config')
            
            contribution_data = []
            
            # Calculate periodic returns
            rebal_dates = target_weights.index
            periodic_prices = prices.loc[rebal_dates]
            periodic_returns = periodic_prices.pct_change()
        
            # Get all unique assets
            aggressive_tickers = config['tickers']['AGGRESSIVE']
            defensive_tickers = config['tickers']['DEFENSIVE']
            all_assets = list(dict.fromkeys(aggressive_tickers + defensive_tickers))
        
            # Calculate contribution for each asset
            for asset in all_assets:
                if asset in target_weights.columns:
                    holding_periods = target_weights.index[target_weights[asset] > 0]
                    
                    months_held = len(holding_periods)
                    if months_held == 0:
                        continue
        
                    returns_when_held = periodic_returns.loc[holding_periods, asset].dropna()
                    
                    avg_return = returns_when_held.mean()
                    win_rate = (
                        (returns_when_held > 0).sum() / len(returns_when_held) 
                        if not returns_when_held.empty else 0
                    )
        
                    # Get full name
                    full_name = asset
                    if etf_df is not None:
                        match = etf_df[etf_df['Ticker'] == asset]
                        if not match.empty:
                            full_name = match.iloc[0]['Name']
                    
                    display_name = (
                        f"{asset} - {full_name}" 
                        if asset != full_name 
                        else asset
                    )
        
                    contribution_data.append({
                        "Asset": display_name,
                        "Total Holdings": f"{months_held} times",
                        "Avg Return When Held": avg_return,
                        "Win Rate When Held": win_rate
                    })
        
            # Display results
            if contribution_data:
                contribution_df = pd.DataFrame(contribution_data).set_index("Asset")
                st.dataframe(
                    contribution_df.style.format({
                        "Avg Return When Held": "{:,.2%}",
                        "Win Rate When Held": "{:,.2%}"
                    })
                )
            else:
                st.info("No asset contribution data to analyze.")
        
        # Rebalancing History
        with st.expander("⚖️ View Monthly Rebalancing History (Last 12 Months)"):
            recent_weights = target_weights[
                target_weights.index > (target_weights.index.max() - pd.DateOffset(months=12))
            ]
            
            for date, weights in reversed(list(recent_weights.iterrows())):
                holdings = weights[weights > 0]
                
                # Display for next month (after decision date)
                display_month_str = (date + pd.DateOffset(months=1)).strftime('%Y-%m')
    
                if not holdings.empty:
                    holding_list = []
                    for ticker, weight in holdings.items():
                        full_name = ticker
                        if etf_df is not None:
                            match = etf_df[etf_df['Ticker'] == ticker]
                            if not match.empty:
                                full_name = match.iloc[0]['Name']
                        holding_list.append(f"{full_name} ({weight:.0%})")
                    holding_str = ", ".join(holding_list)
                    st.text(f"{display_month_str}: {holding_str}")
                else:
                    st.text(f"{display_month_str}: Cash (100%)")
        
        # ====================================================================
        # Save and Export Results
        # ====================================================================
        
        st.markdown("---")
        st.subheader("💾 Save and Export Results")
        
        if 'results' in st.session_state and st.session_state['results']:
            col1, col2 = st.columns(2)
        
            with col1:
                st.markdown("##### 1. Temporary Save to Session")
            
                default_name = st.session_state['results'].get('name', "My Momentum Strategy")
                if 'backtest_save_name' not in st.session_state:
                    st.session_state.backtest_save_name = default_name
            
                st.text_input(
                    "Name to save in session:",
                    key='backtest_save_name'
                )
                
                if st.button("Save to Session"):
                    backtest_name_to_save = st.session_state.backtest_save_name
                
                    # Create deep copy using pickle
                    copied_results = pickle.loads(pickle.dumps(st.session_state['results']))
                
                    new_result = {
                        'name': backtest_name_to_save,
                        'data': copied_results
                    }
                    st.session_state.saved_results.append(new_result)
                    
                    st.toast(
                        f"'{backtest_name_to_save}' saved to session!",
                        icon="💾"
                    )
        
            with col2:
                st.markdown("##### 2. Permanent Save to File")
                st.write(" ")
                st.write(" ")
                
                result_binary = pickle.dumps(st.session_state['results'])
                file_name_suggestion = st.session_state.get(
                    'backtest_save_name',
                    default_name
                )
        
                st.download_button(
                    label="Download as File",
                    data=result_binary,
                    file_name=f"{file_name_suggestion}.pkl",
                    mime="application/octet-stream",
                    help="Save current backtest results to your computer as a .pkl file."
                )
        
# ============================================================================
# TAB 2: SAVED RESULTS COMPARISON
# ============================================================================

with tab2:
    st.header("📊 Session Results and Uploaded File Comparison")
    st.divider()

    # File upload section
    st.subheader("Load Results from Files")
    uploaded_files = st.file_uploader(
        "Upload saved .pkl files here.",
        type=['pkl'],
        accept_multiple_files=True,
        key="uploader_tab2"
    )
    
    if uploaded_files:
        if 'loaded_files' not in st.session_state:
            st.session_state.loaded_files = set()
            
        for uploaded_file in uploaded_files:
            if uploaded_file.name not in st.session_state.loaded_files:
                try:
                    loaded_data = pickle.load(uploaded_file)
                    new_result = {
                        'name': uploaded_file.name.replace('.pkl', ''),
                        'data': loaded_data
                    }
                    st.session_state.saved_results.append(new_result)
                    st.session_state.loaded_files.add(uploaded_file.name)
                    st.toast(f"'{uploaded_file.name}' added to session!")
                except Exception as e:
                    st.error(f"Error processing '{uploaded_file.name}': {e}")
                    
    st.divider()

    # Comparison analysis
    if 'show_comparison' not in st.session_state:
        st.session_state.show_comparison = False
    if 'last_selected' not in st.session_state:
        st.session_state.last_selected = None

    saved_results_list = st.session_state.saved_results
    
    if not saved_results_list:
        st.info("No results saved in current session.")
    else:
        result_names = [result['name'] for result in saved_results_list]
        
        selected_names = st.multiselect(
            "Select items from saved results to compare:",
            options=result_names
        )

        # Reset comparison view if selection changed
        if selected_names != st.session_state.last_selected:
            st.session_state.show_comparison = False
            st.session_state.last_selected = selected_names

        # Comparison button
        if st.button("🚀 Run Comparison Analysis"):
            if selected_names:
                st.session_state.show_comparison = True
                st.rerun()
            else:
                st.warning("Please select items to compare first.")

        # Display comparison results
        if st.session_state.show_comparison and selected_names:
            selected_results_structured = [
                result for result in saved_results_list 
                if result['name'] in selected_names
            ]
            
            st.divider()
            st.subheader("📈 Performance Summary Comparison")
            
            # Build comparison table
            comparison_data = []
            
            for result_item in selected_results_structured:
                result_name = result_item['name']
                result_data = result_item['data']
                metrics = result_data.get('metrics', {})
                currency = result_data.get('currency_symbol', '$')
                
                total_profit = metrics.get('total_profit', 0)
                total_contribution = metrics.get('total_contribution', 1)
                final_return_rate = (
                    (total_profit / total_contribution) 
                    if total_contribution != 0 else 0
                )
                
                comparison_data.append({
                    "Name": result_name,
                    "Final Assets": f"{currency}{metrics.get('final_assets', 0):,.0f}",
                    "CAGR": metrics.get('cagr', 0),
                    "MDD": metrics.get('mdd', 0),
                    "Volatility": metrics.get('volatility', 0),
                    "Sharpe Ratio": metrics.get('sharpe_ratio', 0),
                    "Total Principal": f"{currency}{total_contribution:,.0f}",
                    "Total P&L": f"{currency}{total_profit:,.0f}",
                    "Final Return": final_return_rate
                })
            
            if comparison_data:
                comp_df = pd.DataFrame(comparison_data).set_index("Name")
                st.dataframe(
                    comp_df.style.format({
                        "CAGR": "{:.2%}",
                        "MDD": "{:.2%}",
                        "Volatility": "{:.2%}",
                        "Sharpe Ratio": "{:.2f}",
                        "Final Return": "{:.2%}"
                    })
                )
        
            st.divider()
            st.subheader("📊 Cumulative Return Comparison Chart")
            
            fig1, ax1 = plt.subplots(figsize=(10, 5))

            for result_item in selected_results_structured:
                result_name = result_item['name']
                result_data = result_item['data']
                
                timeseries = result_data.get('timeseries', {})
                config = result_data.get('config', {})
                portfolio_value = timeseries.get('portfolio_value')
                
                if portfolio_value is not None and not portfolio_value.empty:
                    # Calculate cumulative return percentage with DCA
                    initial_capital = config.get('initial_capital', 0)
                    monthly_contribution = config.get('monthly_contribution', 0)
                    target_weights = result_data.get('target_weights', pd.DataFrame())
                    contribution_dates = target_weights.index

                    monthly_adds = pd.Series(monthly_contribution, index=contribution_dates)
                    monthly_adds = monthly_adds.reindex(portfolio_value.index).fillna(0)
                    
                    if not monthly_adds.empty:
                        monthly_adds.iloc[0] = initial_capital + monthly_adds.iloc[0]
                    
                    cumulative_contributions = monthly_adds.cumsum()

                    # Return % = (Current Assets - Cumulative Principal) / Cumulative Principal
                    cumulative_return_pct = (
                        (portfolio_value - cumulative_contributions) / 
                        cumulative_contributions.replace(0, np.nan)
                    ) * 100
                    
                    ax1.plot(cumulative_return_pct, label=result_name, linewidth=1.0)

            ax1.set_title('Cumulative Return Comparison', fontsize=16)
            ax1.set_xlabel('Date')
            ax1.set_ylabel('Cumulative Return (%)')
            ax1.yaxis.set_major_formatter(mtick.FuncFormatter(lambda y, _: f'{y:,.0f}%'))
            ax1.legend(loc='upper left')
            ax1.grid(True, which="both", ls="--", linewidth=0.5)
            st.pyplot(fig1)
        
            st.divider()
            st.subheader("📉 Drawdown Comparison Chart")
            
            fig2, ax2 = plt.subplots(figsize=(10, 5))

            for result_item in selected_results_structured:
                result_name = result_item['name']
                result_data = result_item['data']

                timeseries = result_data.get('timeseries', {})
                dd_series = timeseries.get('strategy_drawdown')

                if dd_series is not None:
                    ax2.plot(dd_series, label=result_name, linewidth=1.0)
                    ax2.fill_between(dd_series.index, dd_series, 0, alpha=0.1)

            ax2.set_title('Drawdown Comparison', fontsize=16)
            ax2.set_xlabel('Date')
            ax2.set_ylabel('Drawdown')
            ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1.0))
            ax2.legend(loc='lower left')
            ax2.grid(True, which="both", ls="--", linewidth=0.5)
            st.pyplot(fig2)
        
# ============================================================================
# SECTION 19: PAGE NAVIGATION BUTTONS
# ============================================================================

# Scroll buttons have been removed

# ============================================================================
# SECTION 20: WATERMARK
# ============================================================================

st.markdown(
    """
    <style>
    .watermark {
        position: fixed;
        top: 60px;
        right: 35px;
        opacity: 0.5;
        font-size: 12px;
        color: gray;
        z-index: 99;
        pointer-events: none;
    }
    </style>
    <div class="watermark">Paras Parkash | GitHub: parasxparkash</div>
    """,
    unsafe_allow_html=True
)

# ============================================================================
# END OF NOTEBOOK
# ============================================================================
