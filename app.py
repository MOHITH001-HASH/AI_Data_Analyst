import streamlit as st
import pandas as pd
import sqlite3
import matplotlib.pyplot as plt
import seaborn as sns
import os
import hashlib
import base64
import tempfile
from io import BytesIO
from fpdf import FPDF
from google import genai
from functools import reduce
from otp_service import OTPService

# Page configuration
st.set_page_config(page_title="Alethelyte", layout="wide")

st.title("Alethelyte")
st.write("Upload and analyze data using natural language queries and dynamic visualizations.")

# --- Custom Styling & Fonts ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap');

/* Apply custom font to the entire app */
html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif;
}

/* Hide Streamlit default input instructions */
div[data-testid="InputInstructions"] { display: none !important; }

/* Refine button styling */
.stButton>button {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 500;
}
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

@st.dialog("Reset Password")
def forgot_password_modal():
    auth_engine = OTPService()
    
    if "reset_stage" not in st.session_state:
        st.session_state.reset_stage = 1
        
    if st.session_state.reset_stage == 1:
        st.write("Enter your email to receive a 6-digit OTP.")
        reset_email = st.text_input("Registered Email")
        if st.button("Send OTP"):
            if not reset_email:
                st.error("Please enter an email.")
                return
            
            # Use a quick check if user exists in the DB first before sending OTP
            conn = sqlite3.connect("users.db")
            c = conn.cursor()
            c.execute("SELECT id FROM users_v2 WHERE email=?", (reset_email,))
            exists = c.fetchone()
            conn.close()
            
            if exists:
                otp_code = auth_engine.generate_and_store_otp(reset_email)
                success, msg = auth_engine.send_otp_email(reset_email, otp_code)
                if success:
                    st.session_state.reset_email_target = reset_email
                    st.session_state.reset_stage = 2
                    st.session_state.otp_msg = msg
                    st.rerun(scope="fragment")
                else:
                    st.error(msg)
            else:
                st.error("Email not found in our system.")
                
    elif st.session_state.reset_stage == 2:
        st.info(st.session_state.get("otp_msg", f"OTP sent to {st.session_state.reset_email_target}"))
        entered_otp = st.text_input("Enter 6-digit OTP")
        new_pwd = st.text_input("Enter New Password", type="password")
        
        import re
        has_len = len(new_pwd) >= 8
        has_upper = bool(re.search(r"[A-Z]", new_pwd))
        has_lower = bool(re.search(r"[a-z]", new_pwd))
        has_digit = bool(re.search(r"\d", new_pwd))
        has_special = bool(re.search(r"[!@#$%^&*(),.?\":{}|<>]", new_pwd))
        
        score = sum([has_len, has_upper, has_lower, has_digit, has_special]) if new_pwd else 0
        is_strong = (score == 5)
        
        if new_pwd:
            labels = ["Very Weak", "Weak", "Fair", "Good", "Strong", "Very Strong"]
            st.progress(score / 5.0, text=f"Password Strength: {labels[score]}")
            
        if not is_strong:
            reqs = []
            if not has_len: reqs.append("8+ chars")
            if not has_upper: reqs.append("Uppercase")
            if not has_lower: reqs.append("Lowercase")
            if not has_digit: reqs.append("Number")
            if not has_special: reqs.append("Special symbol")
            st.caption(f"⚠️ Requires: {', '.join(reqs)}")
        else:
            st.caption("✅ Password meets all security requirements.")
        
        msg_placeholder = st.empty()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("Verify & Reset", use_container_width=True, disabled=(not is_strong or not entered_otp)):
                if not entered_otp or not new_pwd:
                    msg_placeholder.error("⚠️ Please fill in both fields.")
                else:
                    with st.spinner("Verifying OTP securely..."):
                        import time
                        time.sleep(1.5) # Create a tangible visual loading state for security ops
                        is_valid, verify_msg = auth_engine.verify_otp(st.session_state.reset_email_target, entered_otp)
                        if is_valid:
                            reset_success, reset_msg = auth_engine.reset_password(st.session_state.reset_email_target, new_pwd)
                            if reset_success:
                                msg_placeholder.success("✅ Password reset successfully! You can now log in.")
                                time.sleep(1.5)
                                st.session_state.reset_stage = 1
                                st.session_state.reset_email_target = None
                                st.rerun()
                            else:
                                msg_placeholder.error(f"❌ Error: {reset_msg}")
                        else:
                            msg_placeholder.error(f"❌ Verification Failed: {verify_msg}")
        with col2:
            if st.button("Resend OTP", use_container_width=True):
                target_email = st.session_state.reset_email_target
                otp_code = auth_engine.generate_and_store_otp(target_email)
                success, msg = auth_engine.send_otp_email(target_email, otp_code)
                if success:
                    st.session_state.otp_msg = msg
                    st.rerun(scope="fragment")
                else:
                    st.error(msg)
        with col3:
            if st.button("Cancel", use_container_width=True):
                st.session_state.reset_stage = 1
                st.session_state.reset_email_target = None
                st.rerun()

if st.session_state.logged_in_email is None:
    st.subheader("Login / Register")
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        log_email = st.text_input("Email", key="log_email")
        log_pwd = st.text_input("Password", type="password", key="log_pwd")
        
        col1, col2 = st.columns([1, 1])
        with col1:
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
        with col2:
            if st.button("Forgot Password?", type="secondary"):
                forgot_password_modal()
                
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
                try:
                    st.session_state.active_data = pd.read_csv(
                        BytesIO(uploaded_file.getvalue()),
                        encoding="utf-8-sig",
                     )
                except UnicodeDecodeError:
                    st.session_state.active_data = pd.read_csv(
                        BytesIO(uploaded_file.getvalue()),
                        encoding="cp1252",
                    )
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

if data is not None and not data.empty:
    st.divider()
    st.subheader("📊 Interactive Statistics Dashboard")
    
    tab_num, tab_cat = st.tabs(["🔢 Numerical Metrics", "🔠 Categorical Frequencies"])
    
    with tab_num:
        numeric_df = data.select_dtypes(include='number')
        if not numeric_df.empty:
            stats_df = pd.DataFrame({
                "Mean": numeric_df.mean(),
                "Median": numeric_df.median(),
                "Std Dev": numeric_df.std(),
                "Min": numeric_df.min(),
                "Max": numeric_df.max(),
                "Missing Values": numeric_df.isna().sum()
            }).round(2)
            st.dataframe(stats_df, use_container_width=True)
        else:
            st.info("No numerical columns found in this dataset.")
            
    with tab_cat:
        cat_df = data.select_dtypes(include=['object', 'category', 'bool'])
        if not cat_df.empty:
            cols = st.columns(3)
            for idx, col in enumerate(cat_df.columns):
                val_counts = data[col].value_counts(normalize=True).head(5) * 100
                freq_df = pd.DataFrame({
                    "Value": val_counts.index.astype(str),
                    "Percentage (%)": val_counts.values.round(1)
                })
                with cols[idx % 3]:
                    st.markdown(f"**{col[:20]}**")
                    st.dataframe(freq_df, hide_index=True, use_container_width=True)
        else:
            st.info("No categorical or text columns found in this dataset.")
            
def save_plot_state(fig, title):
    buf = BytesIO()
    fig.savefig(buf, format="png")
    st.session_state.current_plot_bytes = buf.getvalue()
    st.session_state.current_plot_title = title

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
                    title = f"Histogram of {col}"
                    st.subheader(title)
                    fig, ax = plt.subplots(figsize=(8, 5))
                    sns.histplot(data[col], kde=True, ax=ax)
                    st.pyplot(fig)
                    save_plot_state(fig, title)
                    
            elif chart_type == "Boxplot":
                y_col = st.sidebar.selectbox("Select Numeric Column (Y-axis)", numeric_cols)
                x_col = st.sidebar.selectbox("Select Grouping Column (X-axis) - Optional", ["None"] + all_cols)
                if st.sidebar.button("Generate Boxplot"):
                    title = f"Boxplot of {y_col}" + (f" grouped by {x_col}" if x_col != "None" else "")
                    st.subheader(title)
                    fig, ax = plt.subplots(figsize=(8, 5))
                    if x_col != "None":
                        sns.boxplot(data=data, x=x_col, y=y_col, ax=ax)
                    else:
                        sns.boxplot(y=data[y_col], ax=ax)
                    st.pyplot(fig)
                    save_plot_state(fig, title)
                    
            elif chart_type == "Scatterplot":
                x_col = st.sidebar.selectbox("Select X-axis", numeric_cols)
                default_y_index = 1 if len(numeric_cols) > 1 else 0
                y_col = st.sidebar.selectbox("Select Y-axis", numeric_cols, index=default_y_index)
                
                if st.sidebar.button("Generate Scatterplot"):
                    title = f"Scatterplot: {x_col} vs {y_col}"
                    st.subheader(title)
                    fig, ax = plt.subplots(figsize=(8, 5))
                    sns.scatterplot(data=data, x=x_col, y=y_col, ax=ax)
                    st.pyplot(fig)
                    save_plot_state(fig, title)

    # --- Export & Reports ---
    st.sidebar.divider()
    st.sidebar.header("📥 Export & Reports")
    
    st.sidebar.subheader("Report Options")
    include_skewness = st.sidebar.checkbox("Include Skewness", value=False)
    include_kurtosis = st.sidebar.checkbox("Include Kurtosis", value=False)
    include_variance = st.sidebar.checkbox("Include Variance", value=False)
    
    st.sidebar.subheader("Downloads")
    
    # Excel Export (Bypassing iframe limitations with base64)
    excel_buf = BytesIO()
    data.to_excel(excel_buf, index=False, engine='openpyxl')
    excel_bytes = excel_buf.getvalue()
    b64_excel = base64.b64encode(excel_bytes).decode()
    excel_href = f'<a href="data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{b64_excel}" download="alethelyte_data.xlsx">📊 Click here to download Data as Excel</a>'
    st.sidebar.markdown(excel_href, unsafe_allow_html=True)
    st.sidebar.write("") # spacing
    
    # PDF Export
    if st.sidebar.button("Generate PDF Report"):
        with st.spinner("Generating PDF..."):
            pdf = FPDF()
            pdf.add_page()
            
            # Title
            pdf.set_font("Helvetica", style="B", size=16)
            pdf.cell(0, 10, txt="Alethelyte Data Analysis Report", ln=True, align='C')
            pdf.ln(5)
            
            # Dataset Info
            pdf.set_font("Helvetica", style="B", size=12)
            pdf.cell(0, 8, txt="Dataset Overview", ln=True)
            pdf.set_font("Helvetica", size=11)
            pdf.cell(0, 8, txt=f"Total Rows: {data.shape[0]:,}", ln=True)
            pdf.cell(0, 8, txt=f"Total Columns: {data.shape[1]}", ln=True)
            pdf.ln(5)
            
            # Summary Stats (Numeric)
            pdf.set_font("Helvetica", style="B", size=12)
            pdf.cell(0, 8, txt="Summary Statistics (Numeric)", ln=True)
            pdf.set_font("Helvetica", size=9)
            
            numeric_df = data.select_dtypes(include='number')
            if not numeric_df.empty:
                for col in numeric_df.columns:
                    col_mean = numeric_df[col].mean()
                    col_median = numeric_df[col].median()
                    col_std = numeric_df[col].std()
                    col_min = numeric_df[col].min()
                    col_max = numeric_df[col].max()
                    stats_str = f"{col[:15]} | Mean: {col_mean:.2f} | Median: {col_median:.2f} | Std: {col_std:.2f} | Min: {col_min:.2f} | Max: {col_max:.2f}"
                    pdf.cell(0, 6, txt=stats_str, ln=True)

            # Categorical Stats
            cat_df = data.select_dtypes(include=['object', 'category', 'bool'])
            if not cat_df.empty:
                pdf.ln(5)
                pdf.set_font("Helvetica", style="B", size=12)
                pdf.cell(0, 8, txt="Categorical Statistics", ln=True)
                pdf.set_font("Helvetica", size=9)
                
                for col in cat_df.columns:
                    val_counts = data[col].value_counts(normalize=True).head(5) * 100
                    stats_str = f"{col[:15]}: " + " | ".join([f"{k} ({v:.1f}%)" for k, v in val_counts.items()])
                    # Fallback for long strings crashing the PDF
                    if len(stats_str) > 100:
                        stats_str = stats_str[:97] + "..."
                    pdf.cell(0, 6, txt=stats_str, ln=True)
                
            # Advanced Stats (if toggled)
            if include_skewness or include_kurtosis or include_variance:
                pdf.ln(5)
                pdf.set_font("Helvetica", style="B", size=12)
                pdf.cell(0, 8, txt="Advanced Statistics", ln=True)
                pdf.set_font("Helvetica", size=9)
                
                numeric_df = data.select_dtypes(include='number')
                if not numeric_df.empty:
                    adv_stats = {}
                    if include_skewness:
                        adv_stats['Skewness'] = numeric_df.skew().round(4)
                    if include_kurtosis:
                        adv_stats['Kurtosis'] = numeric_df.kurtosis().round(4)
                    if include_variance:
                        adv_stats['Variance'] = numeric_df.var().round(4)
                    
                    adv_df = pd.DataFrame(adv_stats).reset_index().rename(columns={'index': 'Column'})
                    
                    for idx, row in adv_df.iterrows():
                        row_str = " | ".join([f"{col}: {val}" for col, val in zip(adv_df.columns, row.values)])
                        pdf.cell(0, 6, txt=row_str, ln=True)
                
            pdf.ln(10)
            
            # Append saved plot
            if "current_plot_bytes" in st.session_state:
                pdf.add_page()
                pdf.set_font("Helvetica", style="B", size=14)
                pdf.cell(0, 10, txt=st.session_state.current_plot_title, ln=True, align='C')
                pdf.ln(5)
                
                # Write bytes to temp file to load via FPDF
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
                    tmp.write(st.session_state.current_plot_bytes)
                    tmp_path = tmp.name
                    
                pdf.image(tmp_path, x=15, w=180)
                os.unlink(tmp_path)
            
            # Output PDF
            pdf_bytes = bytes(pdf.output())
            b64 = base64.b64encode(pdf_bytes).decode()
            href = f'<a href="data:application/pdf;base64,{b64}" download="alethelyte_report.pdf">✅ Click here to download your PDF Report</a>'
            st.sidebar.markdown(href, unsafe_allow_html=True)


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
                        model='gemini-3.6-flash',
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
                        model='gemini-3.6-flash',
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
