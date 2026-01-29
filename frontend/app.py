"""Professional minimalistic Streamlit frontend with database discovery."""
import streamlit as st
import requests
import pandas as pd
import os
from dotenv import load_dotenv
import plotly.express as px
import plotly.graph_objects as go

# Load environment variables
load_dotenv()

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="Universal Database Explorer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Enhanced CSS with theme support
theme_bg = "linear-gradient(135deg, #1e293b 0%, #0f172a 100%)" if st.session_state.get("dark_mode", False) else "linear-gradient(135deg, #667eea 0%, #764ba2 100%)"
card_bg = "rgba(30, 41, 59, 0.98)" if st.session_state.get("dark_mode", False) else "rgba(255, 255, 255, 0.98)"
card_text = "#e2e8f0" if st.session_state.get("dark_mode", False) else "#1f2937"
card_text_secondary = "#94a3b8" if st.session_state.get("dark_mode", False) else "#4b5563"

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');
    
    * {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    
    /* Main background with animated gradient */
    .main {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%);
        background-size: 400% 400%;
        animation: gradientShift 15s ease infinite;
        padding: 1rem 2rem;
    }}
    
    @keyframes gradientShift {{
        0% {{ background-position: 0% 50%; }}
        50% {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}
    
    /* Glassmorphism card design */
    .card {{
        background: rgba(255, 255, 255, 0.95);
        backdrop-filter: blur(10px);
        border-radius: 16px;
        padding: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        margin-bottom: 1.5rem;
        border: 1px solid rgba(255,255,255,0.3);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }}
    
    .card:hover {{
        transform: translateY(-4px);
        box-shadow: 0 12px 40px rgba(0,0,0,0.15);
    }}
    
    .card h3 {{
        color: #1f2937;
        margin-bottom: 1rem;
        font-weight: 700;
    }}
    
    .card p {{
        color: #6b7280;
        line-height: 1.6;
    }}
    
    /* Header with gradient text */
    .header {{
        background: rgba(255, 255, 255, 0.98);
        backdrop-filter: blur(10px);
        padding: 2.5rem;
        border-radius: 20px;
        margin-bottom: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        border: 1px solid rgba(255,255,255,0.3);
    }}
    
    .header h1 {{
        font-size: 2.5rem;
        font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        letter-spacing: -0.5px;
    }}
    
    .header p {{
        color: #6b7280;
        font-size: 1.1rem;
        margin: 0.5rem 0 0 0;
    }}
    
    /* Status badge with pulse animation */
    .status-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        padding: 0.625rem 1.25rem;
        border-radius: 8px;
        font-size: 0.875rem;
        font-weight: 600;
        animation: pulse 2s ease-in-out infinite;
    }}
    
    @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.8; }}
    }}
    
    .status-connected {{
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
    }}
    
    .status-disconnected {{
        background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
        color: white;
    }}
    
    /* Response card with modern design */
    .response-card {{
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border-left: 5px solid #3b82f6;
        border-radius: 12px;
        padding: 2rem;
        margin: 1.5rem 0;
        color: #1e3a8a;
        box-shadow: 0 4px 16px rgba(59, 130, 246, 0.15);
        font-size: 1.05rem;
        line-height: 1.7;
    }}
    
    /* Chart type selector */
    .chart-selector {{
        background: rgba(255, 255, 255, 0.95);
        border-radius: 12px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 4px 16px rgba(0,0,0,0.1);
    }}
    
    /* Suggested question cards */
    .suggestion-card {{
        background: rgba(255, 255, 255, 0.95);
        border-radius: 12px;
        padding: 1.25rem;
        margin: 0.75rem 0;
        border-left: 4px solid #667eea;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    }}
    
    .suggestion-card:hover {{
        transform: translateX(8px);
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.2);
        border-left-width: 6px;
    }}
    
    /* Buttons with modern gradient */
    .stButton > button {{
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 16px rgba(102, 126, 234, 0.3);
    }}
    
    .stButton > button:hover {{
        transform: translateY(-3px);
        box-shadow: 0 8px 24px rgba(102, 126, 234, 0.4);
    }}
    
    /* Input fields with focus effect */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {{
        border-radius: 10px;
        border: 2px solid #e5e7eb;
        background: white;
        color: #1f2937;
        padding: 0.75rem 1rem;
        font-size: 1rem;
        transition: all 0.3s ease;
    }}
    
    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {{
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }}
    
    /* Radio buttons for chart selection */
    .stRadio > div {{
        background: rgba(255, 255, 255, 0.95);
        border-radius: 10px;
        padding: 1rem;
    }}
    
    /* Dataframe styling */
    .stDataFrame {{
        background: white;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 4px 16px rgba(0,0,0,0.08);
    }}
    
    /* Remove default padding */
    .block-container {{
        padding-top: 2rem;
        padding-bottom: 2rem;
    }}
    
    /* Expander styling */
    .streamlit-expanderHeader {{
        background: rgba(255, 255, 255, 0.95);
        border-radius: 8px;
        font-weight: 600;
        color: #1f2937;
        border: 1px solid #e5e7eb;
    }}
</style>
""", unsafe_allow_html=True)



# Initialize session state
if "connection_id" not in st.session_state:
    st.session_state.connection_id = None
if "connected" not in st.session_state:
    st.session_state.connected = False
if "db_info" not in st.session_state:
    st.session_state.db_info = {}
if "schema" not in st.session_state:
    st.session_state.schema = None
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False
if "show_visualization" not in st.session_state:
    st.session_state.show_visualization = False
if "show_viz_prompt" not in st.session_state:
    st.session_state.show_viz_prompt = True
if "viz_results" not in st.session_state:
    st.session_state.viz_results = None
if "query_history" not in st.session_state:
    st.session_state.query_history = []
if "show_dashboard" not in st.session_state:
    st.session_state.show_dashboard = False
if "dashboard_layout" not in st.session_state:
    st.session_state.dashboard_layout = "auto"


def connect_to_database(connection_string, name=None):
    """Connect to a database."""
    try:
        response = requests.post(
            f"{BACKEND_URL}/connect",
            json={"connection_string": connection_string, "name": name}
        )
        if response.status_code == 200:
            data = response.json()
            st.session_state.connection_id = data["connection_id"]
            st.session_state.connected = True
            st.session_state.db_info = data
            # Fetch schema
            fetch_schema()
            return True, data
        else:
            return False, None
    except Exception as e:
        return False, None


def disconnect_from_database():
    """Disconnect from database."""
    if st.session_state.connection_id:
        try:
            requests.delete(f"{BACKEND_URL}/disconnect/{st.session_state.connection_id}")
        except:
            pass
    st.session_state.connection_id = None
    st.session_state.connected = False
    st.session_state.db_info = {}
    st.session_state.schema = None


def fetch_schema():
    """Fetch database schema."""
    if st.session_state.connection_id:
        try:
            response = requests.get(f"{BACKEND_URL}/schema/{st.session_state.connection_id}")
            if response.status_code == 200:
                st.session_state.schema = response.json()
        except Exception as e:
            st.error(f"Failed to fetch schema: {str(e)}")


def execute_query(query):
    """Execute a natural language query."""
    try:
        response = requests.post(
            f"{BACKEND_URL}/query",
            json={
                "query": query,
                "connection_id": st.session_state.connection_id
            }
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "error": response.json().get("detail", "Query failed")}
    except Exception as e:
        return {"success": False, "error": str(e)}


# Header
st.markdown("""
<div class="header">
    <h1>🔍 Universal Database Explorer</h1>
    <p>Connect to any database and explore with natural language</p>
</div>
""", unsafe_allow_html=True)

# Theme toggle
col1, col2 = st.columns([6, 1])
with col2:
    theme_icon = "🌙" if not st.session_state.dark_mode else "☀️"
    if st.button(f"{theme_icon} Theme", key="theme_toggle"):
        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()

# Main content
if not st.session_state.connected:
    # Connection screen
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("### Connect to Your Database")
        
        db_type = st.selectbox(
            "Database Type",
            ["SQLite", "PostgreSQL", "MySQL", "MongoDB"],
            help="Select your database type"
        )
        
        # Toggle between form and URI input
        use_form = st.toggle("Use Connection Form (Easy)", value=True, help="Toggle off to enter URI manually")
        
        connection_string = ""
        
        if use_form:
            # Form builder mode
            # SQLite - simple file path
            if db_type == "SQLite":
                st.info("💡 Example: `./sample.db` or `C:/path/to/database.db`")
                db_path = st.text_input(
                    "Database File Path",
                    value="./sample.db",
                    help="Path to your SQLite database file"
                )
                if db_path:
                    connection_string = f"sqlite:///{db_path}"
            
            # PostgreSQL, MySQL - form builder
            elif db_type in ["PostgreSQL", "MySQL"]:
                st.markdown("**Connection Details:**")
                
                col_a, col_b = st.columns(2)
                with col_a:
                    host = st.text_input("Host", value="localhost", help="Database server address")
                    username = st.text_input("Username", value="admin", help="Database username")
                    database = st.text_input("Database Name", value="mydb", help="Name of the database")
                
                with col_b:
                    port = st.text_input(
                        "Port", 
                        value="5432" if db_type == "PostgreSQL" else "3306",
                        help="Database port"
                    )
                    password = st.text_input("Password", type="password", help="Database password")
                
                # Build connection string with URL encoding
                if host and username and database:
                    from urllib.parse import quote_plus
                    
                    # URL encode username and password to handle special characters
                    encoded_user = quote_plus(username) if username else ""
                    encoded_pass = quote_plus(password) if password else ""
                    
                    if db_type == "PostgreSQL":
                        if encoded_pass:
                            connection_string = f"postgresql://{encoded_user}:{encoded_pass}@{host}:{port}/{database}"
                        else:
                            connection_string = f"postgresql://{encoded_user}@{host}:{port}/{database}"
                    else:  # MySQL
                        if encoded_pass:
                            connection_string = f"mysql+pymysql://{encoded_user}:{encoded_pass}@{host}:{port}/{database}"
                        else:
                            connection_string = f"mysql+pymysql://{encoded_user}@{host}:{port}/{database}"
                    
                    # Show generated connection string
                    with st.expander("🔍 View Generated Connection String"):
                        st.code(connection_string, language="text")
            
            # MongoDB - form builder
            elif db_type == "MongoDB":
                st.markdown("**Connection Details:**")
                
                col_a, col_b = st.columns(2)
                with col_a:
                    host = st.text_input("Host", value="localhost", help="MongoDB server address")
                    database = st.text_input("Database Name", value="mydb", help="Name of the database")
                
                with col_b:
                    port = st.text_input("Port", value="27017", help="MongoDB port")
                
                username = st.text_input("Username (optional)", help="MongoDB username")
                password = st.text_input("Password (optional)", type="password", help="MongoDB password")
                
                # Build connection string
                if host and database:
                    from urllib.parse import quote_plus
                    
                    if username and password:
                        encoded_user = quote_plus(username)
                        encoded_pass = quote_plus(password)
                        connection_string = f"mongodb://{encoded_user}:{encoded_pass}@{host}:{port}/{database}"
                    else:
                        connection_string = f"mongodb://{host}:{port}/{database}"
                    
                    with st.expander("🔍 View Generated Connection String"):
                        st.code(connection_string, language="text")
        
        else:
            # Manual URI input mode
            examples = {
                "SQLite": "sqlite:///./sample.db",
                "PostgreSQL": "postgresql://user:password@localhost:5432/database",
                "MySQL": "mysql+pymysql://user:password@localhost:3306/database",
                "MongoDB": "mongodb://localhost:27017/database"
            }
            
            st.info(f"💡 Example: `{examples[db_type]}`")
            st.warning("⚠️ Remember to URL-encode special characters in passwords (e.g., @ becomes %40)")
            
            connection_string = st.text_input(
                "Connection URI",
                placeholder=examples[db_type],
                help="Enter your complete database connection URI"
            )
        
        db_name = st.text_input("Connection Name (optional)", help="Friendly name for this connection")
        
        if st.button("🔗 Connect to Database", type="primary", use_container_width=True):
            if connection_string:
                with st.spinner("Analyzing database..."):
                    success, data = connect_to_database(connection_string, db_name or None)
                    if success:
                        st.success("✅ Connected successfully!")
                        st.rerun()
                    else:
                        st.error("❌ Connection failed. Please check your connection details.")
            else:
                st.warning("Please fill in all required connection details")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown("### ✨ Features")
        st.markdown("""
        - 🔗 Multi-database support
        - 🤖 AI-powered queries
        - 📊 Auto visualizations
        - 🎯 Smart recommendations
        - 🔍 Database discovery
        """)
        st.markdown('</div>', unsafe_allow_html=True)

else:
    # Connected view
    # Top bar with status and disconnect
    col1, col2 = st.columns([3, 1])
    
    with col1:
        db_domain = st.session_state.db_info.get("database_domain", "Database")
        db_desc = st.session_state.db_info.get("database_description", "")
        st.markdown(f"""
        <div class="card">
            <div class="status-badge status-connected">● Connected</div>
            <h3 style="margin: 1rem 0 0.5rem 0;">{db_domain}</h3>
            <p style="color: #6b7280; margin: 0;">{db_desc}</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        if st.button("🔌 Disconnect", use_container_width=True):
            disconnect_from_database()
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    
    # Show table statistics if available
    if st.session_state.db_info.get("table_statistics"):
        with st.expander("📊 Database Statistics", expanded=False):
            stats = st.session_state.db_info["table_statistics"]
            stats_df = pd.DataFrame(stats)
            if not stats_df.empty:
                stats_df = stats_df.sort_values("rows", ascending=False)
                st.dataframe(stats_df, use_container_width=True, hide_index=True)
    
    # Database insights - Suggested Questions
    if st.session_state.db_info.get("suggested_queries"):
        st.markdown("### 💡 Suggested Questions")
        st.markdown("*Click any question to run it*")
        
        suggested = st.session_state.db_info["suggested_queries"][:4]  # Limit to 4
        
        for idx, sq in enumerate(suggested):
            icon = sq.get("icon", "📊")
            query = sq["query"]
            
            # Create clickable suggestion card
            if st.button(
                f"{icon} {query}",
                key=f"suggest_{idx}",
                use_container_width=True
            ):
                st.session_state.selected_query = query
                st.rerun()
    
    # Query input
    st.markdown("### 💬 Ask a Question")
    
    user_query = st.text_area(
        "Enter your question in natural language",
        value=st.session_state.get("selected_query", ""),
        height=80,
        placeholder="e.g., Show me total sales by region",
        label_visibility="collapsed"
    )
    
    if "selected_query" in st.session_state:
        del st.session_state.selected_query
    
    if st.button("🚀 Execute Query", type="primary", use_container_width=True):
        if user_query:
            with st.spinner("🤖 AI is analyzing..."):
                result = execute_query(user_query)
            
            if result.get("success"):
                # Natural language summary - cleaner display
                if result.get("natural_summary"):
                    st.markdown(f"""
                    <div class="response-card">
                        {result['natural_summary'].replace(chr(10), '<br>')}
                    </div>
                    """, unsafe_allow_html=True)
                
                # Collapsible sections for SQL and details
                col1, col2 = st.columns(2)
                
                with col1:
                    with st.expander("📝 View SQL Query"):
                        st.code(result.get("sql", ""), language="sql")
                
                with col2:
                    with st.expander("ℹ️ Query Details"):
                        st.markdown(f"""
                        **Rows:** {result.get("row_count", 0):,}  
                        **Execution Time:** {result.get("execution_time", 0):.3f}s  
                        **Language:** {result.get("query_language", "SQL")}
                        """)
                
                # Results
                if result.get("results") and len(result.get("results", [])) > 0:
                    st.markdown("### 📊 Results")
                    
                    # Show data table
                    df = pd.DataFrame(result["results"])
                    
                    # Special handling for single-row results (like COUNT queries)
                    if len(df) == 1 and len(df.columns) == 1:
                        # This is likely a COUNT or aggregate query
                        col_name = df.columns[0]
                        value = df.iloc[0, 0]
                        
                        # Display as a big number card
                        st.markdown(f"""
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                                    padding: 2rem; border-radius: 16px; text-align: center; 
                                    box-shadow: 0 8px 32px rgba(0,0,0,0.1); margin: 1rem 0;">
                            <h1 style="color: white; font-size: 4rem; margin: 0;">{value:,}</h1>
                            <p style="color: rgba(255,255,255,0.9); font-size: 1.2rem; margin: 0.5rem 0 0 0;">{col_name.replace('_', ' ').title()}</p>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    # Always show the data table as well
                    st.dataframe(df, use_container_width=True, height=min(400, len(df) * 35 + 50))
                    
                    # Chart type selection and visualization
                    st.markdown("---")
                    st.markdown("### 📈 Visualization")
                    
                    try:
                        # Call visualization endpoint
                        viz_response = requests.post(
                            f"{BACKEND_URL}/visualize",
                            json={"results": result["results"]}
                        )
                        
                        if viz_response.status_code == 200:
                            viz_data = viz_response.json()
                            chart_options = viz_data.get("chart_options", {})
                            
                            # Chart type selector
                            chart_types = []
                            chart_labels = {}
                            
                            if "recommended" in chart_options:
                                chart_types.append("recommended")
                                chart_labels["recommended"] = "📊 Recommended"
                            if "bar" in chart_options:
                                chart_types.append("bar")
                                chart_labels["bar"] = "📊 Bar Chart"
                            if "line" in chart_options:
                                chart_types.append("line")
                                chart_labels["line"] = "📈 Line Chart"
                            if "pie" in chart_options:
                                chart_types.append("pie")
                                chart_labels["pie"] = "🥧 Pie Chart"
                            
                            if chart_types:
                                selected_chart = st.radio(
                                    "Choose chart type:",
                                    chart_types,
                                    format_func=lambda x: chart_labels.get(x, x.title()),
                                    horizontal=True,
                                    index=0
                                )
                                
                                # Display selected chart
                                if selected_chart and chart_options.get(selected_chart, {}).get("config"):
                                    fig = go.Figure(chart_options[selected_chart]["config"])
                                    st.plotly_chart(fig, use_container_width=True)
                                else:
                                    st.info("Chart not available for this selection")
                            else:
                                st.info("No visualization available for this data")
                        else:
                            st.info("Visualization not available")
                    except Exception as e:
                        st.warning(f"Could not generate visualization: {str(e)}")
                
                
            else:
                st.error(f"❌ {result.get('error', 'Query failed')}")
        else:
            st.warning("Please enter a question")

# Footer
st.markdown("---")
st.markdown(
    '<p style="text-align: center; color: #9ca3af; font-size: 0.875rem;">Powered by LangGraph & Google Gemini</p>',
    unsafe_allow_html=True
)
