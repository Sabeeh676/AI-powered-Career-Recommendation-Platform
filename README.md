# 🚀 CareerAI Platform

An AI-powered Career Recommendation Web Application that collects user information through natural chatbot conversations and generates personalized career recommendations using Google Gemini AI.

---

## 🧰 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React.js, React Router DOM, Axios |
| Backend | FastAPI (Python) |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Auth | JWT (python-jose + bcrypt) |
| AI | Google Gemini 1.5 Flash API |

---

## 📁 Project Structure

```
career-ai-platform/
├── backend/
│   ├── main.py                  # FastAPI app entry point
│   ├── requirements.txt
│   ├── .env.example
│   ├── auth/
│   │   └── jwt_handler.py       # JWT + password hashing
│   ├── database/
│   │   ├── db.py                # SQLAlchemy engine & session
│   │   └── schema.sql           # Raw SQL schema (optional)
│   ├── models/
│   │   ├── user.py
│   │   ├── profile.py
│   │   ├── chat.py
│   │   └── recommendation.py
│   ├── schemas/
│   │   ├── auth.py              # Pydantic request/response models
│   │   ├── chat.py
│   │   └── recommendation.py
│   ├── routes/
│   │   ├── auth.py              # POST /signup, POST /login
│   │   ├── chat.py              # POST /chat, GET /chat-history
│   │   └── recommendation.py   # POST /extract-profile, POST /generate-recommendation
│   └── services/
│       └── gemini_service.py    # All Gemini AI calls
└── frontend/
    ├── package.json
    ├── .env.example
    └── src/
        ├── App.js
        ├── index.js
        ├── styles/
        │   └── global.css
        ├── hooks/
        │   └── useAuth.js
        ├── services/
        │   └── api.js
        ├── components/
        │   └── common/
        │       ├── Sidebar.js / .css
        │       └── Layout.js / .css
        └── pages/
            ├── Login.js / Auth.css
            ├── Signup.js
            ├── Chat.js / Chat.css
            └── Dashboard.js / Dashboard.css
```

---

## ⚙️ Prerequisites

- **Python** 3.10+
- **Node.js** 18+
- **PostgreSQL** 14+
- **Google Gemini API Key** (free at https://aistudio.google.com/app/apikey)

---

## 🗄️ Database Setup

### 1. Install PostgreSQL and create the database

```bash
# On Ubuntu/Debian
sudo apt install postgresql postgresql-contrib

# Start PostgreSQL
sudo systemctl start postgresql

# Create database and user
sudo -u postgres psql
```

Inside the psql prompt:
```sql
CREATE DATABASE career_ai_db;
CREATE USER career_user WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE career_ai_db TO career_user;
\q
```

### 2. (Optional) Run raw SQL schema
```bash
psql -U career_user -d career_ai_db -f backend/database/schema.sql
```

> The app will also auto-create tables via SQLAlchemy on startup.

---

## 🔧 Backend Setup

### 1. Navigate to backend directory
```bash
cd career-ai-platform/backend
```

### 2. Create and activate virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```

Edit `.env`:
```env
DATABASE_URL=postgresql://career_user:yourpassword@localhost:5432/career_ai_db
SECRET_KEY=your-super-secret-key-at-least-32-chars
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440
GEMINI_API_KEY=your-gemini-api-key-here
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=True
```

### 5. Run the backend
```bash
# From the career-ai-platform/ root directory
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Swagger Docs: http://localhost:8000/api/docs
- ReDoc: http://localhost:8000/api/redoc

---

## 💻 Frontend Setup

### 1. Navigate to frontend directory
```bash
cd career-ai-platform/frontend
```

### 2. Install dependencies
```bash
npm install
```

### 3. Configure environment
```bash
cp .env.example .env
```

The default `.env` points to `http://localhost:8000` which is correct for local dev.

### 4. Start the React app
```bash
npm start
```

Frontend available at: http://localhost:3000

---

## 🔑 Getting Your Gemini API Key

1. Visit https://aistudio.google.com/app/apikey
2. Sign in with your Google account
3. Click **"Create API Key"**
4. Copy the key and paste it in your backend `.env` as `GEMINI_API_KEY`

The free tier includes generous usage limits suitable for development.

---

## 🌐 API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | /api/auth/signup | ❌ | Register new user |
| POST | /api/auth/login | ❌ | Login, get JWT |
| GET | /api/auth/me | ✅ | Get current user |
| POST | /api/chat/ | ✅ | Send chat message |
| GET | /api/chat/sessions | ✅ | Get all sessions |
| GET | /api/chat/history/{id} | ✅ | Get session messages |
| POST | /api/chat/new-session | ✅ | Start new session |
| POST | /api/extract-profile | ✅ | Extract profile from chat |
| GET | /api/profile | ✅ | Get user profile |
| POST | /api/generate-recommendation | ✅ | Generate AI recommendations |
| GET | /api/latest-recommendation | ✅ | Get latest recommendation |
| GET | /api/recommendation-history | ✅ | Get recommendation history |

---

## 🎯 Application Workflow

```
User Signs Up
    ↓
Redirected to Chat Page
    ↓
CareerBot asks natural conversational questions
(name, degree, skills, interests, goals, etc.)
    ↓
After ~8+ messages, "Generate My Career Report" button appears
    ↓
Gemini extracts structured profile from conversation
    ↓
Profile saved to PostgreSQL
    ↓
Gemini generates Top 3 personalized career recommendations
    ↓
Dashboard shows recommendations with match scores & roadmaps
```

---

## 🔒 Security Features

- Passwords hashed with **bcrypt** (passlib)
- **JWT tokens** with configurable expiration
- **Protected routes** on frontend and backend
- **SQL injection protection** via SQLAlchemy ORM
- **Input validation** via Pydantic schemas
- **CORS** restricted to localhost:3000
- Environment variables via **python-dotenv**

---

## 🐛 Troubleshooting

**Backend won't start:**
- Ensure PostgreSQL is running: `sudo systemctl status postgresql`
- Check your DATABASE_URL in `.env`
- Verify all packages installed: `pip install -r requirements.txt`

**Gemini API errors:**
- Verify your API key at https://aistudio.google.com
- Ensure you have internet access from the server
- Check for rate limit errors in the console

**Frontend can't connect to backend:**
- Ensure backend is running on port 8000
- Check CORS settings in `backend/main.py`
- Verify `REACT_APP_API_URL` in frontend `.env`

**Database connection error:**
- Double-check DATABASE_URL format: `postgresql://user:password@host:port/dbname`
- Ensure the database exists: `psql -l`

---

## 📄 License

MIT License — Free to use and modify.

---

Built with ❤️ using FastAPI + React + Google Gemini AI
