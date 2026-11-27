# CyberGizmo — Cybersecurity OJT Study & Recall Web App

A simple, mobile- and desktop-friendly Gizmo-style web app built with **Streamlit** to help you master cybersecurity fundamentals, SOC/Blue Team, Network & Cloud Security, and Pentesting before your OJT.

## Features
- **Spaced-Repetition Flashcards & Cloze (Fill-in-the-Blank)** powered by the SM-2 algorithm
- **OJT Scenario & Multiple-Choice Quizzes** with detailed explanations
- **Command & Tool Drills** (`nmap`, `tcpdump`, `Wireshark`, `PowerShell`, `Linux`, `sqlmap`)
- **Automatic Study Time Tracker** + **GitHub-Style Activity Heatmap Calendar**
- **8-Week OJT Readiness Roadmap** with checkable milestones
- **Dual Persistence**: Automatic local SQLite (`cybergizmo.db`) out of the box, or **Supabase** for free cloud sync across PC, laptop, and phone.

---

## Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Deploy Free on Streamlit Community Cloud (Access Anywhere)
1. **Create a free Supabase project** at [supabase.com](https://supabase.com):
   - Open **SQL Editor** and run the contents of `supabase_schema.sql`.
   - Go to **Project Settings → API** and copy your `Project URL` and `anon public` key.
2. **Push this folder to a GitHub repository**.
3. **Deploy on Streamlit Cloud** at [share.streamlit.io](https://share.streamlit.io):
   - Connect your GitHub repo and set the main file path to `app.py`.
   - Open **Advanced settings → Secrets** and paste:
     ```toml
     SUPABASE_URL = "your-project-url"
     SUPABASE_KEY = "your-anon-key"
     # Optional:
     GEMINI_API_KEY = "your-gemini-key"
     ```
4. Click **Deploy** and bookmark the generated link on your phone, laptop, and PC!
