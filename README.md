# JobNest - AI-Powered Recruitment and Job Matching Platform

JobNest is an AI-powered recruitment and job management platform developed as a Final Year Project. It aims to simplify and improve the recruitment process by connecting candidates, Human Resource (HR) professionals, and administrators through a centralized web application.

The platform provides job management, candidate profiles, resume management, CV parsing, structured data extraction, AI-assisted job matching, and candidate-job recommendations.

JobNest is designed to make recruitment more organized, efficient, and data-driven by combining traditional recruitment workflows with AI and Natural Language Processing (NLP) techniques.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Project Objectives](#project-objectives)
3. [User Roles](#user-roles)
4. [Key Features](#key-features)
5. [AI and Machine Learning Components](#ai-and-machine-learning-components)
6. [Matching Systems](#matching-systems)
7. [Technology Stack](#technology-stack)
8. [System Architecture](#system-architecture)
9. [Database and Main Modules](#database-and-main-modules)
10. [API Endpoints](#api-endpoints)
11. [Authentication and Authorization](#authentication-and-authorization)
12. [Project Structure](#project-structure)
13. [Installation and Setup](#installation-and-setup)
14. [Running the Application](#running-the-application)
15. [AI Model Configuration](#ai-model-configuration)
16. [Current Development Status](#current-development-status)
17. [Future Enhancements](#future-enhancements)
18. [Project Purpose](#project-purpose)

---

## Project Overview

The traditional recruitment process often requires HR professionals to manually review resumes, compare candidate qualifications with job requirements, and identify suitable applicants.

This process can become time-consuming and difficult when a large number of candidates apply for a job.

JobNest addresses these challenges by introducing an AI-assisted recruitment system.

The platform allows:

- Candidates to create and manage their professional profiles.
- Candidates to upload and manage their resumes.
- HR professionals to create and manage job vacancies.
- Administrators to manage system data and recruitment categories.
- The system to extract structured information from uploaded resumes.
- Extracted resume information to be compared with predefined master records.
- Candidate applications to be evaluated against job requirements.
- Candidates to receive job recommendations based on their profiles.

The primary goal is to support recruitment decisions through structured data processing and AI-assisted matching.

---

## Project Objectives

The main objectives of JobNest are:

1. Develop a centralized recruitment platform for candidates and HR professionals.
2. Provide secure authentication and role-based access.
3. Simplify job creation, publication, and application management.
4. Extract useful information from uploaded CVs.
5. Convert unstructured resume information into structured candidate data.
6. Match extracted information with predefined database records.
7. Evaluate candidate suitability against job descriptions.
8. Generate candidate-job recommendations using structured and semantic matching.
9. Reduce manual effort during the initial screening process.
10. Provide a foundation for AI-powered recruitment and interview assessment features.

---

## User Roles

JobNest supports three main user roles.

### 1. Candidate

Candidates can:

- Register and log in to the platform.
- Create and manage their professional profiles.
- Upload and manage resumes.
- View available job opportunities.
- Search and filter jobs.
- Apply for available positions.
- Manage their applications.
- Manage profile skills, qualifications, languages, and experience.
- Process their CVs and review extracted information.
- Receive job recommendations through the recommendation engine.

### 2. HR

HR professionals can:

- Access the HR dashboard.
- Create and manage job vacancies.
- Define job requirements.
- Specify required experience.
- Set minimum matching scores.
- Define job application deadlines.
- Review candidate applications.
- Evaluate candidate applications against job requirements.
- Review matching results to support recruitment decisions.

### 3. Administrator

The administrator is responsible for managing the platform and its centralized data.

Administrative responsibilities include:

- Managing system users.
- Managing skills.
- Managing qualifications.
- Managing languages.
- Managing job categories.
- Managing job subcategories.
- Maintaining standardized master records used by the matching system.

---

## Key Features

### 1. Authentication and User Management

JobNest uses a custom Django User model with email-based authentication.

Main capabilities:

- User registration.
- User login.
- User logout.
- User profile retrieval.
- Role-based user identification.
- JWT-based authentication.
- Separate candidate and HR profiles.

The system uses JSON Web Tokens (JWT) through Django REST Framework SimpleJWT.

### 2. Candidate Profile Management

Candidates can maintain their professional information through the candidate dashboard.

Profile information includes:

- Full name.
- Email address.
- Phone number.
- Date of birth.
- Gender.
- Address.
- Profile picture.
- Professional headline.
- Professional summary.

The profile picture is treated as a permanent identity reference after its initial upload. Candidate-side replacement is restricted to support the planned identity-verification functionality.

### 3. Resume Management

Candidates can upload and manage their resumes.

Supported document formats:

- PDF
- DOCX

The resume upload functionality includes file validation and a maximum file size limit of 5 MB.

Candidates can use their stored resume while applying for jobs.

### 4. Job Management

HR professionals can create and manage job vacancies.

Job information includes:

- Job title.
- Job description.
- Required experience.
- Minimum matching score.
- Application deadline.
- Job category.
- Job subcategory.
- HR account associated with the job.

Job categories and subcategories help organize vacancies and improve job discovery.

### 5. Job Search and Filtering

The platform provides a public job listing interface.

Candidates can:

- Browse available jobs.
- View job details.
- Filter jobs by category.
- Filter jobs by subcategory.
- Review job requirements.
- Access the application process.

### 6. Job Application Management

Candidates can apply for jobs using an existing resume or by uploading a new resume during the application process.

The workflow includes:

1. Validate the candidate.
2. Validate the selected job.
3. Check whether the candidate has already applied.
4. Validate the selected resume or uploaded document.
5. Create the application record.
6. Store the application status and application date.

Application statuses include:

- Applied
- Shortlisted
- Rejected
- Hired

### 7. CV Parsing and Processing

JobNest includes a CV parsing and processing module that extracts useful information from uploaded resumes.

The purpose of this module is to transform unstructured resume content into structured information that can be stored and used by other system components.

The processing workflow includes:

1. Extract text from the uploaded PDF or DOCX resume.
2. Identify relevant personal and professional information.
3. Extract skills.
4. Extract qualifications.
5. Extract languages.
6. Extract experience information.
7. Prepare structured professional information.
8. Compare extracted data against JobNest master records.
9. Present matching and unmatched information for review.
10. Allow the candidate to review and confirm the extracted information.
11. Save confirmed information to the candidate's profile.

### 8. Master Data Matching

The extracted CV information is compared with predefined master records in the database.

The main matching categories are:

- Skills
- Qualifications
- Languages

The system distinguishes between matched and unmatched records.

For example:

If a resume contains a skill that matches an existing JobNest skill record, the corresponding master record can be selected.

If an extracted value does not match an available master record, it is presented as unmatched for review.

This approach helps maintain standardized information across candidate profiles and reduces duplicate or inconsistent records.

### 9. Candidate Experience Management

The system extracts and manages professional experience information from candidate resumes.

Experience information can include:

- Company name.
- Job designation.
- Start date.
- End date.

This information is structured so it can be used by the candidate profile and recruitment evaluation modules.

---

## AI and Machine Learning Components

JobNest incorporates AI and NLP-based functionality to improve resume processing and candidate-job matching.

The AI-related modules are organized separately from the main recruitment workflows.

### 1. CV Parsing

The CV parser processes uploaded resumes and extracts relevant information.

Its processing pipeline includes document text extraction, information identification, normalization, and structured output generation.

The extracted information is prepared for comparison with JobNest's database records.

### 2. NLP-Based Information Processing

Natural Language Processing techniques are used as part of the resume processing and text-matching functionality.

The overall objective is to identify useful information from unstructured resume content and prepare it for structured processing.

### 3. Semantic Text Matching

JobNest uses the Sentence Transformers approach for semantic similarity calculations in its recommendation engine.

The configured local model is:

**all-MiniLM-L6-v2**

This model generates text embeddings that can be compared using cosine similarity.

Semantic matching allows the recommendation engine to compare the meaning of candidate information with job descriptions rather than relying only on exact keyword matches.

### 4. Local AI Model Execution

The job matching Sentence Transformer model is stored locally in the backend.

This approach is intended to avoid downloading the model from Hugging Face every time the application starts.

Configured model directory:

`backend/ai_models/job_matching_model`

The application loads the model from its local directory.

---

## Matching Systems

JobNest contains two related but separate matching systems.

### 1. CV-to-Job Application Evaluation

This matching system evaluates a specific candidate application against the requirements of the associated job.

The evaluation workflow is initiated using an application ID.

The system retrieves the application and delegates the evaluation to the matching service.

The evaluation considers three major components:

| Component | Weight |
|---|---:|
| Skills Matching | 50% |
| Experience Matching | 30% |
| Qualification Matching | 20% |
| **Total** | **100%** |

The component scores are combined into a weighted total score.

The resulting score is compared with the minimum score defined for the job.

The evaluation can produce a verdict such as:

- Accepted
- Rejected

The evaluation result includes information such as:

- Candidate information.
- Job information.
- Matching ID.
- Skills score.
- Experience score.
- Qualification score.
- Total matching score.
- Matched skills.
- Missing skills.
- Matched qualifications.
- Missing qualifications.
- Candidate experience.
- Required experience.
- Evaluation verdict.

The evaluation workflow also saves matching information through the recruitment matching service.

**Note:** The workflow and testing interface have been implemented and tested locally. The matching service contains the actual evaluation logic.

### 2. Candidate-to-Job Recommendation Engine

The recommendation engine identifies jobs that may be suitable for a candidate.

Unlike application evaluation, this system analyzes a candidate's profile against available job opportunities.

It combines structured matching and semantic similarity.

#### Structured Matching

Structured matching compares database IDs rather than depending only on text names.

The main structured components are:

- Candidate skills against required job skills.
- Candidate qualifications against required job qualifications.

This approach helps maintain consistency when comparing candidate and job records.

#### Semantic Matching

Semantic matching compares the candidate's professional information with job-related text.

The current recommendation design includes:

- Candidate professional headline against job title and description.
- Candidate professional summary against job description.

Sentence Transformer embeddings and cosine similarity are used for semantic comparison.

#### Recommendation Score Weights

The current recommendation scoring design uses the following weights:

| Component | Weight |
|---|---:|
| Skills Matching | 40% |
| Qualifications Matching | 20% |
| Headline Semantic Matching | 15% |
| Summary Semantic Matching | 25% |
| **Total** | **100%** |

The final recommendation score is calculated by the backend.

The recommendation dashboard displays the calculated score and its component results.

The recommendation testing endpoint is available at:

`GET /api/recommendations/test-data/`

The recommendation engine is being refined further, including threshold-based filtering and sorting of recommended jobs.

---

## Technology Stack

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Django 6.1.2 | Backend framework |
| Django REST Framework | REST API development |
| SimpleJWT | JWT authentication |
| SQLite | Development database |

### Frontend

| Technology | Purpose |
|---|---|
| Next.js 16.5.0 | Frontend framework |
| React | User interface development |
| Tailwind CSS | UI styling |
| JavaScript | Frontend functionality |

### AI and NLP

| Technology | Purpose |
|---|---|
| Sentence Transformers | Semantic text embeddings |
| all-MiniLM-L6-v2 | Semantic similarity model |
| Cosine Similarity | Text similarity calculation |
| NLP processing | Resume information extraction and text processing |

### Development Tools

- Visual Studio Code
- Git
- GitHub
- Python Virtual Environment
- Browser Developer Tools
- Django Development Server
- Next.js Development Server

---

## System Architecture

JobNest follows a frontend-backend architecture.

The frontend communicates with the Django backend through REST APIs.

The backend is responsible for authentication, business logic, database operations, resume processing, matching calculations, and application workflows.

The frontend displays the information and provides interfaces for candidates, HR professionals, and administrators.

### High-Level Architecture

```text
                JOBNEST PLATFORM
                       |
          +------------+------------+
          |                         |
      FRONTEND                  BACKEND
      Next.js                    Django
          |                         |
          |                    REST APIs
          |                         |
          +------------ API --------+
                                    |
                    +---------------+---------------+
                    |               |               |
                 Accounts        Jobs           Dashboards
                    |               |               |
                    +---------------+---------------+
                                    |
                              AI SERVICES
                                    |
                    +---------------+---------------+
                    |               |               |
                 CV Parser     Matching       Recommendations
                                Service           Engine
                    |               |               |
                    +---------------+---------------+
                                    |
                               DATABASE
                                 SQLite
```

---

## Database and Main Modules

The backend is divided into separate Django applications to keep responsibilities organized.

### Accounts Module

Responsible for:

- Custom User model.
- User authentication.
- Candidate profile.
- HR profile.
- User registration and login.

### Jobs Module

Responsible for:

- Job records.
- Job descriptions.
- Job requirements.
- Job categories.
- Job subcategories.
- Public job listing functionality.

### Master Data Module

Responsible for centralized records, including:

- Skills.
- Qualifications.
- Languages.
- Job categories.
- Job subcategories.

### Dashboards Module

Responsible for dashboard-related functionality and candidate profile operations.

### AI Services Module

Responsible for AI-related services such as:

- CV parsing.
- Question generation.
- Answer scoring.

### Recommendations Module

Responsible for candidate-to-job recommendation functionality.

Main components include:

- Candidate data preparation.
- Job data preparation.
- Structured matching.
- Semantic matching.
- Final recommendation score calculation.

### Workflows Module

Responsible for coordinating recruitment workflows.

Main workflow components include:

- Job application workflow.
- Application evaluation workflow.

### Hiring Module

Contains recruitment-related matching services used during application evaluation.

---

## API Endpoints

The following endpoints are part of the currently implemented API functionality.

### Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/register/` | Register a user |
| POST | `/api/auth/login/` | Authenticate a user |
| POST | `/api/auth/logout/` | Log out a user |
| GET | `/api/auth/me/` | Retrieve authenticated user information |

### Jobs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/jobs/` | Retrieve available jobs |

### Candidate Profile

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/dashboards/candidate/my-profile/` | Retrieve candidate profile |
| PATCH | `/api/dashboards/candidate/my-profile/update/` | Update candidate profile |

### Candidate Recommendations

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/recommendations/test-data/` | Test candidate-job matching results |

### Job Application Workflow

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/workflows/apply-job/` | Submit a job application |
| POST | `/api/workflows/evaluate-application/<application_id>/` | Evaluate a candidate application |

### Application Listing

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/applications/` | Retrieve applications for the evaluation testing interface |

**Note:** These endpoints represent the routes identified in the current implementation. Additional endpoints may exist in other application modules.

---

## Authentication and Authorization

JobNest uses JWT-based authentication.

The backend uses Django REST Framework SimpleJWT.

The authentication process generally follows these steps:

1. A user registers or logs in.
2. The backend validates the user's credentials.
3. JWT tokens are returned by the authentication API.
4. The frontend stores the access token in local storage.
5. Authenticated API requests include the token in the Authorization header.
6. The backend validates the token before processing protected requests.

Example request header:

```http
Authorization: Bearer <access_token>
```

The custom User model supports the following roles:

- Admin
- HR
- Candidate

Role-based checks are used to restrict access to role-specific functionality.

---

## Project Structure

The project follows a separate frontend and backend structure.

A simplified overview is shown below:

```text
JobNest/
|
|-- backend/
|   |
|   |-- backend/
|   |   |-- settings.py
|   |   |-- urls.py
|   |   |
|   |   |-- ai_models/
|   |       |-- job_matching_model/
|   |
|   |-- apps/
|   |   |
|   |   |-- accounts/
|   |   |-- dashboards/
|   |   |-- jobs/
|   |   |-- masterdata/
|   |   |-- ai_services/
|   |   |-- recommendations/
|   |   |-- workflows/
|   |   |-- hiring/
|   |
|   |-- manage.py
|   |-- requirements.txt
|   |
|
|-- frontend/
|   |
|   |-- app/
|   |-- components/
|   |-- public/
|   |-- package.json
|   |
|   |-- .env.local
|
|-- README.md
```

This is a simplified logical overview. Individual applications may contain additional models, serializers, services, views, URLs, migrations, and frontend components.

---

## Installation and Setup

Follow the steps below to run JobNest locally.

### Prerequisites

Make sure the following software is installed:

- Python 3.13 or compatible version.
- Node.js and npm.
- Git.
- A code editor such as Visual Studio Code.

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
```

Navigate to the project directory:

```bash
cd JobNest
```

### 2. Backend Setup

Navigate to the directory containing the Django `manage.py` file.

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```bash
.venv\Scripts\activate
```

Activate the environment on Linux or macOS:

```bash
source .venv/bin/activate
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Apply database migrations:

```bash
python manage.py migrate
```

Create an administrator account:

```bash
python manage.py createsuperuser
```

Run the Django development server:

```bash
python manage.py runserver
```

The backend will normally be available at:

```text
http://127.0.0.1:8000/
```

### 3. Frontend Setup

Open another terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install frontend dependencies:

```bash
npm install
```

Create a `.env.local` file in the frontend directory:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the Next.js development server:

```bash
npm run dev
```

The frontend will normally be available at:

```text
http://localhost:3000/
```

### 4. Access the Application

After starting both servers:

- Frontend: `http://localhost:3000/`
- Backend: `http://127.0.0.1:8000/`

Make sure the backend is running before testing frontend features that require API communication.

---

## AI Model Configuration

JobNest uses a locally stored Sentence Transformer model for semantic recommendation calculations.

The configured model directory is:

```text
backend/ai_models/job_matching_model/
```

The recommendation service loads the model from the local directory instead of requiring a model download during normal application execution.

Make sure the model directory is present before testing semantic recommendation functionality.

---

## Current Development Status

The following table summarizes the current implementation status.

| Feature | Development Status |
|---|---|
| Custom User Authentication | Implemented |
| JWT Authentication | Implemented |
| Candidate Profile Management | Implemented |
| HR Profile Management | Implemented |
| Resume Upload and Management | Implemented |
| Job Management | Implemented |
| Job Categories and Subcategories | Implemented |
| Job Search and Filtering | Implemented |
| Candidate Application Workflow | Implemented |
| CV Parsing and Information Extraction | Implemented |
| Master Data Matching | Implemented |
| Candidate Review and Confirmation of CV Data | Implemented |
| Candidate Skills Management | Implemented |
| Candidate Qualifications Management | Implemented |
| Candidate Languages Management | Implemented |
| Candidate Experience Management | Implemented |
| CV-to-Job Application Evaluation Workflow | Implemented and locally tested |
| Matching Score and Verdict Display | Implemented in testing interface |
| Candidate-to-Job Recommendation Engine | Implemented as a testable module |
| Threshold-Based Job Recommendation Filtering | In Progress |
| Recommendation Integration into Candidate Dashboard | Further integration planned |
| Live Identity Verification | Planned |
| AI-Assisted Interview System | Planned |

Development status may change as additional modules are integrated and tested.

---

## Future Enhancements

JobNest is designed to support further improvements in AI-assisted recruitment.

Planned enhancements include:

### 1. Improved Job Recommendations

- Filter jobs using a configurable matching threshold.
- Sort recommended jobs by matching score.
- Display suitable job opportunities in the candidate dashboard.
- Improve recommendation explanations.

### 2. Automated Application Processing

Improve the integration between CV parsing, candidate data confirmation, job applications, and application evaluation.

### 3. Identity Verification

Develop a live camera-based identity verification system.

The planned system will use the candidate's original profile picture as the reference image for face verification.

### 4. AI-Assisted Interview System

Potential interview functionality includes:

- Random interview question generation.
- Multiple voice tracks.
- Live video interview functionality.
- Candidate answer evaluation.
- Interview assessment.

### 5. Additional Interview Integrity Checks

Further planned research and development includes:

- Face matching.
- Lip movement and voice consistency checks.
- Detection of suspicious AI-generated interview answers.
- Additional interview monitoring functionality.

These features are part of the future development roadmap and should not be considered fully implemented until their integration and testing are complete.

---

## Project Purpose

JobNest is developed to demonstrate how modern web development, database management, Artificial Intelligence, and Natural Language Processing can be combined to improve recruitment workflows.

Instead of relying entirely on manual resume screening, JobNest introduces structured resume processing and AI-assisted matching to help identify potentially suitable candidates.

The platform provides a foundation for a more organized, efficient, and intelligent recruitment process.

---

## Developer

**Project Name:** JobNest  
**Project Type:** Final Year Project  
**Domain:** Artificial Intelligence, Recruitment, Web Development, and Natural Language Processing

---

**JobNest - Making Recruitment Smarter with AI.**