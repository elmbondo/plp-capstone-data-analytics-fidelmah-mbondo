# Deployment guide

The backend and the frontend are deployed separately, so both are publicly reachable. Deploy the backend first, because the frontend needs its address.

## 1. Backend on Render (free)

1. Sign in at https://render.com with GitHub.
2. Choose New, then Web Service, and connect the repository `plp-capstone-data-analytics-fidelmah-mbondo`.
3. Use these settings (they are also in `render.yaml`):
   - Runtime: Python 3
   - Build command: `pip install -r app/requirements.txt`
   - Start command: `uvicorn app.api:app --host 0.0.0.0 --port $PORT`
   - Instance type: Free
4. Deploy. When it finishes, open `https://<your-service>.onrender.com/health`. You should see `{"status":"ok","countries":30,"data_year":2023}`.
5. Open `/docs` for the interactive API page and take a screenshot for the README.

The free tier sleeps after 15 minutes without traffic, so the first request after a pause can take about 30 seconds. Open `/health` a few minutes before any demo.

## 2. Frontend on Streamlit Community Cloud (free)

1. Sign in at https://share.streamlit.io with GitHub.
2. Choose Create app, and pick the same repository, the `main` branch, and the main file path `app/dashboard.py`.
3. Open Advanced settings and paste this into Secrets (use your own Render address):
   ```
   API_URL = "https://<your-service>.onrender.com"
   ```
4. Deploy. The sidebar of the app shows "Backend:" followed by your Render address, which confirms that the frontend is using the deployed backend.

## 3. After deploying

- Put both addresses in the README under "Live links" and in the Google Doc.
- Open both in a private browser window to check that nobody needs to log in.
