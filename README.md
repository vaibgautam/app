# Data Scientist Progress Dashboard (Streamlit)

Dark dashboard with Home, Python, ML, Statistics and Data skills tabs. Paste any YouTube playlist link into a tracker's
"Playlist settings" and it becomes that tracker's checklist. Google login, per-user progress in a Google Sheet, reset button,
and a motivational thought that changes every 5 hours.

## Run locally (demo mode, no login, nothing saved)
    pip install -r requirements.txt
    streamlit run app.py

## Deploy on Streamlit Community Cloud
1. Push this folder to a GitHub repo, then create the app at share.streamlit.io.
2. **Google login:** in Google Cloud Console create an OAuth client (type: Web). Add the redirect URI
   `https://YOUR-APP.streamlit.app/oauth2callback` (and `http://localhost:8501/oauth2callback` for local tests).
3. **Google Sheet:** create a blank sheet and copy its ID from the URL. Create a service account, download its JSON key,
   enable the Google Sheets API, and share the sheet with the service account's email as Editor.
4. **Playlists:** create a YouTube Data API v3 key (free). Without it the app falls back to yt-dlp, which YouTube
   sometimes blocks on cloud servers.
5. In the app's Settings, Secrets, paste the contents of `.streamlit/secrets.toml.example` filled with your values.

Each user gets one row in a `progress` worksheet (email, name, JSON state). The worksheet is created automatically.
