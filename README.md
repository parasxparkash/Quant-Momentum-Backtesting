# Quantitative Momentum Backtester (QMB) v1.2

A comprehensive Streamlit web application for backtesting momentum-based investment strategies with support for aggressive/defensive asset allocation and canary assets.

## 🌟 Features

- **Dual Market Support**: Compatible with NASDAQ and Nifty 50 stock universes
- **Momentum Strategies**: Multiple momentum calculation methods (13612U, Average Momentum, Relative Momentum)
- **Risk Management**: Canary assets and hybrid protection strategies
- **Portfolio Construction**: Equal weight, market cap, risk parity, and mean-variance optimization
- **Comprehensive Analysis**: Performance metrics, drawdown charts, asset contribution analysis
- **Testing Framework**: Built-in unit and integration testing capabilities
- **Results Comparison**: Side-by-side comparison of multiple backtest results

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Required packages listed in `requirements.txt`

### Local Installation

1. Clone or download this repository
2. Navigate to the project directory
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the application:
   ```bash
   streamlit run quant.py
   ```

## 📦 Deploy to Streamlit Community Cloud

### Step 1: Prepare Your Repository

1. **Create a GitHub repository** and push your code:
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/yourusername/your-repo-name.git
   git push -u origin main
   ```

2. **Required files** for Streamlit Cloud:
   - `quant.py` - Main application file
   - `requirements.txt` - Python dependencies
   - `.streamlit/config.toml` - Streamlit configuration
   - `NASDAQ_Stocks.csv` - NASDAQ stock list
   - `Nifty50_Stocks.csv` - Nifty 50 stock list
   - `README.md` - This file

### Step 2: Deploy to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with your GitHub account
3. Click "New app" button
4. Select your repository, branch, and main file path (`quant.py`)
5. Click "Deploy!" button

### Step 3: Configuration (Important!)

Since this app has custom data files, you need to ensure they are properly committed to your repository. The app will load the CSV files from the same directory as the script.

## 📊 Usage Guide

### Basic Setup

1. **Select Stock List**: Choose between NASDAQ or Nifty 50 stocks
2. **Configure Basic Settings**:
   - Set backtest date range
   - Define initial capital and monthly contributions
   - Select appropriate benchmark

### Strategy Configuration

3. **Engine Settings**:
   - Choose data frequency (Daily/Monthly)
   - Set rebalancing frequency and reference day
   - Configure transaction costs and risk-free rate

4. **Asset Class Settings**:
   - Select canary assets (risk-on/risk-off signals)
   - Choose aggressive assets (high-risk/high-reward)
   - Select defensive assets (low-risk assets)

5. **Signal Settings**:
   - Choose momentum calculation type
   - Configure momentum periods

6. **Portfolio Construction**:
   - Set allocation strategy
   - Configure minimum asset allocation
   - Choose weighting scheme

### Running Backtests

7. Click "Run Backtest" button
8. Review comprehensive performance metrics and charts
9. Save and export results for further analysis

## 🧪 Testing Framework

The app includes built-in testing capabilities:

- **Unit Tests**: Individual function verification
- **Integration Tests**: Complete workflow validation
- **Data Pipeline Tests**: End-to-end data flow validation

Access testing features in the sidebar "🧪 Testing Facility" section.

## 🔧 Architecture

- **Data Layer**: Yahoo Finance integration with caching
- **Signal Processing**: Multiple momentum calculation methods
- **Portfolio Engine**: Sophisticated construction algorithms
- **Analysis Engine**: Comprehensive performance metrics
- **UI Layer**: Streamlit web interface

## 📋 Dependencies

- `streamlit`: Web application framework
- `yfinance`: Financial data download
- `pandas`: Data manipulation
- `numpy`: Numerical computations
- `matplotlib`: Graph generation
- `plotly`: Interactive visualizations

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests to ensure functionality
5. Submit a pull request

## ⚠️ Disclaimer

This tool is for educational and research purposes only. Past performance does not guarantee future results. Always conduct thorough due diligence before making investment decisions.

## 📧 Contact

For questions or issues, please create an issue in the GitHub repository.

---

**Author**: Paras Parkash  
**Version**: 1.2  
**License**: MIT
