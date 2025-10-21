import streamlit as st
import os
import sys
from dotenv import load_dotenv
from crewai import Crew, Process
from streamlit_oauth import OAuth2Component
import json

# Add current directory to Python path
sys.path.insert(0, os.getcwd())

# Load environment variables
load_dotenv()

# Import AFTER environment loading
try:
    from agents import WorkflowAgents
    from tasks import WorkflowTasks
    from auth_helpers import initialize_firebase, save_user_credentials, get_user_credentials
except ImportError as e:
    st.error(f"Import failed: {e}")
    st.stop()

# --- Firebase Initialization ---
initialize_firebase()

# --- OAuth Setup ---
CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")
CLIENT_SECRET = os.getenv("GOOGLE_CLIENT_SECRET")
REDIRECT_URI = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8501")
AUTHORIZE_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
REVOKE_ENDPOINT = "https://oauth2.googleapis.com/revoke"

SCOPE = "https://www.googleapis.com/auth/userinfo.email https://www.googleapis.com/auth/userinfo.profile https://www.googleapis.com/auth/calendar https://mail.google.com/"

oauth2 = OAuth2Component(client_id=CLIENT_ID, client_secret=CLIENT_SECRET, authorize_endpoint=AUTHORIZE_ENDPOINT, token_endpoint=TOKEN_ENDPOINT, revoke_endpoint=REVOKE_ENDPOINT)

# --- Streamlit App ---
st.set_page_config(page_title="Multi-Agent Workflow Assistant", layout="wide")
st.title("🚀 Multi-Agent Personal Workflow Assistant")

def run_workflow(user_request, openai_api_key, sender_email, sender_password, google_refresh_token):
    """
    Runs the CrewAI workflow based on the user's request and credentials.
    """
    try:
        # Initialize classes with user's OpenAI key
        agents_class = WorkflowAgents(openai_api_key=openai_api_key)
        tasks_class = WorkflowTasks()

        # Create agent instances
        info_fetcher_agent = agents_class.info_fetcher_agent()
        analyzer_agent = agents_class.analyzer_agent()
        executor_agent = agents_class.executor_agent()

        # Create task chain
        fetch_info_task = tasks_class.fetch_info_task(info_fetcher_agent, user_request)
        analyze_data_task = tasks_class.analyze_data_task(
            agent=analyzer_agent,
            user_request=user_request,
            context=[fetch_info_task],
            sender_email=sender_email
        )
        execute_tasks_task = tasks_class.execute_tasks_task(
            agent=executor_agent,
            context=[analyze_data_task],
            sender_email=sender_email,
            sender_password=sender_password,
            google_refresh_token=google_refresh_token
        )

        # Form the crew
        crew = Crew(
            agents=[info_fetcher_agent, analyzer_agent, executor_agent],
            tasks=[fetch_info_task, analyze_data_task, execute_tasks_task],
            process=Process.sequential,
            verbose=True,
            memory=False,
            max_rpm=10,
            share_crew=False
        )

        # Execute the workflow
        result = crew.kickoff()
        return result

    except Exception as e:
        return f"An error occurred during workflow execution: {e}"

# --- Authentication Flow ---
if 'token' not in st.session_state:
    # Show login button if not logged in
    result = oauth2.authorize_button(name="Sign in with Google", icon="data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'%3E%3Cpath fill='%23EA4335' d='M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z'/%3E%3Cpath fill='%234285F4' d='M46.98 24c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.27 5.48-4.83 7.21l7.98 6.19C43.51 39.17 46.98 32.8 46.98 24z'/%3E%3Cpath fill='%23FBBC04' d='M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C3.46 14.59 0 19.19 0 24s3.46 9.41 8.55 13.82l7.98-6.19z'/%3E%3Cpath fill='%2334A853' d='M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.98-6.19c-2.05 1.36-4.82 2.13-7.91 2.13-6.26 0-11.57-4.28-13.4-10.03l-7.98 6.19C6.51 42.62 14.62 48 24 48z'/%3E%3Cpath fill='none' d='M0 0h48v48H0z'/%3E%3C/svg%3E", 
                                    scope=SCOPE, redirect_uri=REDIRECT_URI)
    if result:
        st.session_state.token = result
        st.experimental_rerun()
elif 'token' in st.session_state:
    token = st.session_state.token
    if token.get("id_token"):
        # Decode ID token to get user info
        import jwt
        user_info = jwt.decode(token["id_token"], options={"verify_signature": False})
        st.session_state.user_email = user_info["email"]
        st.session_state.user_id = user_info["sub"]
        st.sidebar.write(f"Welcome, {user_info.get('name', user_info['email'])}")

        # --- User Credential Input and Storage ---
        st.sidebar.header("Your Credentials")
        user_creds = get_user_credentials(st.session_state.user_id)

        with st.sidebar.form("credential_form"):
            st.session_state.openai_api_key = st.text_input("OpenAI API Key", type="password", value=user_creds.get("openai_api_key", "") if user_creds else "")
            st.session_state.sender_email = st.text_input("Sender Email (for Gmail SMTP)", value=user_creds.get("sender_email", "") if user_creds else "")
            st.session_state.sender_password = st.text_input("Sender Email App Password", type="password", value=user_creds.get("sender_password", "") if user_creds else "")
            
            submitted = st.form_submit_button("Save Credentials")
            if submitted:
                if st.session_state.openai_api_key and st.session_state.sender_email and st.session_state.sender_password and token.get("refresh_token"):
                    save_user_credentials(
                        st.session_state.user_id,
                        {
                            "openai_api_key": st.session_state.openai_api_key,
                            "sender_email": st.session_state.sender_email,
                            "sender_password": st.session_state.sender_password,
                            "google_refresh_token": token["refresh_token"]
                        }
                    )
                    st.sidebar.success("Credentials saved successfully!")
                    user_creds = get_user_credentials(st.session_state.user_id) # Refresh creds
                else:
                    st.sidebar.error("Please fill in all credential fields and ensure Google is connected.")
        
        # --- Main Application Logic ---
        if user_creds and user_creds.get("openai_api_key") and user_creds.get("sender_email") and user_creds.get("sender_password") and user_creds.get("google_refresh_token"):
            st.success("All credentials loaded. You can now run the workflow.")
            user_request = st.text_input("What can I help you with today?")

            if st.button("Start Workflow"):
                if user_request:
                    with st.spinner("The crew is on the job..."):
                        result = run_workflow(
                            user_request,
                            user_creds["openai_api_key"],
                            user_creds["sender_email"],
                            user_creds["sender_password"],
                            user_creds["google_refresh_token"]
                        )
                        st.success("Workflow Complete!")
                        if isinstance(result, str):
                            st.write(result)
                        else:
                            st.write(result.raw)
                else:
                    st.warning("Please enter a request.")
        else:
            st.warning("Please provide and save your credentials in the sidebar to run the workflow.")

        if st.sidebar.button("Logout"):
            del st.session_state.token
            st.experimental_rerun()
    else:
        st.error("Could not retrieve user information from Google. Please try logging in again.")