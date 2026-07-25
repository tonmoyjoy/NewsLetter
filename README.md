<div align="center">
  <img src="https://via.placeholder.com/150?text=AI+Newsletter+Logo" alt="AI Newsletter Platform Logo" width="120" />

  <h1>🚀 AI Newsletter Platform</h1>
  
  <p>
    <strong>A fully autonomous, AI-driven newsletter engine powered by Google Gemini, FastAPI, and Next.js.</strong>
  </p>

  <!-- Badges -->
  <p>
    <img src="https://img.shields.io/badge/Python-3.11+-blue.svg" alt="Python" />
    <img src="https://img.shields.io/badge/Next.js-14-black.svg" alt="Next.js" />
    <img src="https://img.shields.io/badge/FastAPI-0.103+-009688.svg" alt="FastAPI" />
    <img src="https://img.shields.io/badge/AI-Google_Gemini-orange.svg" alt="Gemini" />
    <img src="https://img.shields.io/badge/Monetization-Stripe-6772E5.svg" alt="Stripe" />
  </p>
</div>

<hr />

## 📖 Overview

The **AI Newsletter Platform** acts as a fully automated "robot assistant" designed to operate a professional, personalized newsletter business. It completely eliminates manual labor by automating the ingestion, AI-summarization, clustering, and distribution of daily or weekly news digests. 

Whether you are a media company looking to scale or an independent creator automating your workflow, this platform handles the heavy lifting from raw RSS ingestion to styled inbox delivery.

---

## ✨ Key Features

### 🤖 Intelligent Content Processing
- **Automated RSS Ingestion:** Safely aggregates text data from trusted publishers without relying on brittle scrapers.
- **Gemini AI Integration:** Generates concise summaries, extracts key insights, and crafts compelling subject lines.
- **Smart Classification & K-Means Clustering:** Automatically tags topics, extracts keywords, and groups similar articles to prevent reader fatigue.

### 🎯 Deep Reader Personalization
- **Granular Preferences:** Users can boost specific topics, block uninteresting subjects, and tailor their exact delivery schedule (e.g., *Every Tuesday at 8:00 AM*).
- **Sleek Dashboard:** A modern, glassmorphism-styled Next.js frontend for readers to manage preferences and view curated web-feeds.

### 📈 Business & Analytics Ready
- **Email Distribution & Tracking:** Integrated with Resend to blast emails, featuring embedded tracking pixels for open rates and outbound link clicks.
- **Built-in Monetization:** Stripe checkout flows for seamless premium subscriber tier management.

---

## 🏗️ System Architecture

The project is decoupled into two robust micro-services:

| Service | Stack | Description |
| :--- | :--- | :--- |
| **🧠 The Brain (Backend)** | `Python`, `FastAPI`, `SQLAlchemy`, `SQLite/PostgreSQL` | Orchestrates background jobs, interacts with the Gemini API, clusters data, and triggers Resend emails. |
| **🎨 The Face (Frontend)** | `React`, `Next.js`, `CSS` | User-facing dashboard offering a premium UI/UX for subscriber management and editorial content viewing. |

---

## 📸 Screenshots

*(Replace these placeholders with actual screenshots of your platform)*

<div align="center">
  <img src="https://via.placeholder.com/800x400?text=Dashboard+Screenshot" alt="Dashboard Preview" width="400"/>
  <img src="https://via.placeholder.com/800x400?text=Email+Template+Screenshot" alt="Email Preview" width="400"/>
</div>

---

## 🚀 Getting Started

Follow these steps to run the platform locally.

### Prerequisites
- **Node.js** (v18+)
- **Python** (v3.11+)
- **Git**

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/NewsLetter_AI.git
cd NewsLetter_AI
```

### 2. Start the Backend API
Open a terminal in the project root:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# (Run `Set-ExecutionPolicy -Scope Process RemoteSigned` if activation fails)

pip install -r requirements.txt
Copy-Item .env.example .env

# Run the API
uvicorn app.main:app --reload
```
*API runs on `http://127.0.0.1:8000`*

### 3. Start the Frontend Application
Open a new terminal in the project root:
```powershell
cd frontend
npm install
npm run dev
```
*Frontend runs on `http://localhost:3000`*

### 4. Bootstrap Data
1. Navigate to [http://localhost:3000](http://localhost:3000)
2. Click **Bootstrap pipeline** in the UI to seed your local database with sample RSS data.

---

## ⚙️ Environment Variables

For full functionality, populate the `.env` files in both `/backend` and `/frontend` directories based on their respective `.env.example` templates.

**Key Integrations:**
- `GEMINI_API_KEY`: For AI processing.
- `RESEND_API_KEY`: For email delivery.
- `STRIPE_SECRET_KEY`: For premium subscriptions.
- `DATABASE_URL`: Switch from SQLite to PostgreSQL for production deployment.

*(Note: The application has safe fallbacks and will boot locally even without these third-party keys.)*

---

## 🐳 Docker Deployment

For containerized deployment, simply run:
```bash
docker compose up --build
```
This will spin up both the Next.js frontend and the FastAPI backend in a unified network.

---

<div align="center">
  <p>Built with ❤️ for modern content curation.</p>
</div>
