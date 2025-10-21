## Phase 3: Setup & Deployment Instructions

### Firebase Setup:
1.  Go to the [Firebase Console](https://console.firebase.google.com/) and create a new project.
2.  In your project, go to "Authentication" and enable the "Google" sign-in provider.
3.  Go to "Firestore Database" and create a database.
4.  Go to Project Settings -> Service Accounts, and click "Generate new private key". This will download a JSON file. **Rename this file to `firebase-credentials.json` and place it in your project root.**

### Google Cloud Console (for OAuth):
1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
2.  Create a new "OAuth 2.0 Client ID".
3.  Select "Web application".
4.  Under "Authorized redirect URIs", add your Vercel deployment URL (and `http://localhost:8501` for local testing).
5.  Copy the Client ID and Client Secret.

### Vercel Setup:
1.  Push your entire project to a new GitHub repository.
2.  On Vercel, import this repository.
3.  Set the framework to "Streamlit".
4.  Go to the "Environment Variables" settings and add the following secrets:
    *   `ENCRYPTION_KEY`: Generate a random key (e.g., using `os.urandom(32).hex()` in Python). This key is used to encrypt user credentials before storing them in Firestore.
    *   `GOOGLE_CLIENT_ID`: From the Google Cloud Console.
    *   `GOOGLE_CLIENT_SECRET`: From the Google Cloud Console.
    *   `GOOGLE_REDIRECT_URI`: Your Vercel deployment URL (e.g., `https://your-app-name.vercel.app`). For local testing, you can set this to `http://localhost:8501`.
    *   `FIREBASE_CREDENTIALS_JSON`: This is important. Open the `firebase-credentials.json` file you downloaded from Firebase, copy its entire content, and paste it as the value for this variable. **Ensure it's a single-line string without extra spaces or newlines.**

5.  Deploy!
    Click "Deploy" on Vercel. Your application will build, and you'll get a public URL.

This architecture provides the simple, all-in-one feel of Streamlit while securely handling the complexities of multi-user authentication and credential management, making your powerful CrewAI assistant accessible to others.
