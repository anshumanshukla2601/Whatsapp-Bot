import streamlit as st
import pandas as pd
from database import connection, cursor

st.set_page_config(page_title="Homeseek CRM", page_icon="🏡", layout="wide")

# ----------------- Authentication -----------------
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'agent_email' not in st.session_state:
    st.session_state.agent_email = None
if 'agent_name' not in st.session_state:
    st.session_state.agent_name = None

def login():
    st.title("🏡 Homeseek Agent Portal")
    st.write("Please log in with your agent email to view your specific leads.")
    
    with st.form("login_form"):
        email = st.text_input("Agent Email")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            cursor.execute("SELECT agent_name, agent_email FROM agents WHERE agent_email = %s AND password = %s", (email, password))
            agent = cursor.fetchone()
            
            if agent:
                st.session_state.logged_in = True
                st.session_state.agent_email = agent['agent_email']
                st.session_state.agent_name = agent['agent_name']
                st.rerun()
            else:
                st.error("Invalid email or password.")

def logout():
    st.session_state.logged_in = False
    st.session_state.agent_email = None
    st.session_state.agent_name = None

# ----------------- Database Queries -----------------
def get_customers(agent_email):
    """Fetch only the customers who have interacted with properties assigned to this specific agent."""
    query = """
        SELECT DISTINCT c.customer_id, c.sender_name, c.whatsapp_number, c.last_seen 
        FROM customers c
        JOIN chat_history ch ON c.customer_id = ch.customer_id
        JOIN properties p ON ch.message LIKE '%%' || p.property_id || '%%'
        WHERE p.agent_email = %s
        ORDER BY c.last_seen DESC
    """
    cursor.execute(query, (agent_email,))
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
    st.sidebar.write(f"**Welcome, {st.session_state.agent_name}!**")
    st.sidebar.button("Logout", on_click=logout)
    st.sidebar.divider()

    st.sidebar.subheader("Your Active Leads")
    
    # Pass the logged-in agent's email to dynamically route the correct customers
    customers = get_customers(st.session_state.agent_email)

    if not customers:
        st.info("No leads have inquired about your properties yet.")
        return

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
        col1, col2 = st.columns([1, 2])

        with col1:
            st.subheader("👤 Customer Profile")
            st.write(f"**Name:** {customer_options[selected_customer_id].split('(')[0].strip()}")
            st.write(f"**WhatsApp ID:** `{selected_customer_id}`")
            
            st.divider()
            st.subheader("🔍 Saved Preferences")
            
            prefs = get_user_preferences(selected_customer_id)
            if prefs:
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

        with col2:
            st.subheader("💬 Conversation History")
            st.markdown(
                """<style>
                .stChatMessage { border-radius: 10px; padding: 10px; margin-bottom: 10px; }
                </style>""", 
                unsafe_allow_html=True
            )
            
            chats = get_chat_history(selected_customer_id)
            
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