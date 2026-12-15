# CIVIX – Student Scholarship Navigator

A Flask-based student scholarship discovery project with a responsive website, student profile form, preliminary matching, CSV scholarship directory and CIVIX FAQ assistant.

## Project structure
- `app.py` – Flask routes, registration, recommendations and chat API.
- `templates/` – Home, About, Scholarship Directory, Student Profile and results pages.
- `static/style.css` – Complete responsive website design.
- `static/script.js` – Mobile navigation and chatbot interactions.
- `data/schemes.csv` – Main scholarship dataset used by the application.
- `civix.db` – SQLite database created automatically when the app starts.

## Run on Windows / VS Code
1. Extract the ZIP file.
2. In VS Code, choose **File → Open Folder** and open the `CIVIX_Improved` folder (the one containing `app.py`).
3. Open **Terminal → New Terminal**.
4. Create a virtual environment: `py -m venv .venv`
5. Activate it: `.venv\Scripts\activate`
6. Install packages: `pip install -r requirements.txt`
7. Start the app: `python app.py`
8. Open `http://127.0.0.1:5000` in your browser.

## Useful checks
- Home: `/`
- About: `/about`
- Scholarship directory: `/scholarships`
- Student profile: `/register`
- Scholarship API: `/api/scholarships` (shows the loaded record count)

## Render deployment
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`
- Set `CIVIX_SECRET_KEY` as a long random environment variable in Render.
- Optional AI: set `OPENAI_API_KEY` and optionally `OPENAI_MODEL` in Render environment variables. Without an API key, the built-in FAQ assistant still works.

## Important notes
The included dataset is provided for project/demo use and has not been independently verified. Matching is preliminary only. Check the latest official notification for eligibility, income limits, award amounts, documents and deadlines. Do not submit Aadhaar numbers, bank details, passwords or OTPs to CIVIX. Before public production use, add CSRF protection, a privacy notice, secure session configuration, access controls and a data-retention/deletion process. SQLite files on ephemeral hosting may not persist across deployments unless persistent storage is configured.
