# Requirements Document

## Introduction

The Hackathon Project Evaluator is a full-stack web application that enables judges and reviewers to upload a hackathon project as a ZIP file alongside a problem statement. The system extracts and analyzes the project code, then uses AI to generate a structured evaluation report with a weighted score breakdown and actionable insights. The application includes user authentication, a project dashboard, and interactive visualizations.

## Glossary

- **Evaluator**: The full-stack web application described in this document.
- **User**: An authenticated person who submits projects for evaluation.
- **Project**: A hackathon submission consisting of source code packaged as a ZIP archive.
- **Problem_Statement**: A textual description of the challenge the project is intended to solve.
- **Evaluation_Report**: The structured output produced by the AI analysis, containing scores, insights, and feature comparisons.
- **Auth_Service**: The backend component responsible for user registration, login, and JWT management.
- **Upload_Service**: The backend component responsible for receiving, validating, and storing uploaded ZIP files.
- **ZIP_Processor**: The backend component responsible for extracting ZIP archives and cataloguing their contents.
- **Code_Analyzer**: The backend component responsible for counting files, lines, detecting languages, and identifying project structure.
- **AI_Evaluator**: The backend component that communicates with the OpenAI API to generate evaluation content.
- **Scoring_Engine**: The backend component that computes the weighted total score and per-category scores.
- **Dashboard**: The frontend page that displays the Evaluation_Report, score charts, and AI insights.
- **JWT**: JSON Web Token used to authenticate API requests after login.
- **MongoDB**: The document database used to persist users, projects, and evaluation results.

---

## Requirements

### Requirement 1: User Registration

**User Story:** As a new visitor, I want to create an account, so that I can submit and track my project evaluations.

#### Acceptance Criteria

1. THE Auth_Service SHALL expose a `POST /auth/signup` endpoint that accepts a unique email address and a plaintext password.
2. WHEN a signup request is received with a valid email and a password of at least 8 characters, THE Auth_Service SHALL hash the password using bcrypt and persist the user record in MongoDB.
3. WHEN a signup request is received with an email that already exists in MongoDB, THE Auth_Service SHALL return HTTP 409 with a descriptive error message.
4. IF the signup request body is missing the email or password field, THEN THE Auth_Service SHALL return HTTP 422 with a field-level validation error.
5. WHEN a user record is successfully created, THE Auth_Service SHALL return HTTP 201 and a JWT valid for 24 hours.

---

### Requirement 2: User Login

**User Story:** As a registered user, I want to log in with my credentials, so that I can access the evaluation features.

#### Acceptance Criteria

1. THE Auth_Service SHALL expose a `POST /auth/login` endpoint that accepts an email and plaintext password.
2. WHEN a login request is received with a matching email and correct password, THE Auth_Service SHALL return HTTP 200 and a JWT valid for 24 hours.
3. WHEN a login request is received with an unrecognised email or an incorrect password, THE Auth_Service SHALL return HTTP 401 with a generic "Invalid credentials" message.
4. IF the login request body is missing the email or password field, THEN THE Auth_Service SHALL return HTTP 422 with a field-level validation error.
5. THE Auth_Service SHALL verify passwords by comparing the plaintext input against the bcrypt hash stored in MongoDB.

---

### Requirement 3: JWT-Protected Routes

**User Story:** As the system, I want all project-related endpoints to require authentication, so that only authorised users can submit and view evaluations.

#### Acceptance Criteria

1. WHILE a request to any `/upload`, `/analyze`, or `/result/{id}` endpoint is being processed, THE Auth_Service SHALL validate the JWT present in the `Authorization: Bearer` header.
2. IF a request arrives at a protected endpoint without a valid JWT, THEN THE Auth_Service SHALL return HTTP 401 before the request reaches any business logic.
3. WHEN a JWT is valid, THE Auth_Service SHALL extract the user ID from the token payload and make it available to downstream services.

---

### Requirement 4: ZIP File Upload

**User Story:** As a user, I want to upload a ZIP file containing my project, so that the system can analyse its contents.

#### Acceptance Criteria

1. THE Upload_Service SHALL expose a `POST /upload` endpoint that accepts a multipart form containing a ZIP file and a Problem_Statement string.
2. WHEN an upload request is received, THE Upload_Service SHALL verify that the uploaded file has a `.zip` extension and a `application/zip` or `application/x-zip-compressed` MIME type.
3. IF the uploaded file does not pass the ZIP validation check, THEN THE Upload_Service SHALL return HTTP 400 with the message "Invalid file type. Only .zip files are accepted."
4. WHEN a valid ZIP file is received, THE Upload_Service SHALL store the file in a structured directory named after a unique project ID on the server filesystem.
5. WHEN the file is stored successfully, THE Upload_Service SHALL persist a project record in MongoDB containing the project ID, uploader user ID, Problem_Statement, upload timestamp, and file path.
6. WHEN the project record is persisted, THE Upload_Service SHALL return HTTP 201 with the project ID.
7. IF the ZIP file exceeds 50 MB, THEN THE Upload_Service SHALL return HTTP 413 with the message "File size exceeds the 50 MB limit."

---

### Requirement 5: ZIP Extraction and Language Detection

**User Story:** As the system, I want to extract and catalogue the uploaded ZIP contents, so that the Code_Analyzer has structured data to work with.

#### Acceptance Criteria

1. WHEN a project ID is submitted for analysis, THE ZIP_Processor SHALL extract the ZIP archive into a dedicated subdirectory named after the project ID.
2. THE ZIP_Processor SHALL traverse all extracted files and record each file's relative path, extension, and size in bytes.
3. WHEN traversal is complete, THE ZIP_Processor SHALL map file extensions to programming language names using a predefined extension-to-language table (e.g., `.py` → Python, `.js` → JavaScript, `.ts` → TypeScript, `.java` → Java, `.go` → Go, `.rs` → Rust, `.cpp` → C++, `.cs` → C#, `.rb` → Ruby, `.php` → PHP).
4. THE ZIP_Processor SHALL produce a language summary listing each detected language and the count of files written in that language.
5. IF the ZIP archive contains no recognisable source-code files, THEN THE ZIP_Processor SHALL record an empty language summary and continue processing without error.
6. IF the ZIP archive is password-protected or corrupt, THEN THE ZIP_Processor SHALL return an error status and store a descriptive failure reason in the project record.

---

### Requirement 6: Code Structure Analysis

**User Story:** As a reviewer, I want to see a structural summary of the submitted project, so that I can quickly understand its scope and organisation.

#### Acceptance Criteria

1. WHEN ZIP extraction is complete, THE Code_Analyzer SHALL count the total number of files and the total number of non-blank lines across all extracted text files.
2. THE Code_Analyzer SHALL detect whether a README file (any file whose name begins with `README`, case-insensitive, with any extension) is present in the extracted archive.
3. THE Code_Analyzer SHALL identify the top-level directory structure (maximum two levels deep) and record folder names.
4. THE Code_Analyzer SHALL record the detected language summary produced by the ZIP_Processor.
5. WHEN analysis is complete, THE Code_Analyzer SHALL persist the structural summary in the project's MongoDB record.

---

### Requirement 7: AI-Powered Evaluation

**User Story:** As a reviewer, I want the system to compare the project code against the problem statement using AI, so that I receive an objective and detailed evaluation.

#### Acceptance Criteria

1. WHEN a project's structural summary is available, THE AI_Evaluator SHALL construct a prompt containing the Problem_Statement, the language summary, the file/line counts, the README content (if present, truncated to 2000 characters), and a representative sample of up to 10 source files (each truncated to 300 lines).
2. THE AI_Evaluator SHALL send the prompt to the OpenAI Chat Completions API using the `gpt-4o` model and request a structured JSON response.
3. WHEN the OpenAI API returns a successful response, THE AI_Evaluator SHALL parse the JSON and extract: `project_summary` (string), `features_implemented` (array of strings), `missing_features` (array of strings), `strengths` (array of strings), `weaknesses` (array of strings).
4. IF the OpenAI API returns an error or times out after 60 seconds, THEN THE AI_Evaluator SHALL retry the request once and, if the retry also fails, store a failure reason in the project record and return HTTP 502.
5. WHEN the AI response is successfully parsed, THE AI_Evaluator SHALL persist the evaluation content in the project's MongoDB record.

---

### Requirement 8: Scoring Engine

**User Story:** As a reviewer, I want a weighted numerical score for each evaluation dimension, so that I can compare projects objectively.

#### Acceptance Criteria

1. WHEN AI evaluation content is available, THE Scoring_Engine SHALL compute five category scores — Problem_Match (30%), Code_Quality (20%), Execution_Structure (25%), Documentation (10%), Innovation (15%) — each on a scale of 0 to 100.
2. THE Scoring_Engine SHALL derive each category score from the AI evaluation content using a deterministic rubric: Problem_Match from the ratio of features_implemented to total features mentioned in the Problem_Statement; Code_Quality from language diversity, line count, and absence of weaknesses; Execution_Structure from directory depth, file count, and presence of configuration files; Documentation from README presence and length; Innovation from the strengths array length relative to weaknesses.
3. THE Scoring_Engine SHALL compute the total score as the weighted sum: `(Problem_Match × 0.30) + (Code_Quality × 0.20) + (Execution_Structure × 0.25) + (Documentation × 0.10) + (Innovation × 0.15)`, rounded to one decimal place.
4. WHEN scores are computed, THE Scoring_Engine SHALL persist the total score and all five category scores in the project's MongoDB record.
5. THE Scoring_Engine SHALL ensure all category scores are clamped to the range [0, 100].

---

### Requirement 9: Analysis Orchestration Endpoint

**User Story:** As a client application, I want a single endpoint to trigger the full analysis pipeline, so that I do not need to coordinate multiple calls.

#### Acceptance Criteria

1. THE Upload_Service SHALL expose a `POST /analyze` endpoint that accepts a project ID in the request body.
2. WHEN `/analyze` is called with a valid project ID belonging to the authenticated user, THE Upload_Service SHALL execute the ZIP_Processor, Code_Analyzer, AI_Evaluator, and Scoring_Engine in sequence.
3. WHEN all pipeline stages complete successfully, THE Upload_Service SHALL update the project record status to `completed` and return HTTP 200 with the project ID.
4. IF any pipeline stage fails, THEN THE Upload_Service SHALL update the project record status to `failed`, store the stage name and error message, and return HTTP 500 with a descriptive error.
5. WHILE the analysis pipeline is running, THE Upload_Service SHALL set the project record status to `processing`.

---

### Requirement 10: Result Retrieval Endpoint

**User Story:** As a client application, I want to retrieve a completed Evaluation_Report by project ID, so that I can display it on the Dashboard.

#### Acceptance Criteria

1. THE Upload_Service SHALL expose a `GET /result/{id}` endpoint.
2. WHEN `/result/{id}` is called with a valid project ID belonging to the authenticated user and the project status is `completed`, THE Upload_Service SHALL return HTTP 200 with the full Evaluation_Report as JSON.
3. IF the project ID does not exist or belongs to a different user, THEN THE Upload_Service SHALL return HTTP 404.
4. WHEN the project status is `processing`, THE Upload_Service SHALL return HTTP 202 with a status field set to `"processing"`.
5. WHEN the project status is `failed`, THE Upload_Service SHALL return HTTP 200 with a status field set to `"failed"` and the stored error details.

---

### Requirement 11: Authentication UI

**User Story:** As a user, I want modern login and signup pages with smooth animations, so that the application feels polished and professional.

#### Acceptance Criteria

1. THE Evaluator SHALL render a `/login` route displaying an email input, a password input, and a submit button.
2. THE Evaluator SHALL render a `/signup` route displaying an email input, a password input, a confirm-password input, and a submit button.
3. WHEN the login or signup form card is hovered, THE Evaluator SHALL apply a subtle 3D tilt effect using CSS perspective transforms, with a maximum tilt angle of 10 degrees.
4. WHEN a route transition occurs between `/login` and `/signup`, THE Evaluator SHALL animate the card using a fade-and-scale transition with a duration of 300 ms using Framer Motion.
5. IF the login or signup API call returns an error, THEN THE Evaluator SHALL display the error message inline below the form without a full page reload.
6. WHEN login or signup succeeds, THE Evaluator SHALL store the JWT in `localStorage` and redirect the user to the `/upload` route.

---

### Requirement 12: Upload UI

**User Story:** As a user, I want a clear upload interface, so that I can submit my project and problem statement without confusion.

#### Acceptance Criteria

1. THE Evaluator SHALL render a `/upload` route with a drag-and-drop zone that accepts `.zip` files and a textarea for the Problem_Statement.
2. WHEN a file is dragged over the drop zone, THE Evaluator SHALL highlight the zone with a border colour change animated over 150 ms.
3. WHEN a non-ZIP file is dropped onto the drop zone, THE Evaluator SHALL display the message "Only .zip files are accepted" without submitting the form.
4. WHEN the upload form is submitted, THE Evaluator SHALL call `POST /upload`, display a loading spinner, and then automatically call `POST /analyze` upon a successful upload response.
5. WHEN the analysis completes, THE Evaluator SHALL navigate the user to `/result/{id}` for the newly created project.
6. IF either API call fails, THEN THE Evaluator SHALL display the server error message and allow the user to retry.

---

### Requirement 13: Dashboard and Results UI

**User Story:** As a reviewer, I want an interactive dashboard displaying the full Evaluation_Report, so that I can quickly understand the project's strengths and gaps.

#### Acceptance Criteria

1. THE Evaluator SHALL render a `/result/{id}` route that calls `GET /result/{id}` on mount and displays the Evaluation_Report.
2. THE Evaluator SHALL display the total score prominently as a circular progress indicator showing the numeric value and a colour-coded arc (green ≥ 70, amber 40–69, red < 40).
3. THE Evaluator SHALL display the five category scores as a bar chart with labelled axes, using Recharts or a comparable charting library bundled with the frontend.
4. THE Evaluator SHALL display the AI-generated `project_summary`, `features_implemented`, `missing_features`, `strengths`, and `weaknesses` in clearly labelled, visually distinct card sections.
5. WHEN the project status is `processing`, THE Evaluator SHALL poll `GET /result/{id}` every 3 seconds and display an animated loading state until the status changes to `completed` or `failed`.
6. THE Evaluator SHALL be fully responsive, rendering correctly on viewport widths from 320 px to 1920 px.
7. WHEN the Dashboard is first rendered, THE Evaluator SHALL animate each card section into view using a staggered slide-up transition with Framer Motion, with a 100 ms delay between each card.

---

### Requirement 14: Parser and Serializer Integrity

**User Story:** As the system, I want all data serialized to and deserialized from MongoDB and the OpenAI API to be structurally consistent, so that no data is silently lost or corrupted.

#### Acceptance Criteria 

1. THE AI_Evaluator SHALL validate that the JSON response from the OpenAI API contains all required fields (`project_summary`, `features_implemented`, `missing_features`, `strengths`, `weaknesses`) before persisting.
2. IF the OpenAI API response is missing any required field, THEN THE AI_Evaluator SHALL substitute an empty string or empty array for the missing field and log a warning.
3. THE Upload_Service SHALL serialize all MongoDB documents to JSON using a consistent schema, ensuring ObjectId fields are converted to strings before being returned in API responses.
4. FOR ALL Evaluation_Report objects stored in MongoDB, retrieving the document via `GET /result/{id}` and re-serializing it SHALL produce a JSON object structurally equivalent to the one originally stored (round-trip property).
