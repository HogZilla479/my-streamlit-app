import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
import json
from datetime import datetime

st.set_page_config(page_title='Stock Portfolio Puppy 🐶💰', layout='wide')

@st.cache_data(ttl=300)  # Refresh prices every 5min
def get_price(symbol):
    try:
        return yf.Ticker(symbol).history(period='1d')['Close'].iloc[-1]
    except:
        return 0.0

def load_portfolio():
    if 'portfolio_data' not in st.session_state:
        st.session_state.portfolio_data = pd.DataFrame({
            'symbol': ['RKLB', 'TSLA'],
            'shares': [200, 60],
            'avg_cost': [6.0, 220.0],
            'portfolio': ['Personal', 'Personal'],
            'notes': ['Rocket Lab', 'Tesla']
        })
    return st.session_state.portfolio_data

def save_portfolio(df):
    st.session_state.portfolio_data = df

st.title('🐕 Stock Portfolio Tracker')
st.markdown('Add stocks from all portfolios. Live prices, P&L, filters. Woof!')

# Sidebar
st.sidebar.header('Filters & Add')
portfolio_filter = st.sidebar.multiselect('Portfolios', options=[], default=[])
symbol_filter = st.sidebar.text_input('Symbol filter')

if st.sidebar.button('Add Stock'):
    with st.sidebar:
        col1, col2 = st.columns(2)
        symbol = col1.text_input('Symbol')
        shares = col2.number_input('Shares', 0.0)
        avg_cost = col1.number_input('Avg Cost', 0.0)
        port_name = col2.text_input('Portfolio')
        notes = st.text_input('Notes')
        if st.button('Save Stock') and symbol:
            new_row = pd.DataFrame({
                'symbol': [symbol.upper()],
                'shares': [shares],
                'avg_cost': [avg_cost],
                'portfolio': [port_name],
                'notes': [notes]
            })
            df = load_portfolio()
            df = pd.concat([df, new_row], ignore_index=True)
            save_portfolio(df)
            st.rerun()

df = load_portfolio()
if not df.empty:
    portfolios = sorted(df['portfolio'].unique())
    portfolio_filter = st.sidebar.multiselect('Portfolios', portfolios, default=portfolios)

    df['current_price'] = df['symbol'].apply(get_price)
    df['cost_basis'] = df['shares'] * df['avg_cost']
    df['current_value'] = df['shares'] * df['current_price']
    df['pnl'] = df['current_value'] - df['cost_basis']
    df['pnl_pct'] = (df['pnl'] / df['cost_basis'] * 100).fillna(0)
    df['value'] = df['current_value']

    # Filters
    filtered_df = df.copy()
    if portfolio_filter:
        filtered_df = filtered_df[filtered_df['portfolio'].isin(portfolio_filter)]
    if symbol_filter:
        filtered_df = filtered_df[filtered_df['symbol'].str.contains(symbol_filter.upper(), na=False)]

    col1, col2, col3 = st.columns(3)
    total_value = filtered_df['value'].sum()
    total_pnl = filtered_df['pnl'].sum()
    pnl_pct = (total_pnl / filtered_df['cost_basis'].sum() * 100) if filtered_df['cost_basis'].sum() > 0 else 0
    col1.metric('Total Value', f'${total_value:,.0f}')
    col2.metric('P&L', f'${total_pnl:,.0f}', delta=f'{pnl_pct:.1f}%')
    col3.metric('# Holdings', len(filtered_df))

    # Table
    st.subheader('Holdings')
    st.dataframe(filtered_df[['symbol', 'shares', 'avg_cost', 'current_price', 'pnl', 'pnl_pct', 'portfolio']].round(2).style.format({
        'current_price': '${:.2f}',
        'avg_cost': '${:.2f}',
        'pnl': '${:.2f}',
        'pnl_pct': '{:.1f}%'
    }))

    # Charts
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader('Portfolio Allocation')
        alloc = filtered_df.groupby('portfolio')['value'].sum().reset_index()
        fig_pie = px.pie(alloc, values='value', names='portfolio', title='By Portfolio')
        st.plotly_chart(fig_pie)

    with col_b:
        st.subheader('Top Gainers/Losers')
        top_gainers = filtered_df.nlargest(5, 'pnl_pct')[['symbol', 'pnl_pct', 'portfolio']]
        fig_bar = px.bar(top_gainers, x='symbol', y='pnl_pct', color='pnl_pct', title='Top Gainers')
        st.plotly_chart(fig_bar)

else:
    st.info('👆 Add your first stock in sidebar! Example: AAPL, 100 shares, $150 avg, "Roth IRA"')

st.caption("Sonny's Stock Puppy | Live yfinance | Reload for updates")