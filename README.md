# CareerLens — AI-Powered Job Application Intelligence Platform

CareerLens is an AI-powered job application management and career preparation platform that helps candidates track applications, understand job requirements, identify skill gaps, tailor resumes, and prepare for interviews.

Built using **React, Node.js, Python, LangChain, and LangGraph**, CareerLens combines deterministic algorithms with LLM-powered workflows to deliver personalized, resume-grounded career assistance.

Unlike a conventional job tracker, CareerLens integrates **Retrieval-Augmented Generation (RAG), agentic workflows, human-in-the-loop approval, and adaptive interview preparation** into a unified workspace.

**Live Application:** https://careerlens-topaz.vercel.app

---

## Features

### 1. Authentication & Security
- Secure user registration and login using JWT authentication.
- Protected API endpoints across the Express backend and FastAPI AI service.
- Shared JWT verification between both backend services.
- User-specific data access and document-level authorization.

### 2. AI-Powered Resume Processing
- Upload PDF resumes through the React interface.
- Store uploaded documents securely using Cloudinary.
- Extract resume content using LangChain's `PyPDFLoader`.
- Split extracted text into manageable chunks using `RecursiveCharacterTextSplitter`.
- Use Gemini with Pydantic structured output to extract validated resume profiles, including education, experience, projects, and technical skills.
- Generate 768-dimensional embeddings and index resume chunks in MongoDB Atlas Vector Search for semantic retrieval.

### 3. Job Application Management
- Track applications with company names, job roles, application statuses, deadlines, and job descriptions.
- Manage the complete application lifecycle: Applied, Assessment, Interview, Offer, Rejected, and Withdrawn.
- Analyze uploaded or provided job descriptions using the AI service.
- Extract required skills, preferred skills, and job responsibilities into structured data.
- Export application deadlines directly to Google Calendar.

### 4. Deterministic Resume–Job Matching
- Compare extracted resume skills against job description requirements using rule-based matching.
- Identify exact matches, partial matches, and missing skills.
- Calculate reproducible compatibility scores without relying on LLM-generated scoring.

**Matching Algorithm:**
- Required Skills Score = (Exact Matches + 0.5 × Partial Matches) / Total Required Skills × 100
- Preferred Skills Score = Matched Preferred Skills / Total Preferred Skills × 100
- Final Match Score = (0.8 × Required Skills Score) + (0.2 × Preferred Skills Score)

The result provides a transparent 0–100% compatibility score along with an actionable skill-gap breakdown.

### 5. Personalized Skill-Gap Analysis & Study Plans
- Identify missing and partially matched skills for each job application.
- Prioritize learning recommendations based on job requirements.
- Generate personalized study plans using AI.
- Organize preparation into structured tasks and learning milestones.
- Track study progress through interactive task management.

### 6. RAG-Based Interview Question Generation
- Generate role-specific interview questions using resume and job description context.
- Retrieve relevant information from indexed resume and JD chunks.
- Ground generated questions in the candidate's actual projects, skills, and experience.
- Support both technical and project-specific interview preparation.

### 7. Human-in-the-Loop Resume Tailoring Agent
- Implemented using **LangGraph** with persistent workflow checkpoints.
- Analyze the candidate's resume against a target job description.
- Retrieve relevant project information from public GitHub repositories and README files.
- Generate tailored resume bullet points and a customized cover letter paragraph.
- Present suggested changes through a side-by-side comparison interface.
- Pause execution using LangGraph's `interrupt()` mechanism for human review.
- Allow users to edit, approve, or reject generated suggestions.
- Resume the workflow from its MongoDB checkpoint after approval.
- Save approved content to the corresponding job application.

This ensures that AI-generated modifications are reviewed by the user rather than applied automatically.

### 8. Adaptive AI Mock Interviewer
- Conduct interactive, five-question mock interview sessions using LangGraph.
- Maintain conversation state and persist workflow checkpoints in MongoDB.
- Evaluate candidate responses on a 1–5 scale.
- Dynamically adjust question difficulty based on performance.
- Increase difficulty from Medium to Hard for strong responses.
- Provide Socratic hints and follow-up questions when answers need improvement.
- Generate a final Readiness Scorecard (0–100).
- Identify weak concepts and automatically add them to the candidate's study plan.

### 9. Hybrid RAG Career Copilot
An AI career assistant accessible throughout the application, combining multiple information sources to provide contextual responses.

**Three retrieval and information sources:**

- **Live Application Data:** Retrieve application statuses, upcoming deadlines, match scores, and study progress directly from MongoDB.
- **Vector Search:** Retrieve semantically relevant resume and job description chunks using MongoDB Atlas Vector Search, with source-grounded citations.
- **Web Search:** Retrieve external information for company research, technical preparation, and general career-related queries.

Additional capabilities:
- Context-aware query routing.
- LangChain-based retrieval and generation.
- LangGraph-powered conversational workflows.
- Server-Sent Events (SSE) for real-time token streaming.
- Contextual responses grounded in personal career data and retrieved documents.

---

## System Architecture

CareerLens follows a decoupled, three-service architecture separating the frontend, core application backend, and AI processing layer.

```text
                  CAREERLENS ARCHITECTURE

             React + Vite (Vercel)
                      |
             +--------+--------+
             |                 |
          REST API          SSE / REST
          (JWT Auth)         (JWT Auth)
             |                 |
             v                 v
    Node.js / Express       Python FastAPI
       (Render)                (Render)
             |                 |
       +-----+------+    +------+----------------+
       |            |    |      |                |
    Authentication  |  LangChain LangGraph   Hybrid RAG
    Application CRUD|  Parsers   Agents       Copilot
    Resume Upload   |    |      |                |
    Skill Matcher   |    +------+----------------+
       |            |           |
       +------------+-----------+
                    |
                    v
              MongoDB Atlas
                    |
          +---------+----------+
          |         |          |
        User      RAG       Checkpoints
        Data     Vectors    & Workflow State
          |
       Cloudinary
     (Resume Files)
```

**Service Responsibilities**

| Service | Responsibilities |
|---|---|
| React + Vite | User interface, application dashboard, resume management, AI interactions |
| Node.js + Express | Authentication, application CRUD, file uploads, deterministic matching, AI service integration |
| Python + FastAPI | Resume/JD parsing, embeddings, RAG, AI agents, interview workflows |
| MongoDB Atlas | Application data, user profiles, vector storage, and persistent agent state |
| Cloudinary | Resume document storage |

---

## Technology Stack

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
| Database | MongoDB Atlas |
| File Storage | Cloudinary |
| Integrations | Google Calendar API, GitHub, Web Search |
| Deployment | Vercel, Render, Docker |

---

## Project Structure

```text
CareerLens/
│
├── client/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── store/
│   │   ├── services/
│   │   └── ...
│   ├── public/
│   └── package.json
│
├── server/
│   ├── controllers/
│   ├── models/
│   ├── routes/
│   ├── middleware/
│   ├── services/
│   ├── config/
│   └── package.json
│
├── ai-service/
│   ├── app/
│   │   ├── api/
│   │   ├── agents/
│   │   ├── chains/
│   │   ├── rag/
│   │   ├── parsers/
│   │   ├── models/
│   │   └── main.py
│   ├── requirements.txt
│   └── Dockerfile
│
└── README.md
```

---

## Getting Started

Follow these instructions to run CareerLens locally.

### Prerequisites

Make sure you have the following installed:

- Node.js 20+
- Python 3.11+
- MongoDB Atlas account
- Google Gemini API key
- Cloudinary account
- Git

**MongoDB Vector Search Configuration**

Create a MongoDB Atlas Vector Search index with the following configuration:

| Setting | Value |
|---|---|
| Collection | `rag_chunks` |
| Index Name | `vector_index` |
| Vector Dimensions | 768 |
| Similarity | cosine |
| Filter Fields | `user_id`, `collection_type`, `application_id` |

### 1. Clone the Repository

```bash
git clone https://github.com/Sivangi77/CareerLens.git
cd CareerLens
```

### 2. Set Up the AI Microservice

```bash
cd ai-service

python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt

uvicorn app.main:app --reload --port 8000
```

Create an `.env` file inside `ai-service/`:

```env
PORT=8000
ENVIRONMENT=development

MONGODB_URI=your_mongodb_uri
JWT_SECRET=your_shared_jwt_secret

GEMINI_API_KEY=your_gemini_api_key

INTERNAL_SERVICE_SECRET=your_internal_secret
FRONTEND_URL=http://localhost:5173
```

### 3. Set Up the Express Backend

Open a new terminal:

```bash
cd server

npm install
npm run dev
```

Create an `.env` file inside `server/`:

```env
PORT=5000

MONGODB_URI=your_mongodb_uri
JWT_SECRET=your_shared_jwt_secret

CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret

AI_SERVICE_URL=http://localhost:8000
INTERNAL_SERVICE_SECRET=your_internal_secret
```

### 4. Set Up the React Frontend

Open another terminal:

```bash
cd client

npm install
npm run dev
```

Create an `.env` file inside `client/`:

```env
VITE_API_BASE_URL=http://localhost:5000/api
VITE_AI_SERVICE_URL=http://localhost:8000
```

### 5. Access the Application

Once all three services are running:

| Service | Local URL |
|---|---|
| React Frontend | http://localhost:5173 |
| Express Backend | http://localhost:5000 |
| FastAPI Service | http://localhost:8000 |
| FastAPI Swagger Docs | http://localhost:8000/docs |

---

## Environment Configuration

Before running the application, ensure that:

1. MongoDB Atlas is accessible and the required Vector Search index is configured.
2. The same `JWT_SECRET` is configured in both backend services.
3. The same `INTERNAL_SERVICE_SECRET` is configured in Express and FastAPI.
4. Gemini API credentials are valid.
5. Cloudinary credentials are configured for resume uploads.
6. Frontend and backend URLs are correctly configured for local development or deployment.

**Security Note:** Never commit `.env` files, API keys, database credentials, JWT secrets, or internal service secrets to GitHub.

---

## Deployment

CareerLens uses a distributed deployment architecture.

| Component | Platform | Deployment |
|---|---|---|
| Frontend | Vercel | React + Vite |
| Express Backend | Render | Node.js service |
| AI Microservice | Render | Dockerized FastAPI service |
| Database | MongoDB Atlas | Managed database and vector search |
| File Storage | Cloudinary | Cloud-based document storage |

The Express backend communicates with the FastAPI service through an internal service bridge protected by a shared secret.

The frontend communicates with both backend services through authenticated REST requests and SSE connections.

---

## Key Engineering Concepts

The project brings together several important software engineering and AI concepts:

- **Microservices Architecture:** Separating application logic from AI processing.
- **REST API Development:** Building modular APIs for authentication, applications, and AI functionality.
- **JWT Authentication:** Securing communication between services.
- **Deterministic Algorithms:** Implementing transparent and reproducible skill-matching logic.
- **Structured LLM Outputs:** Using Pydantic schemas for validated AI-generated data.
- **Retrieval-Augmented Generation:** Combining embeddings, vector search, and contextual generation.
- **Agentic AI:** Building multi-step AI workflows using LangGraph.
- **Human-in-the-Loop:** Incorporating user review and approval into AI execution.
- **Persistent Workflows:** Saving and resuming agent execution using MongoDB checkpoints.
- **Real-Time Communication:** Streaming AI responses using Server-Sent Events.
- **External API Integration:** Connecting Google Calendar, GitHub, and web search.
- **Cloud Deployment:** Deploying independently managed frontend and backend services.

---


## Author

**Sivangi Kashyap**


---

**CareerLens — From Job Discovery to Interview Readiness.**