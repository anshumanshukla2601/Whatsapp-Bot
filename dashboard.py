import streamlit as st
import pandas as pd
from database import connection, cursor

# Set page config for a wider layout
st.set_page_config(page_title="Homeseek CRM", page_icon="🏡", layout="wide")

# ----------------- Authentication -----------------
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

def login():
    st.title("🏡 Homeseek Agent Portal")
    st.write("Please log in to view active leads and site visit requests.")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            # Simple hardcoded credentials for the MVP
            if username == "admin" and password == "admin123":
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Invalid username or password.")

def logout():
    st.session_state.logged_in = False

# ----------------- Database Queries -----------------
def get_customers():
    """Fetch all customers sorted by their last interaction."""
    cursor.execute("""
        SELECT customer_id, sender_name, whatsapp_number, last_seen 
        FROM customers 
        ORDER BY last_seen DESC
    """)
    return cursor.fetchall()

def get_chat_history(customer_id):
    """Fetch the chronological chat history for a specific customer."""
    cursor.execute("""
        SELECT sender_type, message, timestamp 
        FROM chat_history 
        WHERE customer_id = %s 
        ORDER BY timestamp ASC
    """, (customer_id,))
    return cursor.fetchall()

def get_user_preferences(customer_id):
    """Fetch the saved search filters for a specific customer."""
    cursor.execute("SELECT * FROM conversation_memory WHERE customer_id = %s", (customer_id,))
    return cursor.fetchone()

# ----------------- Main Dashboard UI -----------------
def dashboard():
    st.sidebar.title("🏡 Homeseek CRM")
    st.sidebar.button("Logout", on_click=logout)
    st.sidebar.divider()

    st.sidebar.subheader("Active Leads")
    customers = get_customers()

    if not customers:
        st.info("No customer interactions found yet.")
        return

    # Create a formatted list of customers for the sidebar dropdown
    customer_options = {
        c['customer_id']: f"{c['sender_name'] or 'Unknown User'} ({c['whatsapp_number']})" 
        for c in customers
    }
    
    selected_customer_id = st.sidebar.radio(
        "Select a customer to view:",
        options=list(customer_options.keys()),
        format_func=lambda x: customer_options[x]
    )

    if selected_customer_id:
        # Main area layout
        col1, col2 = st.columns([1, 2])

        # Left Column: User Profile & Preferences
        with col1:
            st.subheader("👤 Customer Profile")
            st.write(f"**Name:** {customer_options[selected_customer_id].split('(')[0].strip()}")
            st.write(f"**WhatsApp ID:** `{selected_customer_id}`")
            
            st.divider()
            st.subheader("🔍 Saved Preferences")
            
            prefs = get_user_preferences(selected_customer_id)
            if prefs:
                # Filter out null values and metadata columns for a clean view
                clean_prefs = {
                    k: v for k, v in prefs.items() 
                    if v is not None and k not in ['customer_id', 'created_at', 'updated_at']
                }
                if clean_prefs:
                    st.json(clean_prefs)
                else:
                    st.info("No specific preferences saved yet.")
            else:
                st.info("No specific preferences saved yet.")

        # Right Column: Chat Interface
        with col2:
            st.subheader("💬 Conversation History")
            st.markdown(
                """<style>
                .stChatMessage { border-radius: 10px; padding: 10px; margin-bottom: 10px; }
                </style>""", 
                unsafe_allow_html=True
            )
            
            chats = get_chat_history(selected_customer_id)
            
            # Use Streamlit's native chat UI elements
            with st.container(height=600):
                for chat in chats:
                    if chat['sender_type'] == 'customer':
                        with st.chat_message("user", avatar="👤"):
                            st.write(chat['message'])
                    else:
                        with st.chat_message("assistant", avatar="🤖"):
                            st.write(chat['message'])

# ----------------- App Routing -----------------
if st.session_state.logged_in:
    dashboard()
else:
    login()