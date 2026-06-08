# Exam AutoFill

## Run Locally

### Mac
```bash
cd exam_autofill
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py
```
Open **http://localhost:5000** in your browser.

### Windows
```cmd
cd exam_autofill
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open **http://localhost:5000** in your browser.

---

## Deploy to the Internet (Render — Free)

1. Push this folder to a **GitHub repository**
2. Go to **https://render.com** and sign up (free)
3. Click **New → Web Service**
4. Connect your GitHub repo
5. Set these settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
6. Click **Deploy**

Your site will be live at `https://your-app-name.onrender.com`
