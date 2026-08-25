import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os
import hashlib
from google import genai
from functools import reduce

# Page configuration
st.set_page_config(page_title="Alethelyte", page_icon="📊", layout="wide")

st.title("📊 Alethelyte")
st.write("Upload and analyze data using natural language queries and dynamic visualizations.")

# --- Hide Streamlit Default UI Elements ---
st.markdown("""
<style>
div[data-testid="InputInstructions"] { display: none !important; }
</style>
""", unsafe_allow_html=True)

# --- Database for Users ---
def init_db():
    conn = sqlite3.connect("users.db")
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users_v2 (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE,
                    password TEXT,
                    name TEXT,
                    age INTEGER,
                    tier TEXT,
                    tokens_remaining INTEGER,
                    custom_api_key TEXT
                )''')
    c.execute('''CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_email TEXT,
                    plan_name TEXT,
                    amount_inr INTEGER,
                    status TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )''')
    conn.commit()
    conn.close()

def hash_pwd(pwd):
    return hashlib.sha256(pwd.encode()).hexdigest()

init_db()

# --- Auth Guard ---
if "logged_in_email" not in st.session_state:
    st.session_state.logged_in_email = None

if "checkout_intent" not in st.session_state:
    st.session_state.checkout_intent = None

if st.session_state.logged_in_email is None:
    st.subheader("Login / Register")
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        log_email = st.text_input("Email", key="log_email")
        log_pwd = st.text_input("Password", type="password", key="log_pwd")
        if st.button("Login"):
            conn = sqlite3.connect("users.db")
            c = conn.cursor()
            c.execute("SELECT password FROM users_v2 WHERE email=?", (log_email,))
            row = c.fetchone()
            conn.close()
            if row and row[0] == hash_pwd(log_pwd):
                st.session_state.logged_in_email = log_email
                st.rerun()
            else:
                st.error("Invalid credentials.")
                
    with tab2:
        reg_email = st.text_input("Email", key="reg_email")
        reg_pwd = st.text_input("Password", type="password", key="reg_pwd")
        reg_name = st.text_input("Full Name", key="reg_name")
        reg_age = st.number_input("Age", min_value=1, max_value=120, value=25, key="reg_age")
        if st.button("Register"):
            conn = sqlite3.connect("users.db")
            c = conn.cursor()
            try:
                # 1000 free tokens initially
                c.execute("INSERT INTO users_v2 (email, password, name, age, tier, tokens_remaining, custom_api_key) VALUES (?, ?, ?, ?, 'Free', 1000, '')", 
                          (reg_email, hash_pwd(reg_pwd), reg_name, reg_age))
                conn.commit()
                st.success("Registered successfully! You can now log in.")
            except sqlite3.IntegrityError:
                st.error("Email already exists.")
            finally:
                conn.close()
    st.stop()

# --- Fetch Logged In User Data ---
conn = sqlite3.connect("users.db")
c = conn.cursor()
c.execute("SELECT id, name, age, tier, tokens_remaining, custom_api_key FROM users_v2 WHERE email=?", (st.session_state.logged_in_email,))
user_info = c.fetchone()
conn.close()

if not user_info:
    st.session_state.logged_in_email = None
    st.rerun()

user_id, user_name, user_age, user_tier, tokens_remaining, custom_api_key = user_info
if custom_api_key is None:
    custom_api_key = ""

# --- Top Profile & Settings ---
with st.expander(f"👤 Profile & Settings | {user_name} (ID: {user_id})"):
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        st.write(f"**Name:** {user_name}")
        st.write(f"**Email:** {st.session_state.logged_in_email}")
        st.write(f"**Age:** {user_age}")
        if st.button("Logout", key="top_logout"):
            st.session_state.logged_in_email = None
            st.rerun()
            
    with col2:
        st.write(f"**Current Tier:** {user_tier}")
        st.write(f"**Tokens Remaining:** {max(0, tokens_remaining):,}")
        
        # BYOK Setup
        st.write("**Use Your Own API Key (Free):**")
        new_api_key = st.text_input("Gemini API Key", value=custom_api_key, type="password", key="profile_api_key")
        if st.button("Save API Key"):
            conn = sqlite3.connect("users.db")
            c = conn.cursor()
            c.execute("UPDATE users_v2 SET custom_api_key=? WHERE email=?", (new_api_key, st.session_state.logged_in_email))
            conn.commit()
            conn.close()
            st.success("API Key saved!")
            st.rerun()
            
    with col3:
        if user_tier == "Free":
            st.write("**Upgrade to Paid (INR)**")
            if st.button("Buy Basic Plan - ₹499\n(+50k tokens)"):
                st.session_state.checkout_intent = {"plan": "Basic", "price": 499, "tokens": 50000}
                st.rerun()
        elif user_tier == "Basic":
            st.write("**Update the Plan (INR)**")
            if st.button("Buy Pro Plan - ₹999\n(+200k tokens)"):
                st.session_state.checkout_intent = {"plan": "Pro", "price": 999, "tokens": 200000}
                st.rerun()
        else:
            st.write("**You are on the Max Plan (Pro)!**")

# --- Checkout UI ---
if st.session_state.checkout_intent is not None:
    intent = st.session_state.checkout_intent
    st.divider()
    st.subheader(f"💳 Checkout: {intent['plan']} Plan")
    st.write(f"**Amount Due:** ₹{intent['price']}")
    
    with st.container(border=True):
        st.write("### Payment Details (Simulated)")
        st.info("This is a simulated payment gateway. Do not enter real credit card details.")
        
        pay_method = st.radio("Payment Method", ["Credit/Debit Card", "UPI"])
        
        if pay_method == "Credit/Debit Card":
            c1, c2 = st.columns(2)
            with c1:
                st.text_input("Card Number", placeholder="1234 5678 9101 1121")
                st.text_input("Name on Card", placeholder="John Doe")
            with c2:
                st.text_input("Expiry Date", placeholder="MM/YY")
                st.text_input("CVV", placeholder="123", type="password")
        else:
            st.text_input("UPI ID", placeholder="user@bank")
            
        st.text_input("Billing Address", placeholder="123 Main St, City, State, ZIP")
        
        c_action1, c_action2 = st.columns([1, 4])
        with c_action1:
            if st.button(f"Pay ₹{intent['price']}", type="primary"):
                import time
                with st.spinner("Processing payment securely..."):
                    time.sleep(2) # Simulate network delay
                    
                    conn = sqlite3.connect("users.db")
                    c = conn.cursor()
                    # Record transaction
                    c.execute("INSERT INTO transactions (user_email, plan_name, amount_inr, status) VALUES (?, ?, ?, 'SUCCESS')", 
                              (st.session_state.logged_in_email, intent['plan'], intent['price']))
                    
                    # Upgrade user
                    c.execute("UPDATE users_v2 SET tier=?, tokens_remaining=tokens_remaining+? WHERE email=?", 
                              (intent['plan'], intent['tokens'], st.session_state.logged_in_email))
                    conn.commit()
                    conn.close()
                
                st.success(f"Payment Successful! You have been upgraded to the {intent['plan']} plan.")
                st.session_state.checkout_intent = None
                time.sleep(1.5)
                st.rerun()
                
        with c_action2:
            if st.button("Cancel & Go Back"):
                st.session_state.checkout_intent = None
                st.rerun()
                
    st.stop() # Stop rendering the rest of the app while in checkout mode

# API Key Resolution
system_api_key = os.environ.get("API_KEY")
active_api_key = custom_api_key.strip() if custom_api_key.strip() else system_api_key

if not active_api_key:
    st.warning("System configuration error: Backend API Key is missing and no personal API key provided. Please update your profile.")
    st.stop()

client = genai.Client(api_key=active_api_key)
using_custom_key = bool(custom_api_key.strip())

# --- State Management ---
if "active_data" not in st.session_state:
    st.session_state.active_data = None
if "source_type" not in st.session_state:
    st.session_state.source_type = "CSV"
if "db_conn_path" not in st.session_state:
    st.session_state.db_conn_path = None
if "table_name" not in st.session_state:
    st.session_state.table_name = None

# --- UI Tabs ---
tab1, tab2 = st.tabs(["Single Dataset Analysis", "Multi-Dataset Merge (Join)"])

with tab1:
    source_type = st.radio("Select Data Source", ["CSV", "SQLite"])
    
    if source_type == "CSV":
        uploaded_file = st.file_uploader("Upload CSV", type=["csv"])
        if uploaded_file:
            if "csv_name" not in st.session_state or st.session_state.csv_name != uploaded_file.name:
                st.session_state.active_data = pd.read_csv(uploaded_file)
                st.session_state.csv_name = uploaded_file.name
                st.session_state.source_type = "CSV"
                
            data = st.session_state.active_data
            
            st.success("CSV loaded successfully!")
            st.dataframe(data.head())
            
            # Data Cleaning options
            st.subheader("Data Cleaning")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("Remove Duplicates"):
                    initial_len = len(data)
                    data.drop_duplicates(inplace=True)
                    st.session_state.active_data = data
                    st.success(f"Removed {initial_len - len(data)} duplicates.")
                    
            with col2:
                missing_strategy = st.selectbox(
                    "Missing Value Strategy",
                    ["Drop rows with missing values", "Fill with Mean", "Fill with Median", "Fill with Mode", "Fill with Zero"]
                )
                if st.button("Apply Strategy"):
                    initial_len = len(data)
                    initial_missing = data.isna().sum().sum()
                    
                    if initial_missing == 0:
                        st.info("No missing values found in the dataset.")
                    else:
                        if missing_strategy == "Drop rows with missing values":
                            data.dropna(inplace=True)
                            st.success(f"Dropped {initial_len - len(data)} rows containing missing values.")
                        else:
                            numeric_cols = data.select_dtypes(include=['number']).columns
                            if missing_strategy == "Fill with Mean":
                                data[numeric_cols] = data[numeric_cols].fillna(data[numeric_cols].mean())
                            elif missing_strategy == "Fill with Median":
                                data[numeric_cols] = data[numeric_cols].fillna(data[numeric_cols].median())
                            elif missing_strategy == "Fill with Mode":
                                data[numeric_cols] = data[numeric_cols].fillna(data[numeric_cols].mode().iloc[0])
                            elif missing_strategy == "Fill with Zero":
                                data.fillna(0, inplace=True)
                            st.success(f"Applied strategy: {missing_strategy}")
                        
                        st.session_state.active_data = data

    elif source_type == "SQLite":
        uploaded_file = st.file_uploader("Upload SQLite Database", type=["db", "sqlite"])
        if uploaded_file:
            # Save temp db file securely
            temp_path = "temp.db"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            st.session_state.db_conn_path = temp_path
            st.session_state.source_type = "SQLite"
            db_conn = sqlite3.connect(temp_path)
            
            tables = pd.read_sql_query("SELECT name FROM sqlite_master WHERE type='table';", db_conn)
            if not tables.empty:
                table_name = st.selectbox("Select Table", tables['name'].tolist())
                st.session_state.table_name = table_name
                
                data = pd.read_sql_query(f"SELECT * FROM {table_name} LIMIT 10000", db_conn)
                st.session_state.active_data = data
                
                st.success(f"Table '{table_name}' loaded successfully! (Limited to 10,000 rows)")
                st.dataframe(data.head())
            else:
                st.error("No tables found in the database.")
            db_conn.close()

with tab2:
    st.write("Upload multiple CSV files to merge them into a single, unified dataset based on common columns (e.g., IDs, Names, Dates).")
    uploaded_files = st.file_uploader("Upload Multiple CSVs", type=["csv"], accept_multiple_files=True)
    
    if uploaded_files and len(uploaded_files) > 1:
        # Load all CSVs into memory
        dfs = {file.name: pd.read_csv(file) for file in uploaded_files}
        st.info(f"Successfully loaded {len(dfs)} files: {', '.join(dfs.keys())}")
        
        # Determine intersection of column names across all datasets
        common_cols = list(reduce(set.intersection, [set(df.columns) for df in dfs.values()]))
        
        if common_cols:
            st.success(f"Identified shared columns suitable for merging: **{', '.join(common_cols)}**")
            
            col1, col2 = st.columns(2)
            with col1:
                join_key = st.selectbox("Select Primary Key to Join On:", common_cols)
            with col2:
                join_how = st.selectbox("Select Join Strategy:", ["inner", "outer", "left", "right"], 
                                        help="Inner: Keep only matching rows. Outer: Keep all rows. Left: Keep all rows from the first file.")
            
            if st.button("Merge Datasets"):
                try:
                    # Sequentially merge all dataframes
                    merged_df = reduce(lambda left, right: pd.merge(left, right, on=join_key, how=join_how), list(dfs.values()))
                    
                    # Update global session state so Sidebar & Chat use the merged data
                    st.session_state.active_data = merged_df
                    st.session_state.source_type = "CSV"
                    
                    st.success(f"Datasets merged successfully! Resulting dataset has {merged_df.shape[0]} rows and {merged_df.shape[1]} columns.")
                    st.dataframe(merged_df.head())
                except Exception as e:
                    st.error(f"Merge operation failed: {e}")
        else:
            st.warning("No common columns found across all uploaded files. Ensure they share at least one column like 'ID' or 'Name' to merge on.")
    elif uploaded_files and len(uploaded_files) == 1:
        st.info("Please upload at least 2 files to perform a merge.")

# --- Access Current Active State ---
data = st.session_state.active_data
current_source = st.session_state.source_type

# --- Visualization Sidebar ---
if data is not None and not data.empty:
    st.sidebar.header("📊 Data Visualization")
    st.sidebar.info("Visualizations automatically use the active dataset (Single or Merged).")
    chart_type = st.sidebar.selectbox("Select Chart Type", ["None", "Histogram", "Boxplot", "Scatterplot"])
    
    if chart_type != "None":
        st.sidebar.subheader(f"Configure {chart_type}")
        
        numeric_cols = data.select_dtypes(include=['number']).columns.tolist()
        all_cols = data.columns.tolist()
        
        if not numeric_cols:
            st.sidebar.warning("No numeric columns available for visualization.")
        else:
            if chart_type == "Histogram":
                col = st.sidebar.selectbox("Select Column", numeric_cols)
                if st.sidebar.button("Generate Histogram"):
                    st.subheader(f"Histogram of {col}")
                    fig, ax = plt.subplots(figsize=(8, 5))
                    sns.histplot(data[col], kde=True, ax=ax)
                    st.pyplot(fig)
                    
            elif chart_type == "Boxplot":
                y_col = st.sidebar.selectbox("Select Numeric Column (Y-axis)", numeric_cols)
                x_col = st.sidebar.selectbox("Select Grouping Column (X-axis) - Optional", ["None"] + all_cols)
                if st.sidebar.button("Generate Boxplot"):
                    st.subheader(f"Boxplot of {y_col}" + (f" grouped by {x_col}" if x_col != "None" else ""))
                    fig, ax = plt.subplots(figsize=(8, 5))
                    if x_col != "None":
                        sns.boxplot(data=data, x=x_col, y=y_col, ax=ax)
                    else:
                        sns.boxplot(y=data[y_col], ax=ax)
                    st.pyplot(fig)
                    
            elif chart_type == "Scatterplot":
                x_col = st.sidebar.selectbox("Select X-axis", numeric_cols)
                default_y_index = 1 if len(numeric_cols) > 1 else 0
                y_col = st.sidebar.selectbox("Select Y-axis", numeric_cols, index=default_y_index)
                
                if st.sidebar.button("Generate Scatterplot"):
                    st.subheader(f"Scatterplot: {x_col} vs {y_col}")
                    fig, ax = plt.subplots(figsize=(8, 5))
                    sns.scatterplot(data=data, x=x_col, y=y_col, ax=ax)
                    st.pyplot(fig)

# --- LLM Chat Interface ---
st.divider()
st.subheader("💬 Chat with your Data")
query = st.text_area("What would you like to know about the currently active data?")

if st.button("Analyze") and query:
    if not using_custom_key and tokens_remaining <= 0:
        st.error("You have run out of tokens. Please upgrade your subscription or add your own API Key in Profile settings.")
    else:
        if current_source == "CSV" and data is not None:
            prompt = f"""
            You are an expert Data Analyst using Python, pandas, seaborn, and matplotlib.
            The user has a pandas DataFrame named `data`.
            Columns: {', '.join(data.columns)}
            Data types: {data.dtypes.to_dict()}
            
            User question: "{query}"
            
            Write executable Python code to answer this question. 
            Rules:
            1. Assume `data`, `pd`, `plt`, `sns`, and `st` (streamlit) are already imported and available.
            2. Use `st.write()` or `st.dataframe()` to display text/numbers/tables.
            3. If creating a plot, always use `st.pyplot(plt.gcf())` to render it in Streamlit.
            4. Return ONLY the raw code, without any markdown formatting like ```python.
            """
            
            with st.spinner("Analyzing..."):
                try:
                    response = client.models.generate_content(
                        model='gemini-2.5-flash',
                        contents=prompt
                    )
                    
                    # --- Token Tracking ---
                    if not using_custom_key:
                        usage = response.usage_metadata.total_token_count if response.usage_metadata else 0
                        if usage > 0:
                            conn = sqlite3.connect("users.db")
                            c = conn.cursor()
                            c.execute("UPDATE users_v2 SET tokens_remaining=tokens_remaining-? WHERE email=?", (usage, st.session_state.logged_in_email))
                            conn.commit()
                            conn.close()
                            st.info(f"⚡ Tokens consumed: **{usage}** (Backend Key)")
                    else:
                        st.info("⚡ Analysis completed (Free - Bring Your Own Key)")
                        
                    code = response.text.replace('```python', '').replace('```', '').strip()
                    st.write("### Generated Code:")
                    st.code(code, language='python')
                    
                    st.write("### Result:")
                    exec_globals = {"data": data, "pd": pd, "plt": plt, "sns": sns, "st": st}
                    exec(code, exec_globals)
                    
                except Exception as e:
                    st.error(f"Error during analysis: {e}")

        elif current_source == "SQLite" and st.session_state.db_conn_path is not None:
            db_conn = sqlite3.connect(st.session_state.db_conn_path)
            table_name = st.session_state.table_name
            
            columns = pd.read_sql_query(f"PRAGMA table_info({table_name})", db_conn)
            col_info = [f"{row['name']} ({row['type']})" for _, row in columns.iterrows()]
            
            prompt = f"""
            You are an expert SQL Data Analyst.
            Table Name: {table_name}
            Columns: {', '.join(col_info)}
            
            User question: "{query}"
            
            Return ONLY the raw executable SQLite query to answer the question. No markdown formatting.
            """
            
            with st.spinner("Analyzing..."):
                try:
                    response = client.models.generate_content(
                        model='gemini-2.5-flash',
                        contents=prompt
                    )
                    
                    # --- Token Tracking ---
                    if not using_custom_key:
                        usage = response.usage_metadata.total_token_count if response.usage_metadata else 0
                        if usage > 0:
                            conn = sqlite3.connect("users.db")
                            c = conn.cursor()
                            c.execute("UPDATE users_v2 SET tokens_remaining=tokens_remaining-? WHERE email=?", (usage, st.session_state.logged_in_email))
                            conn.commit()
                            conn.close()
                            st.info(f"⚡ Tokens consumed: **{usage}** (Backend Key)")
                    else:
                        st.info("⚡ Analysis completed (Free - Bring Your Own Key)")
                        
                    sql_query = response.text.replace('```sql', '').replace('```', '').strip()
                    st.write("### Generated SQL:")
                    st.code(sql_query, language='sql')
                    
                    st.write("### Result:")
                    result_df = pd.read_sql_query(sql_query, db_conn)
                    st.dataframe(result_df)
                    
                except Exception as e:
                    st.error(f"Error during analysis: {e}")
                    
            db_conn.close()
