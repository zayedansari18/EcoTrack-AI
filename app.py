import streamlit as st
import sqlite3
import datetime
from datetime import timedelta
import pandas as pd
import altair as alt
from werkzeug.security import generate_password_hash, check_password_hash
import db
import calculator
import gemini_service

# Initialize Database Schema
db.init_db()

# Set Page Config
st.set_page_config(
    page_title="EcoTrack AI - Carbon Footprint Tracker",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Premium CSS Injector
def inject_custom_css():
    st.markdown("""
    <style>
    /* Google Fonts Import */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap');
    
    /* Global Styles Override */
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    h1, h2, h3, h4 {
        font-family: 'Outfit', sans-serif;
        font-weight: 700;
    }
    
    /* Branding Leaf Color */
    .green-glow {
        color: #05c46b;
        text-shadow: 0 0 10px rgba(5, 196, 107, 0.4);
    }
    
    /* Custom Sidebar Logo Style */
    .logo-container {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 24px;
    }
    .logo-text {
        font-family: 'Outfit', sans-serif;
        font-size: 24px;
        font-weight: 800;
        color: white;
    }
    .logo-accent {
        color: #05c46b;
    }
    
    /* Metric Cards Styling */
    div[data-testid="stMetric"] {
        background-color: rgba(18, 26, 35, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 16px 20px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(8px);
    }
    div[data-testid="stMetric"]:hover {
        border-color: rgba(5, 196, 107, 0.2);
    }
    
    /* Progress Bar override */
    .stProgress > div > div > div > div {
        background-image: linear-gradient(to right, #00d2d3, #05c46b);
        border-radius: 6px;
    }
    
    /* Custom Cards */
    .custom-card {
        background-color: rgba(18, 26, 35, 0.5);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 16px;
        padding: 24px;
        backdrop-filter: blur(12px);
        margin-bottom: 20px;
    }
    
    /* Achievement Badge grid styles */
    .badge-card {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 16px;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.06);
        background-color: rgba(18, 26, 35, 0.4);
        margin-bottom: 12px;
    }
    .badge-unlocked {
        border-color: rgba(5, 196, 107, 0.25);
        background: linear-gradient(135deg, rgba(18, 26, 35, 0.7) 0%, rgba(5, 196, 107, 0.04) 100%);
    }
    .badge-locked {
        opacity: 0.5;
    }
    .badge-icon-lg {
        font-size: 32px;
        width: 50px;
        height: 50px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 50%;
        background-color: rgba(255, 255, 255, 0.04);
    }
    .badge-unlocked .badge-icon-lg {
        background: linear-gradient(135deg, rgba(5, 196, 107, 0.15) 0%, rgba(0, 210, 211, 0.15) 100%);
        box-shadow: 0 0 10px rgba(5, 196, 107, 0.15);
    }
    
    /* Live Estimator Styling */
    .live-widget {
        background: linear-gradient(145deg, rgba(18, 26, 35, 0.8), rgba(10, 15, 20, 0.9));
        border: 1px solid rgba(0, 210, 211, 0.15);
        padding: 24px;
        border-radius: 16px;
        text-align: center;
        position: sticky;
        top: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    }
    .live-counter-val {
        font-size: 42px;
        font-weight: 800;
        color: #ffffff;
        font-family: 'Outfit', sans-serif;
        line-height: 1;
        margin: 10px 0;
    }
    .live-counter-unit {
        font-size: 14px;
        color: #a5b1be;
    }
    
    /* Recommendation Cards */
    .rec-card-style {
        background-color: rgba(18, 26, 35, 0.6);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .rec-category-badge {
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        margin-right: 12px;
    }
    .badge-trans { background-color: rgba(0, 210, 211, 0.15); color: #00d2d3; }
    .badge-elec { background-color: rgba(255, 211, 42, 0.15); color: #ffd32a; }
    .badge-diet { background-color: rgba(5, 196, 107, 0.15); color: #05c46b; }
    </style>
    """, unsafe_allow_html=True)

# Run CSS injection
inject_custom_css()

# Session State Initialization
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None

# Custom achievements checker helper
def process_achievements_unlocks(newly_unlocked):
    if newly_unlocked:
        for badge in newly_unlocked:
            st.success(f"🏆 **Milestone Unlocked**: **{badge['name']}** - {badge['description']} {badge['badge_icon']}")
            st.balloons()

# ================= AUTHENTICATION VIEWS =================
def show_auth_page():
    st.markdown("""
        <div style='text-align: center; margin-top: 40px; margin-bottom: 20px;'>
            <h1 class='outfit-heading' style='font-size: 38px;'>
                <span class='green-glow'>🌱 EcoTrack AI</span>
            </h1>
            <p style='color: #a5b1be; font-size: 14px;'>Your guide to understanding, monitoring, and reducing your carbon footprint</p>
        </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        tab_login, tab_register = st.tabs(["Log In", "Sign Up"])
        
        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submit = st.form_submit_button("Log In", use_container_width=True)
                
                if submit:
                    if not username or not password:
                        st.error("Please fill in all fields.")
                    else:
                        conn = db.get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute('SELECT * FROM users WHERE username = ?', (username.strip(),))
                        user = cursor.fetchone()
                        conn.close()
                        
                        if user and check_password_hash(user['password_hash'], password):
                            st.session_state.user_id = user['id']
                            st.session_state.username = user['username']
                            st.success("Successfully logged in!")
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
                            
        with tab_register:
            with st.form("register_form"):
                reg_username = st.text_input("Username")
                reg_email = st.text_input("Email Address")
                reg_password = st.text_input("Password (min 6 characters)", type="password")
                submit_reg = st.form_submit_button("Create Account", use_container_width=True)
                
                if submit_reg:
                    if not reg_username or not reg_email or not reg_password:
                        st.error("All fields are required.")
                    elif len(reg_password) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        conn = db.get_db_connection()
                        cursor = conn.cursor()
                        cursor.execute('SELECT id FROM users WHERE username = ? OR email = ?', (reg_username.strip(), reg_email.strip()))
                        if cursor.fetchone():
                            st.error("Username or email already exists.")
                            conn.close()
                        else:
                            pw_hash = generate_password_hash(reg_password)
                            try:
                                cursor.execute('''
                                INSERT INTO users (username, email, password_hash)
                                VALUES (?, ?, ?)
                                ''', (reg_username.strip(), reg_email.strip(), pw_hash))
                                conn.commit()
                                
                                # Log in newly registered user
                                cursor.execute('SELECT id, username FROM users WHERE username = ?', (reg_username.strip(),))
                                user = cursor.fetchone()
                                st.session_state.user_id = user['id']
                                st.session_state.username = user['username']
                                conn.close()
                                
                                st.success("Registration successful!")
                                st.rerun()
                            except Exception as e:
                                conn.close()
                                st.error(f"Failed to create account: {e}")

# ================= MAIN APPLICATION LAYOUT =================
def show_app_page():
    # Sidebar Logo and Title
    st.sidebar.markdown("""
        <div class="logo-container">
            <span class="logo-text">🌱 EcoTrack <span class="logo-accent">AI</span></span>
        </div>
    """, unsafe_allow_html=True)
    
    # Sidebar User Card
    st.sidebar.markdown(f"""
        <div style="background-color: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.05); padding: 12px 16px; border-radius: 10px; margin-bottom: 20px;">
            <div style="font-size: 11px; color: #6f7e8f; text-transform: uppercase; font-weight:600;">Signed In As</div>
            <div style="font-size: 15px; font-weight:700; color: white;">{st.session_state.username}</div>
            <div style="font-size: 11px; color: #05c46b;">Eco Advocate</div>
        </div>
    """, unsafe_allow_html=True)
    
    # Sidebar Navigation Menu
    menu = ["Dashboard", "Log Footprint", "AI Recommendations", "Achievements", "Settings"]
    selection = st.sidebar.radio("Navigation Menu", menu, label_visibility="collapsed")
    
    # Sidebar Logout Button
    st.sidebar.markdown("---")
    if st.sidebar.button("Sign Out", use_container_width=True, type="secondary"):
        st.session_state.user_id = None
        st.session_state.username = None
        st.rerun()

    # Route navigation options
    if selection == "Dashboard":
        render_dashboard()
    elif selection == "Log Footprint":
        render_log_footprint()
    elif selection == "AI Recommendations":
        render_recommendations()
    elif selection == "Achievements":
        render_achievements()
    elif selection == "Settings":
        render_settings()

# ================= ROUTINE: DASHBOARD =================
def render_dashboard():
    uid = st.session_state.user_id
    
    conn = db.get_db_connection()
    cursor = conn.cursor()
    
    # Get user goal
    cursor.execute('SELECT daily_goal FROM users WHERE id = ?', (uid,))
    user_row = cursor.fetchone()
    daily_goal = user_row['daily_goal'] if user_row else 20.0
    
    today_str = datetime.date.today().strftime('%Y-%m-%d')
    
    # 1. Today's emissions
    cursor.execute('SELECT carbon_emissions FROM footprint_logs WHERE user_id = ? AND date = ?', (uid, today_str))
    today_row = cursor.fetchone()
    today_emissions = today_row['carbon_emissions'] if today_row else 0.0
    
    # 2. Weekly emissions
    seven_days_ago = (datetime.date.today() - timedelta(days=6)).strftime('%Y-%m-%d')
    cursor.execute('''
    SELECT SUM(carbon_emissions) as total_weekly FROM footprint_logs 
    WHERE user_id = ? AND date >= ? AND date <= ?
    ''', (uid, seven_days_ago, today_str))
    weekly_row = cursor.fetchone()
    weekly_emissions = weekly_row['total_weekly'] if weekly_row['total_weekly'] is not None else 0.0
    
    # 3. Monthly emissions
    thirty_days_ago = (datetime.date.today() - timedelta(days=29)).strftime('%Y-%m-%d')
    cursor.execute('''
    SELECT SUM(carbon_emissions) as total_monthly FROM footprint_logs 
    WHERE user_id = ? AND date >= ? AND date <= ?
    ''', (uid, thirty_days_ago, today_str))
    monthly_row = cursor.fetchone()
    monthly_emissions = monthly_row['total_monthly'] if monthly_row['total_monthly'] is not None else 0.0
    
    conn.close()

    # View Header
    st.markdown("""
        <div style="border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 24px;">
            <h1 style="font-size: 28px;">Environmental Dashboard</h1>
            <p style="color: #a5b1be; font-size: 14px; margin-top: 4px;">Track metrics and measure your carbon footprint savings.</p>
        </div>
    """, unsafe_allow_html=True)
    
    # KPI Grid
    col_today, col_weekly, col_monthly, col_goal = st.columns(4)
    col_today.metric("Today's Footprint", f"{today_emissions:.1f} kg CO₂")
    col_weekly.metric("Weekly Carbon Total", f"{weekly_emissions:.1f} kg CO₂")
    col_monthly.metric("Monthly Total", f"{monthly_emissions:.1f} kg CO₂")
    col_goal.metric("Daily Carbon Goal", f"{daily_goal:.1f} kg CO₂")
    
    # Progress Limit Bar
    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("Daily Goal Limit Tracker")
    
    percentage = 0
    if daily_goal > 0:
        percentage = min(int((today_emissions / daily_goal) * 100), 200)
    
    st.progress(min(percentage, 100) / 100)
    
    if percentage == 0:
        st.info("Log today's activities to check your emissions limit progress.")
    elif percentage <= 100:
        st.success(f"Nice! You are using {percentage}% of your limit. You have {max(daily_goal - today_emissions, 0.0):.1f} kg CO₂ remaining today.")
    else:
        st.warning(f"You have exceeded your daily goal limit by {today_emissions - daily_goal:.1f} kg CO₂. Consider taking sustainable options tomorrow!")

    # Charts section
    st.markdown("<br>", unsafe_allow_html=True)
    col_trend, col_pie = st.columns([2, 1])
    
    # Fetch data for charts
    conn = db.get_db_connection()
    cursor = conn.cursor()
    
    # 7 day trend data
    history = []
    for i in range(6, -1, -1):
        d = (datetime.date.today() - timedelta(days=i))
        d_str = d.strftime('%Y-%m-%d')
        cursor.execute('SELECT carbon_emissions FROM footprint_logs WHERE user_id = ? AND date = ?', (uid, d_str))
        hist_row = cursor.fetchone()
        history.append({
            'Date': d.strftime('%b %d'),
            'Emissions': hist_row['carbon_emissions'] if hist_row else 0.0
        })
    df_trend = pd.DataFrame(history)
    
    # Category breakdown data (last 30 days)
    cursor.execute('''
    SELECT transport_miles, transport_type, electricity_kwh, diet_type FROM footprint_logs 
    WHERE user_id = ? AND date >= ? AND date <= ?
    ''', (uid, thirty_days_ago, today_str))
    logs_30 = cursor.fetchall()
    
    t_sum = 0.0
    e_sum = 0.0
    d_sum = 0.0
    for l in logs_30:
        res = calculator.calculate_footprint(l['transport_miles'], l['transport_type'], l['electricity_kwh'], l['diet_type'])
        t_sum += res['transport']
        e_sum += res['electricity']
        d_sum += res['diet']
        
    breakdown_data = pd.DataFrame({
        'Category': ['Transportation', 'Electricity', 'Diet'],
        'Emissions': [t_sum, e_sum, d_sum]
    })
    
    # Recent logs list
    cursor.execute('''
    SELECT date, carbon_emissions FROM footprint_logs 
    WHERE user_id = ? ORDER BY date DESC LIMIT 5
    ''', (uid,))
    recent_rows = cursor.fetchall()
    conn.close()
    
    with col_trend:
        st.markdown("**Carbon Emissions Trend (Last 7 Days)**")
        trend_chart = alt.Chart(df_trend).mark_line(
            color='#05c46b', strokeWidth=3, interpolate='monotone'
        ).encode(
            x=alt.X('Date:N', sort=None),
            y=alt.Y('Emissions:Q', title="kg CO₂"),
            tooltip=['Date', 'Emissions']
        ).properties(height=280)
        
        # Add points
        points = trend_chart.mark_point(color='#05c46b', size=60)
        st.altair_chart(trend_chart + points, use_container_width=True)
        
    with col_pie:
        st.markdown("**Category Breakdown (Last 30 Days)**")
        if breakdown_data['Emissions'].sum() == 0:
            st.info("No emissions data recorded in the last 30 days to build a category breakdown.")
        else:
            pie_chart = alt.Chart(breakdown_data).mark_arc(innerRadius=50).encode(
                theta=alt.Theta(field="Emissions", type="quantitative"),
                color=alt.Color(field="Category", type="nominal", scale=alt.Scale(
                    domain=['Transportation', 'Electricity', 'Diet'],
                    range=['#00d2d3', '#ffd32a', '#05c46b']
                )),
                tooltip=['Category', 'Emissions']
            ).properties(height=280)
            st.altair_chart(pie_chart, use_container_width=True)
            
    # Recent Activity Section
    st.subheader("Recent Footprint Logs")
    if len(recent_rows) == 0:
        st.caption("No daily carbon records logged yet. Go to 'Log Footprint' to log your first data!")
    else:
        recent_list = []
        for r in recent_rows:
            status = "✅ Under Goal Limit" if r['carbon_emissions'] <= daily_goal else "⚠️ Over Target Limit"
            recent_list.append({
                "Date": r['date'],
                "Calculated Footprint (kg CO₂)": f"{r['carbon_emissions']:.2f}",
                "Goal Status": status
            })
        st.dataframe(pd.DataFrame(recent_list), use_container_width=True, hide_index=True)

# ================= ROUTINE: LOG FOOTPRINT =================
def render_log_footprint():
    uid = st.session_state.user_id
    
    st.markdown("""
        <div style="border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 24px;">
            <h1 style="font-size: 28px;">Log Footprint</h1>
            <p style="color: #a5b1be; font-size: 14px; margin-top: 4px;">Update daily transportation, home electricity usage, and diet styles.</p>
        </div>
    """, unsafe_allow_html=True)
    
    col_inputs, col_live = st.columns([2, 1])
    
    with col_inputs:
        with st.form("footprint_form"):
            # Step 1: Transport
            st.markdown("##### 🚗 Step 1: Transportation habits")
            trans_mode = st.selectbox(
                "Transportation Mode",
                options=[
                    ("Active Transit (Walk/Bike)", "active"),
                    ("Gasoline Vehicle", "gasoline_car"),
                    ("Electric Vehicle", "electric_car"),
                    ("Public Transit (Bus/Subway)", "public_transit"),
                    ("Aviation (Flight)", "flight")
                ],
                format_func=lambda x: x[0],
                key="t_type_input"
            )
            
            trans_miles = st.slider("Daily Distance (Miles)", min_value=0, max_value=200, value=0, key="t_miles_input")
            
            st.markdown("---")
            
            # Step 2: Utilities
            st.markdown("##### ⚡ Step 2: Home utility usage")
            elec_kwh = st.slider("Daily Electricity Usage (kWh)", min_value=0.0, max_value=50.0, value=0.0, step=0.5, key="e_kwh_input")
            st.caption("Average household uses approximately 28 kWh per day.")
            
            st.markdown("---")
            
            # Step 3: Diet
            st.markdown("##### 🥗 Step 3: Diet preference")
            diet_type = st.radio(
                "Diet Category",
                options=[
                    ("Vegan (2.9 kg CO₂/day)", "vegan"),
                    ("Vegetarian (3.8 kg CO₂/day)", "vegetarian"),
                    ("Average (5.6 kg CO₂/day)", "average"),
                    ("Meat Heavy (7.2 kg CO₂/day)", "meat_heavy")
                ],
                format_func=lambda x: x[0],
                index=2,
                key="d_type_input"
            )
            
            st.markdown("---")
            
            # Step 4: Date
            log_date = st.date_input("Log Entry Date", value=datetime.date.today(), key="date_input")
            
            submit = st.form_submit_button("Save Daily Log", use_container_width=True, type="primary")
            
            if submit:
                # Backend calculation
                co2_breakdown = calculator.calculate_footprint(
                    trans_miles, trans_mode[1], elec_kwh, diet_type[1]
                )
                carbon_total = co2_breakdown['total']
                date_str = log_date.strftime('%Y-%m-%d')
                
                conn = db.get_db_connection()
                cursor = conn.cursor()
                try:
                    cursor.execute('''
                    INSERT INTO footprint_logs (user_id, date, transport_miles, transport_type, electricity_kwh, diet_type, carbon_emissions)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(user_id, date) DO UPDATE SET
                        transport_miles = excluded.transport_miles,
                        transport_type = excluded.transport_type,
                        electricity_kwh = excluded.electricity_kwh,
                        diet_type = excluded.diet_type,
                        carbon_emissions = excluded.carbon_emissions
                    ''', (uid, date_str, float(trans_miles), trans_mode[1], float(elec_kwh), diet_type[1], carbon_total))
                    conn.commit()
                    
                    st.toast("Daily footprint logged successfully!")
                    
                    # Unlock achievements check
                    newly_unlocked = db.check_and_unlock_achievements(uid, conn)
                    conn.close()
                    
                    # Process badges celebratory popup
                    process_achievements_unlocks(newly_unlocked)
                except Exception as e:
                    conn.close()
                    st.error(f"Error saving log to database: {e}")
                    
    with col_live:
        # Live Estimation Widget running client-side calculations
        # Grabbing session values dynamically
        t_m = st.session_state.t_miles_input if "t_miles_input" in st.session_state else 0
        t_key = st.session_state.t_type_input[1] if "t_type_input" in st.session_state else "active"
        e_k = st.session_state.e_kwh_input if "e_kwh_input" in st.session_state else 0.0
        d_k = st.session_state.d_type_input[1] if "d_type_input" in st.session_state else "average"
        
        # Mapping factors
        transportFactors = {'gasoline_car': 0.411, 'electric_car': 0.11, 'public_transit': 0.14, 'flight': 0.24, 'active': 0.0}
        elecFactor = 0.390
        dietFactors = {'vegan': 2.9, 'vegetarian': 3.8, 'average': 5.6, 'meat_heavy': 7.2}
        
        t_co2 = t_m * transportFactors.get(t_key, 0.0)
        e_co2 = e_k * elecFactor
        d_co2 = dietFactors.get(d_k, 5.6)
        total_co2 = t_co2 + e_co2 + d_co2
        
        st.markdown(f"""
            <div class="live-widget">
                <div style="font-size: 11px; font-weight:700; color:#00d2d3; letter-spacing:0.8px; margin-bottom:8px;">REAL-TIME ESTIMATION</div>
                <h3 style="margin-top:0px;">Calculated Footprint</h3>
                <div class="live-counter-val">{total_co2:.2f} <span class="live-counter-unit">kg CO₂</span></div>
                <hr style="border:none; border-top:1px solid rgba(255,255,255,0.08); margin:16px 0;">
                <div style="display:flex; justify-content:space-between; font-size:13px; color:#a5b1be; margin-bottom:8px;">
                    <span>🚗 Transportation</span>
                    <span style="font-weight:600; color:white;">{t_co2:.2f} kg</span>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:13px; color:#a5b1be; margin-bottom:8px;">
                    <span>⚡ Electricity</span>
                    <span style="font-weight:600; color:white;">{e_co2:.2f} kg</span>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:13px; color:#a5b1be;">
                    <span>🥗 Diet Style</span>
                    <span style="font-weight:600; color:white;">{d_co2:.2f} kg</span>
                </div>
            </div>
        """, unsafe_allow_html=True)

# ================= ROUTINE: AI RECOMMENDATIONS =================
def render_recommendations():
    uid = st.session_state.user_id
    
    st.markdown("""
        <div style="border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 24px;">
            <h1 style="font-size: 28px;">Gemini AI Recommendations</h1>
            <p style="color: #a5b1be; font-size: 14px; margin-top: 4px;">Tailored tips generated by Gemini AI to help lower your daily footprint.</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Load stats to submit if forced regeneration is triggered
    conn = db.get_db_connection()
    cursor = conn.cursor()
    
    # Extract stats
    thirty_days_ago = (datetime.date.today() - timedelta(days=29)).strftime('%Y-%m-%d')
    cursor.execute('''
    SELECT transport_miles, transport_type, electricity_kwh, diet_type, carbon_emissions 
    FROM footprint_logs WHERE user_id = ? AND date >= ?
    ''', (uid, thirty_days_ago))
    logs = cursor.fetchall()
    
    avg_transport = 0.0
    avg_elec = 0.0
    trans_types = {}
    diet_types = {}
    avg_emissions = 0.0
    
    if logs:
        for l in logs:
            avg_transport += l['transport_miles']
            avg_elec += l['electricity_kwh']
            avg_emissions += l['carbon_emissions']
            tt = l['transport_type']
            trans_types[tt] = trans_types.get(tt, 0) + 1
            dt = l['diet_type']
            diet_types[dt] = diet_types.get(dt, 0) + 1
        n = len(logs)
        avg_transport /= n
        avg_elec /= n
        avg_emissions /= n
        pred_trans = max(trans_types, key=trans_types.get) if trans_types else 'active'
        pred_diet = max(diet_types, key=diet_types.get) if diet_types else 'average'
    else:
        pred_trans = 'active'
        pred_diet = 'average'
        
    cursor.execute('SELECT daily_goal FROM users WHERE id = ?', (uid,))
    user_row = cursor.fetchone()
    daily_goal = user_row['daily_goal'] if user_row else 20.0
    
    stats = {
        'avg_transport_miles': avg_transport,
        'avg_electricity_kwh': avg_elec,
        'predominant_transport_type': pred_trans,
        'predominant_diet_type': pred_diet,
        'avg_emissions': avg_emissions,
        'daily_goal': daily_goal
    }
    
    # Actions row
    col_info, col_btn = st.columns([3, 1])
    with col_btn:
        refresh = st.button("Refresh AI Recommendations", use_container_width=True, type="secondary")
        if refresh:
            with st.spinner("Analyzing statistics and contacting Gemini AI..."):
                cursor.execute('DELETE FROM recommendations WHERE user_id = ? AND completed = 0', (uid,))
                new_recs = gemini_service.generate_recommendations(stats)
                for r in new_recs:
                    cursor.execute('''
                    INSERT INTO recommendations (user_id, category, suggestion, completed)
                    VALUES (?, ?, ?, 0)
                    ''', (uid, r['category'], r['suggestion']))
                conn.commit()
                st.toast("Regenerated 3 fresh recommendations!")
                
    # Read current active recommendations
    cursor.execute('SELECT id, category, suggestion, completed FROM recommendations WHERE user_id = ? AND completed = 0 ORDER BY id DESC', (uid,))
    recs = cursor.fetchall()
    
    # Auto-generate on load if list is empty
    if len(recs) == 0:
        with st.spinner("Initializing first set of custom eco recommendations..."):
            new_recs = gemini_service.generate_recommendations(stats)
            for r in new_recs:
                cursor.execute('''
                INSERT INTO recommendations (user_id, category, suggestion, completed)
                VALUES (?, ?, ?, 0)
                ''', (uid, r['category'], r['suggestion']))
            conn.commit()
            cursor.execute('SELECT id, category, suggestion, completed FROM recommendations WHERE user_id = ? AND completed = 0 ORDER BY id DESC', (uid,))
            recs = cursor.fetchall()
            
    conn.close()
    
    # Render recommendations checklist
    st.markdown("### Actionable Checklist")
    st.caption("Check a recommendation off once you have implemented the change today!")
    
    for r in recs:
        rid = r['id']
        category = r['category']
        suggestion = r['suggestion']
        
        # Format label with emoji
        emoji = "🚗" if category == "transportation" else "⚡" if category == "electricity" else "🥗"
        cat_class = "badge-trans" if category == "transportation" else "badge-elec" if category == "electricity" else "badge-diet"
        
        col_card, col_check = st.columns([8, 1])
        with col_card:
            st.markdown(f"""
                <div class="rec-card-style">
                    <div style="display:flex; align-items:center;">
                        <span class="rec-category-badge {cat_class}">{emoji} {category}</span>
                        <span style="font-weight:500; font-size:14px;">{suggestion}</span>
                    </div>
                </div>
            """, unsafe_allow_html=True)
        with col_check:
            # Custom styled complete action button
            complete = st.button("Complete", key=f"rec_complete_{rid}", use_container_width=True, type="primary")
            if complete:
                conn = db.get_db_connection()
                cursor = conn.cursor()
                cursor.execute('UPDATE recommendations SET completed = 1 WHERE id = ?', (rid,))
                conn.commit()
                
                st.toast("Task completed! Eco progress saved.")
                
                # Check achievements unlock
                newly_unlocked = db.check_and_unlock_achievements(uid, conn)
                conn.close()
                process_achievements_unlocks(newly_unlocked)
                st.rerun()

# ================= ROUTINE: ACHIEVEMENTS =================
def render_achievements():
    uid = st.session_state.user_id
    
    st.markdown("""
        <div style="border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 24px;">
            <h1 style="font-size: 28px;">Milestones & Achievements</h1>
            <p style="color: #a5b1be; font-size: 14px; margin-top: 4px;">Earn badges as you adopt sustainable carbon-reducing actions.</p>
        </div>
    """, unsafe_allow_html=True)
    
    conn = db.get_db_connection()
    cursor = conn.cursor()
    
    # Fetch all achievements
    cursor.execute('SELECT id, key, name, description, badge_icon FROM achievements')
    all_ach = cursor.fetchall()
    
    # Fetch unlocked achievements
    cursor.execute('SELECT achievement_id, unlocked_at FROM user_achievements WHERE user_id = ?', (uid,))
    unlocked_rows = cursor.fetchall()
    unlocked_map = {row['achievement_id']: row['unlocked_at'] for row in unlocked_rows}
    
    conn.close()
    
    # Render badges grid using st.columns
    cols = st.columns(3)
    
    for idx, ach in enumerate(all_ach):
        aid = ach['id']
        is_unlocked = aid in unlocked_map
        badge_style = "badge-unlocked" if is_unlocked else "badge-locked"
        status_tag = f"<span style='color: #05c46b; font-size:9px; font-weight:700; text-transform:uppercase;'>Unlocked</span>" if is_unlocked else f"<span style='color: #6f7e8f; font-size:9px; font-weight:700; text-transform:uppercase;'>Locked</span>"
        
        with cols[idx % 3]:
            st.markdown(f"""
                <div class="badge-card {badge_style}">
                    <div class="badge-icon-lg">{ach['badge_icon']}</div>
                    <div style="display:flex; flex-direction:column; gap:2px; min-width:0;">
                        {status_tag}
                        <h4 style="margin: 0; font-size: 15px; color: white;">{ach['name']}</h4>
                        <p style="margin: 0; font-size: 11px; color: #a5b1be; line-height:1.3;">{ach['description']}</p>
                    </div>
                </div>
            """, unsafe_allow_html=True)

# ================= ROUTINE: SETTINGS =================
def render_settings():
    uid = st.session_state.user_id
    
    st.markdown("""
        <div style="border-bottom: 1px solid rgba(255,255,255,0.08); padding-bottom: 12px; margin-bottom: 24px;">
            <h1 style="font-size: 28px;">Account Settings</h1>
            <p style="color: #a5b1be; font-size: 14px; margin-top: 4px;">Update password goals, emails, or credentials.</p>
        </div>
    """, unsafe_allow_html=True)
    
    conn = db.get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT username, email, daily_goal FROM users WHERE id = ?', (uid,))
    user = cursor.fetchone()
    conn.close()
    
    col_form, col_pad = st.columns([1.5, 1])
    
    with col_form:
        with st.form("settings_form"):
            st.text_input("Username (Read-only)", value=user['username'], disabled=True)
            email = st.text_input("Email Address", value=user['email'])
            goal = st.number_input("Daily Target Carbon Goal (kg CO₂)", min_value=1.0, max_value=100.0, value=float(user['daily_goal']), step=0.5)
            password = st.text_input("New Password (Leave blank to keep current)", type="password")
            
            submit = st.form_submit_button("Save Settings", type="primary")
            
            if submit:
                if not email:
                    st.error("Email address cannot be empty.")
                else:
                    conn = db.get_db_connection()
                    cursor = conn.cursor()
                    
                    # Verify email unique
                    cursor.execute('SELECT id FROM users WHERE email = ? AND id != ?', (email.strip(), uid))
                    if cursor.fetchone():
                        st.error("Email is already registered by another account.")
                        conn.close()
                    else:
                        try:
                            if password:
                                pw_hash = generate_password_hash(password)
                                cursor.execute('''
                                UPDATE users SET email = ?, daily_goal = ?, password_hash = ? WHERE id = ?
                                ''', (email.strip(), float(goal), pw_hash, uid))
                            else:
                                cursor.execute('''
                                UPDATE users SET email = ?, daily_goal = ? WHERE id = ?
                                ''', (email.strip(), float(goal), uid))
                            conn.commit()
                            conn.close()
                            
                            st.toast("Settings updated successfully!")
                            st.rerun()
                        except Exception as e:
                            conn.close()
                            st.error(f"Failed to save settings: {e}")

# ================= RUN OR RENDER APP =================
if st.session_state.user_id is None:
    show_auth_page()
else:
    show_app_page()
