# CareerLens — AI-Powered Job Application Intelligence Platform

CareerLens is an AI-powered job application management and career preparation platform that helps candidates track applications, analyze job requirements, identify skill gaps, tailor resumes, and prepare for interviews.

Built using **React, Node.js, Python, LangChain, and LangGraph**, CareerLens combines deterministic algorithms with LLM-powered workflows to deliver personalized, resume-grounded career assistance.

Unlike conventional job trackers, CareerLens integrates **Retrieval-Augmented Generation (RAG), agentic workflows, human-in-the-loop approval, and adaptive interview preparation** into a unified workspace.

**Live Application:** https://careerlens-topaz.vercel.app

---

## Core Features

### 1. Authentication & Security
- Secure user registration and login using JWT authentication.
- Shared JWT verification across Express and FastAPI services.
- Protected API endpoints and user-specific data access.

### 2. AI-Powered Resume Processing
- Upload and store PDF resumes using Cloudinary.
- Extract resume content using LangChain's `PyPDFLoader`.
- Split documents into chunks using `RecursiveCharacterTextSplitter`.
- Extract structured resume profiles using Gemini and Pydantic structured outputs.
- Generate 768-dimensional embeddings and index resume chunks in MongoDB Atlas Vector Search for semantic retrieval.

### 3. Job Application Management
- Track applications with company names, job roles, statuses, deadlines, and job descriptions.
- Manage the application lifecycle: Applied, Assessment, Interview, Offer, Rejected, and Withdrawn.
- Analyze job descriptions to extract required skills, preferred skills, and responsibilities.
- Export application deadlines directly to Google Calendar.

### 4. Deterministic Resume–Job Matching
- Compare extracted resume skills against job requirements using rule-based matching.
- Identify exact matches, partial matches, and missing skills.
- Calculate a reproducible compatibility score from 0–100%.

**Matching Algorithm:**

- Required Skills Score = (Exact Matches + 0.5 × Partial Matches) / Total Required Skills × 100
- Preferred Skills Score = Matched Preferred Skills / Total Preferred Skills × 100
- Final Match Score = (0.8 × Required Skills Score) + (0.2 × Preferred Skills Score)

### 5. Skill-Gap Analysis & Personalized Study Plans
- Identify missing and partially matched skills for each job.
- Generate prioritized learning recommendations.
- Create structured, personalized study roadmaps.
- Track preparation progress through interactive tasks.

### 6. RAG-Based Interview Preparation
- Generate technical and role-specific interview questions using resume and job description context.
- Retrieve relevant information from indexed resume and JD chunks.
- Ground generated questions in actual candidate projects, skills, and experience.

### 7. Human-in-the-Loop Resume Tailoring Agent
- Implemented using **LangGraph** with persistent workflow checkpoints.
- Analyze the resume against a target job description.
- Retrieve relevant project information from public GitHub repositories and READMEs.
- Generate tailored resume bullet points and a customized cover letter paragraph.
- Pause execution using LangGraph's `interrupt()` mechanism for human review.
- Display suggested changes through a side-by-side comparison interface.
- Allow users to edit, approve, or reject suggestions.
- Resume execution from MongoDB checkpoints and save approved content to the application.

### 8. Adaptive AI Mock Interviewer
- Conduct interactive five-question mock interview sessions using LangGraph.
- Persist conversation state and workflow checkpoints in MongoDB.
- Evaluate candidate responses on a 1–5 scale.
- Dynamically adjust question difficulty based on performance.
- Provide Socratic hints and follow-up questions when answers need improvement.
- Generate a final Readiness Scorecard (0–100).
- Automatically add weak concepts to the candidate's study plan.

### 9. Hybrid RAG Career Copilot
An AI career assistant accessible throughout the application, combining three information sources:

- **Live Application Data:** Retrieves application statuses, deadlines, match scores, and study progress from MongoDB.
- **Vector Search:** Retrieves semantically relevant resume and job description chunks using MongoDB Atlas Vector Search, with source-grounded citations.
- **Web Search:** Retrieves external information for company research, technical preparation, and career-related queries.

Additional capabilities:
- Context-aware query routing.
- LangChain-based retrieval and generation.
- LangGraph-powered conversational workflows.
- Real-time token streaming using Server-Sent Events (SSE).

---

## System Architecture

CareerLens follows a decoupled, three-service architecture separating the frontend, core application backend, and AI processing layer.

```text
                 React + Vite (Vercel)
                         |
               +---------+---------+
               |                   |
            REST API           SSE / REST
            (JWT Auth)         (JWT Auth)
               |                   |
               v                   v
       Node.js / Express       Python FastAPI
           (Render)               (Render)
               |                   |
       +-------+------+    +-------+----------------+
       |              |    |       |                |
   Authentication   CRUD  LangChain LangGraph   Hybrid RAG
   Resume Upload    APIs  Parsers   Agents      Copilot
   Skill Matcher           |       |                |
       |                   +-------+----------------+
       |                           |
       +-------------+-------------+
                     |
                     v
                MongoDB Atlas
                     |
             +-------+--------+
             |       |        |
           User    RAG     Checkpoints
           Data   Vectors  & Workflow State

                 Cloudinary
               (Resume Storage)
```

**Service Responsibilities**

| Service | Responsibility |
|---|---|
| React + Vite | Frontend, dashboards, resume management, AI interactions |
| Node.js + Express | Authentication, application CRUD, uploads, deterministic matching |
| Python + FastAPI | Resume/JD parsing, embeddings, RAG, AI agents, interview workflows |
| MongoDB Atlas | Application data, vector storage, persistent workflow state |
| Cloudinary | Resume document storage |

---

## Tech Stack

| Category | Technologies |
|---|---|
| Frontend | React 19, Vite, Tailwind CSS, React Router, Zustand, Recharts |
| Backend | Node.js, Express.js, Mongoose, JWT, Axios |
| AI Microservice | Python 3.11, FastAPI, Uvicorn, Pydantic v2 |
| LLM & GenAI | Google Gemini API, LangChain |
| Agentic AI | LangGraph, Stateful Workflows, Human-in-the-Loop |
| RAG | Document Chunking, Embeddings, Semantic Search, Retrieval-Augmented Generation |
| Vector Database | MongoDB Atlas Vector Search, `langchain-mongodb` |
| Document Processing | PyPDFLoader, RecursiveCharacterTextSplitter |
| Database & Storage | MongoDB Atlas, Cloudinary |
| Integrations | Google Calendar API, GitHub, Web Search |
| Deployment | Vercel, Render, Docker |

---

## Project Structure

```text
CareerLens/
│
├── client/          # React + Vite frontend
│
├── server/          # Node.js + Express backend
│                    # Authentication, CRUD, skill matching
│
├── ai-service/      # Python + FastAPI AI microservice
│   └── app/
│       ├── agents/  # LangGraph agents and workflows
│       ├── chains/  # LangChain processing chains
│       ├── rag/     # Retrieval and vector search
│       ├── parsers/ # Resume and JD parsing
│       └── main.py
│
└── README.md
```

---

## Getting Started

### Prerequisites
- Node.js 20+
- Python 3.11+
- MongoDB Atlas with Vector Search configured
- Gemini API key and Cloudinary account

### Installation

```bash
git clone https://github.com/Sivangi77/CareerLens.git
cd CareerLens
```

Configure environment variables using the provided `.env.example` files in each service directory.

Install dependencies and start each service in a separate terminal:

**AI Microservice**
```bash
cd ai-service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Express Backend**
```bash
cd server
npm install
npm run dev
```

**React Frontend**
```bash
cd client
npm install
npm run dev
```

| Service | Local URL |
|---|---|
| Frontend | http://localhost:5173 |
| Express API | http://localhost:5000 |
| FastAPI Docs | http://localhost:8000/docs |

---

## Author

**Sivangi Kashyap**  
