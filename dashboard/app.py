"""
app.py — Streamlit Dashboard for MediCore NL2SQL Platform
Premium UI Version: Glassmorphism + Groq + Supabase
"""
import os
import sys
import traceback
import pandas as pd
import plotly.express as px
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from agents.orchestrator import run_pipeline
from core.database import execute_query, execute_action

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="MediCore AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS (Premium Glassmorphism) ────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

:root {
    --glass-bg: rgba(255, 255, 255, 0.03);
    --glass-border: rgba(255, 255, 255, 0.1);
    --accent: #4f8ef7;
    --accent-glow: rgba(79, 142, 247, 0.3);
}

html, body, [class*="css"] {
    font-family: 'Outfit', sans-serif;
    color: #e2e8f0;
}

.stApp {
    background: radial-gradient(circle at top right, #1a1f35, #0f111a);
}

/* Glass Cards */
.glass-card {
    background: var(--glass-bg);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid var(--glass-border);
    border-radius: 16px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
}

.metric-card {
    background: linear-gradient(135deg, rgba(79, 142, 247, 0.1), rgba(0, 0, 0, 0));
    border-left: 4px solid var(--accent);
    padding: 1rem;
}

.insight-box {
    background: rgba(79, 142, 247, 0.05);
    border: 1px dashed var(--accent);
    border-radius: 12px;
    padding: 1.2rem;
    margin: 1rem 0;
    color: #cbd5e1;
}

.sql-box {
    background: #000;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 1rem;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 0.85rem;
    color: #38bdf8;
}

/* Custom Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 10px;
    background-color: transparent;
}
.stTabs [data-baseweb="tab"] {
    background-color: var(--glass-bg);
    border: 1px solid var(--glass-border);
    border-radius: 20px;
    color: #94a3b8;
    padding: 8px 24px;
}
.stTabs [aria-selected="true"] {
    background-color: var(--accent) !important;
    color: white !important;
    box-shadow: 0 0 15px var(--accent-glow);
}

/* Sidebar Customization */
[data-testid="stSidebar"] {
    background-color: rgba(15, 17, 26, 0.8);
    backdrop-filter: blur(10px);
    border-right: 1px solid var(--glass-border);
}

/* Buttons */
.stButton > button {
    background: linear-gradient(90deg, #3b82f6, #2563eb);
    color: white;
    border-radius: 12px;
    border: none;
    padding: 0.6rem 2rem;
    font-weight: 600;
    transition: all 0.3s ease;
}
.stButton > button:hover {
    box-shadow: 0 0 20px var(--accent-glow);
    transform: translateY(-2px);
}
</style>
""", unsafe_allow_html=True)

# ── Sidebar Branding ─────────────────────────────────────────
with st.sidebar:
    logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "medicore_logo.png")
    if os.path.exists(logo_path):
        st.image(logo_path, use_container_width=True)
    else:
        st.title("🏥 MediCore AI")
    
    st.markdown("---")
    st.markdown("### Knowledge Base")
    if st.button("🔄 Refresh Index", use_container_width=True):
        from core.rag_engine import build_index
        with st.spinner("Rebuilding knowledge index..."):
            build_index()
        st.success("Knowledge Base Refreshed!")
    st.markdown("---")
    st.markdown("### Navigation")
    st.markdown("💡 Use the tabs above to switch views.")
    st.markdown("---")
    st.markdown("#### MediCore Intelligence v1.0")


# ── Main Content Wrapper ──────────────────────────────────────
try:
    # ── Header ───────────────────────────────────────────────────
    st.title("MediCore Intelligence Platform")
    st.markdown("#### High-Performance Multi-Agent NL2SQL Service")

    # ── Top Stats Bar ─────────────────────────────────────────────
    s1, s2, s3, s4 = st.columns(4)
    with s1:
        st.markdown('<div class="glass-card metric-card"><h6>TOTAL APPOINTMENTS</h6><h3>942</h3></div>', unsafe_allow_html=True)
    with s2:
        st.markdown('<div class="glass-card metric-card"><h6>ACTIVE DOCTORS</h6><h3>42</h3></div>', unsafe_allow_html=True)
    with s3:
        st.markdown('<div class="glass-card metric-card"><h6>REVENUE (MTD)</h6><h3>LKR 14.2M</h3></div>', unsafe_allow_html=True)
    with s4:
        st.markdown('<div class="glass-card metric-card"><h6>NO-SHOW RATE</h6><h3>8.4%</h3></div>', unsafe_allow_html=True)

    # ── Main Tabs ────────────────────────────────────────────────
    tab_chat, tab_dashboard, tab_reg = st.tabs(["💬 AI Assistant", "📊 Strategic Insights", "📝 Patient Registration"])

    # ── Plotly Helper ────────────────────────────────────────────
    CHART_COLORS = ["#3b82f6", "#10b981", "#ec4899", "#f59e0b", "#8b5cf6", "#f97316"]

    def make_chart(chart_spec: dict, rows: list[dict]):
        if not rows or chart_spec.get("type") == "table": return None
        df = pd.DataFrame(rows)
        ctype = chart_spec.get("type", "bar")
        x_col = chart_spec.get("x_col", df.columns[0] if len(df.columns) > 0 else None)
        y_col = chart_spec.get("y_col", df.columns[1] if len(df.columns) > 1 else None)
        title = chart_spec.get("title", "Results")
        if y_col and y_col in df.columns:
            df[y_col] = pd.to_numeric(df[y_col], errors="coerce")

        template = "plotly_dark"
        try:
            if ctype == "line":
                fig = px.line(df, x=x_col, y=y_col, title=title, template=template, color_discrete_sequence=CHART_COLORS, markers=True)
            elif ctype == "pie":
                fig = px.pie(df, names=x_col, values=y_col, title=title, template=template, color_discrete_sequence=CHART_COLORS)
            else: # bar
                fig = px.bar(df, x=x_col, y=y_col, title=title, template=template, color_discrete_sequence=CHART_COLORS, text_auto=True)

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_family="Outfit",
                margin=dict(l=20, r=20, t=60, b=20),
            )
            return fig
        except: return None

    # ═══════════════════════════════════════════════════════════════
    # TAB 1 — AI ASSISTANT
    # ═══════════════════════════════════════════════════════════════
    with tab_chat:
        with st.container():
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("What would you like to know about hospital data?")
        
            # Pull value from trigger if it exists
            default_val = st.session_state.get("nl_input_trigger", "")
            # Clear the trigger after using it
            if "nl_input_trigger" in st.session_state:
                 del st.session_state["nl_input_trigger"]

            user_question = st.text_input("Ask a question...", value=default_val, placeholder="e.g. Which department generated the most revenue last month?", label_visibility="collapsed", key="nl_input")
            
            # Auto-submit logic for example buttons
            do_search = st.button("Generate Insight ✨", use_container_width=True)
            if st.session_state.get("auto_submit"):
                do_search = True
                del st.session_state["auto_submit"]

            if do_search:
                if user_question.strip():
                    with st.spinner("🤖 Orchestrating agents..."):
                        result = run_pipeline(user_question.strip())
                    
                    # Trace Results Header
                    c1, c2, c3 = st.columns(3)
                    with c1: st.info(f"⏱ Latency: {result.latency_ms}ms")
                    with c2: st.info(f"🎯 Intent: {result.intent}")
                    with c3: st.success("✅ Trace Logged")

                    if result.success:
                        # SQL Expander (hide for RAG queries)
                        if result.sql:
                            with st.expander("🛠 Generated SQL Query", expanded=False):
                                st.code(result.sql, language="sql")
                        
                        # Visualization
                        fig = make_chart(result.chart_spec, result.rows)
                        if fig:
                            st.plotly_chart(fig, use_container_width=True)
                        
                        # AI Insight
                        st.markdown(f'<div class="insight-box">✨ <b>AI Analysis:</b><br>{result.insight}</div>', unsafe_allow_html=True)
                        
                        # Data Table
                        if result.rows:
                            st.markdown("###### Detailed Data")
                            st.dataframe(pd.DataFrame(result.rows), use_container_width=True, hide_index=True)
                    else:
                        st.warning(result.fallback_message or result.error)
            st.markdown('</div>', unsafe_allow_html=True)

        # Examples
        st.markdown("##### 💡 Popular Queries")
        ex_cols = st.columns(4)
        examples = [
            "Top 5 Revenue Departments 2024", 
            "Total Billing by Payment Method", 
            "Most Common Diagnoses in 2024", 
            "List Specialists in Cardiology"
        ]
        for i, ex in enumerate(examples):
            with ex_cols[i % 4]:
                if st.button(ex, key=f"ex_{i}", use_container_width=True):
                    st.session_state["nl_input_trigger"] = ex
                    st.session_state["auto_submit"] = True
                    st.rerun()

    # ═══════════════════════════════════════════════════════════════
    # TAB 2 — DASHBOARD
    # ═══════════════════════════════════════════════════════════════
    with tab_dashboard:
        st.markdown("### Strategic Analytics Dashboard")
        
        col1, col2 = st.columns(2)
        
        # ── Revenue Panel ──
        with col1:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("💰 Monthly Revenue")
            try:
                with st.spinner("Loading Revenue..."):
                    rev_rows = execute_query("SELECT TO_CHAR(invoice_date, 'YYYY-MM') as month, SUM(net_amount) as revenue FROM billing_invoices GROUP BY month ORDER BY month")
                    if rev_rows:
                        rev_df = pd.DataFrame(rev_rows)
                        fig_rev = px.area(rev_df, x="month", y="revenue", template="plotly_dark", color_discrete_sequence=[CHART_COLORS[0]])
                        fig_rev.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                        st.plotly_chart(fig_rev, use_container_width=True)
                    else: st.write("No revenue data available.")
            except Exception as e: st.error(f"Error: {e}")
            st.markdown('</div>', unsafe_allow_html=True)

        # ── Diagnosis Panel ──
        with col2:
            st.markdown('<div class="glass-card">', unsafe_allow_html=True)
            st.subheader("🩺 Clinical Burden")
            try:
                with st.spinner("Loading Clinical Stats..."):
                    diag_rows = execute_query("SELECT diagnosis_name, COUNT(*) as count FROM diagnoses GROUP BY diagnosis_name ORDER BY count DESC LIMIT 5")
                    if diag_rows:
                        diag_df = pd.DataFrame(diag_rows)
                        fig_diag = px.bar(diag_df, y="diagnosis_name", x="count", orientation="h", template="plotly_dark", color_discrete_sequence=[CHART_COLORS[1]])
                        fig_diag.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", yaxis={'categoryorder':'total ascending'})
                        st.plotly_chart(fig_diag, use_container_width=True)
                    else: st.write("No clinical data available.")
            except Exception as e: st.error(f"Error: {e}")
            st.markdown('</div>', unsafe_allow_html=True)

        # ── Load Panel ──
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("👨‍⚕️ Provider Performance")
        try:
            with st.spinner("Loading Provider Stats..."):
                load_rows = execute_query("""
                    SELECT d.first_name || ' ' || d.last_name as doctor, COUNT(a.appointment_id) as load
                    FROM doctors d JOIN appointments a ON d.doctor_id = a.doctor_id
                    GROUP BY doctor ORDER BY load DESC LIMIT 10
                """)
                if load_rows:
                    load_df = pd.DataFrame(load_rows)
                    fig_load = px.bar(load_df, x="doctor", y="load", template="plotly_dark", color_discrete_sequence=[CHART_COLORS[4]])
                    fig_load.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
                    st.plotly_chart(fig_load, use_container_width=True)
                else: st.write("No provider data available.")
        except Exception as e: st.error(f"Error: {e}")
        st.markdown('</div>', unsafe_allow_html=True)

    # ═══════════════════════════════════════════════════════════════
    # TAB 3 — PATIENT REGISTRATION
    # ═══════════════════════════════════════════════════════════════
    with tab_reg:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.subheader("New Patient Enrollment")
        st.info("💡 Official registration for patients who have never visited MediCore before.")
        
        with st.form("reg_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                f_name = st.text_input("First Name")
                l_name = st.text_input("Last Name")
                dob = st.date_input("Date of Birth", value=datetime(1990,1,1), min_value=datetime(1920,1,1))
            with c2:
                gender = st.selectbox("Gender", ["Male", "Female", "Other"])
                phone = st.text_input("Contact Number")
            
            address = st.text_area("Home Address")
            
            submitted = st.form_submit_button("Register Patient", use_container_width=True)
            
            if submitted:
                if f_name and l_name and phone:
                    # 1. Duplicate check (by phone)
                    existing = execute_query(f"SELECT patient_id FROM patients WHERE phone = '{phone}' LIMIT 1")
                    if existing:
                        st.warning(f"⚠️ A patient with phone number {phone} is already registered (ID: {existing[0]['patient_id']}).")
                    else:
                        # 2. Manual ID calculation to bypass sequence issues
                        try:
                            max_res = execute_query("SELECT MAX(patient_id) as max_id FROM patients")
                            next_id = (max_res[0]['max_id'] or 0) + 1
                            
                            sql = f"""
                                INSERT INTO patients (patient_id, first_name, last_name, dob, gender, phone, address)
                                VALUES ({next_id}, '{f_name}', '{l_name}', '{dob}', '{gender}', '{phone}', '{address}')
                            """
                            if execute_action(sql):
                                st.success(f"🎉 Patient {f_name} {l_name} registered successfully (ID: {next_id})!")
                                st.balloons()
                            else:
                                st.error("Failed to register patient. Please check your data.")
                        except Exception as e:
                            st.error(f"Error generating ID: {e}")
                else:
                    st.warning("Please fill in First Name, Last Name, and Phone Number.")
        st.markdown('</div>', unsafe_allow_html=True)

except Exception as e:
    st.error(f"🚨 Critical System Error: {e}")
    print(f"CRASH DETECTED: {e}")
    traceback.print_exc()

st.divider()
st.caption("MediCore Intelligence v1.0 · Secured by Supabase Row Level Security · Optimized with Groq Llama 3.3")
