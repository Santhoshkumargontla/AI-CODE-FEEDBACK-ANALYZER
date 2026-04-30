# Tasks

## Task List

- [x] 1. Project Scaffolding and Configuration
  - [x] 1.1 Initialize FastAPI backend project structure with directories: `auth/`, `upload/`, `pipeline/`, `models/`
  - [x] 1.2 Create `config.py` using pydantic-settings to load environment variables (MONGO_URI, JWT_SECRET, OPENAI_API_KEY, UPLOAD_DIR)
  - [x] 1.3 Create `database.py` with Motor async client, database accessor, and collection accessors for `users` and `projects`
  - [x] 1.4 Create `main.py` with FastAPI app factory, CORS middleware, and router registration
  - [x] 1.5 Initialize React frontend with Vite + TypeScript, install Tailwind CSS, Framer Motion, Recharts, React Router v6, and Axios
  - [x] 1.6 Create `frontend/src/api/client.ts` with Axios instance and JWT Bearer interceptor

- [x] 2. Data Models
  - [x] 2.1 Implement `models/user.py` with `UserDocument` Pydantic model (ObjectId serialization to string)
  - [x] 2.2 Implement `models/project.py` with `ProjectDocument`, `CodeAnalysis`, `AIEvaluation`, `Scores`, `ErrorDetail`, `LanguageStat`, `FileEntry` Pydantic models

- [x] 3. Authentication Backend
  - [x] 3.1 Implement `auth/utils.py` with `hash_password()`, `verify_password()` (passlib/bcrypt), `create_jwt()`, `decode_jwt()` (python-jose)
  - [x] 3.2 Implement `auth/service.py` with `register_user()` (check duplicate email, hash password, insert to MongoDB, return JWT) and `login_user()` (lookup user, verify password, return JWT)
  - [x] 3.3 Implement `auth/router.py` with `POST /auth/signup` and `POST /auth/login` endpoints using Pydantic request/response models
  - [x] 3.4 Implement JWT dependency (`get_current_user`) for protecting routes — validates Bearer token and extracts user_id

- [x] 4. Upload Service Backend
  - [x] 4.1 Implement `upload/service.py::upload_project()` — validate MIME type and extension, check file size ≤ 50 MB, save to `uploads/{project_id}/project.zip`, insert project document to MongoDB with status=pending
  - [x] 4.2 Implement `upload/service.py::get_result()` — fetch project by id and user_id, return appropriate response based on status (completed/processing/failed/not found)
  - [x] 4.3 Implement `upload/router.py` with `POST /upload`, `POST /analyze`, and `GET /result/{id}` endpoints, all protected by JWT dependency

- [x] 5. ZIP Processor
  - [x] 5.1 Implement `pipeline/zip_processor.py::extract_zip()` — extract ZIP to `uploads/{project_id}/extracted/`, handle `BadZipFile` and encrypted ZIPs with descriptive errors
  - [x] 5.2 Implement `pipeline/zip_processor.py::catalogue_files()` — traverse extracted directory, return list of `FileEntry` (path, extension, size_bytes)
  - [x] 5.3 Implement `pipeline/zip_processor.py::detect_languages()` — map file extensions to language names using `EXTENSION_LANGUAGE_MAP`, return `List[LanguageStat]`

- [x] 6. Code Analyzer
  - [x] 6.1 Implement `pipeline/code_analyzer.py::count_files_lines()` — count total files and total non-blank lines across all text files
  - [x] 6.2 Implement `pipeline/code_analyzer.py::detect_readme()` — find any file whose name starts with "README" (case-insensitive), return (bool, content truncated to 2000 chars)
  - [x] 6.3 Implement `pipeline/code_analyzer.py::map_directory_structure()` — traverse up to 2 levels deep, return list of folder names
  - [x] 6.4 Implement `pipeline/code_analyzer.py::select_sample_files()` — select up to 10 source files, truncate each to 300 lines, return list of dicts with path and content

- [x] 7. AI Evaluator
  - [x] 7.1 Implement `pipeline/ai_evaluator.py::build_prompt()` — assemble system message and user message from `CodeAnalysis` and `problem_statement` per the prompt template in the design
  - [x] 7.2 Implement `pipeline/ai_evaluator.py::call_openai()` — call gpt-4o with `response_format={"type": "json_object"}`, 60s timeout, retry once on failure, raise on second failure
  - [x] 7.3 Implement `pipeline/ai_evaluator.py::parse_ai_response()` — extract all 5 required fields, substitute `""` or `[]` for missing/null fields, log warnings for substitutions

- [x] 8. Scoring Engine
  - [x] 8.1 Implement `pipeline/scoring_engine.py::clamp()` utility — clamp float to [0, 100]
  - [x] 8.2 Implement `pipeline/scoring_engine.py::compute_problem_match()` — `features_ratio * 100` formula
  - [x] 8.3 Implement `pipeline/scoring_engine.py::compute_code_quality()` — language diversity + line score - weakness penalty formula
  - [x] 8.4 Implement `pipeline/scoring_engine.py::compute_execution_structure()` — directory score + file score + config file bonus formula
  - [x] 8.5 Implement `pipeline/scoring_engine.py::compute_documentation()` — README presence + length formula
  - [x] 8.6 Implement `pipeline/scoring_engine.py::compute_innovation()` — strength score - weakness penalty formula
  - [x] 8.7 Implement `pipeline/scoring_engine.py::compute_scores()` — orchestrate all five category computations, compute weighted total rounded to 1 decimal place, return `Scores`

- [x] 9. Analysis Pipeline Orchestrator
  - [x] 9.1 Implement `upload/service.py::trigger_analysis()` — set status=processing, run ZIP_Processor → Code_Analyzer → AI_Evaluator → Scoring_Engine in sequence, update MongoDB at each stage, set status=completed or failed with error details

- [x] 10. Property-Based Tests (Backend)
  - [x] 10.1 Write property test for Property 1 (Password Hash Round-Trip): for any valid email and password ≥ 8 chars, hash ≠ plaintext and verify(plaintext, hash) = True, verify(other, hash) = False
  - [x] 10.2 Write property test for Property 2 (JWT Expiry Invariant): for any successful auth, decoded JWT exp ≈ iat + 86400s
  - [x] 10.3 Write property test for Property 3 (JWT Round-Trip Identity): create_jwt(user_id) then decode_jwt(token) returns original user_id
  - [x] 10.4 Write property test for Property 5 (ZIP Validation Rejects Non-ZIP Files): for any non-zip extension or wrong MIME type, upload returns 400 with no side effects
  - [x] 10.5 Write property test for Property 7 (ZIP Extraction Completeness): for any valid ZIP with N files, catalogue contains exactly N entries with correct metadata
  - [x] 10.6 Write property test for Property 8 (Language Detection Correctness): for any file set with known extensions, language summary matches EXTENSION_LANGUAGE_MAP
  - [x] 10.7 Write property test for Property 9 (Line Count Accuracy): for any collection of text files with known non-blank line counts, count_files_lines returns correct total
  - [x] 10.8 Write property test for Property 10 (README Detection Correctness): for any file set, detect_readme returns True iff a file name starts with "README" (case-insensitive)
  - [x] 10.9 Write property test for Property 11 (Prompt Completeness): for any CodeAnalysis and problem_statement, build_prompt output contains all required elements
  - [x] 10.10 Write property test for Property 12 (AI Response Parsing Completeness): for any JSON object (including missing/null fields), parse_ai_response always returns complete AIEvaluation
  - [x] 10.11 Write property test for Property 13 (Score Clamping Invariant): for any AIEvaluation and CodeAnalysis inputs, all five category scores are in [0, 100]
  - [x] 10.12 Write property test for Property 14 (Weighted Total Formula): for any five category scores, total = round(pm*0.30 + cq*0.20 + es*0.25 + doc*0.10 + inn*0.15, 1)
  - [x] 10.13 Write property test for Property 15 (Scoring Determinism): for any inputs, compute_scores called twice returns identical Scores
  - [x] 10.14 Write property test for Property 17 (ObjectId Serialization): for any ProjectDocument with ObjectId fields, serialized JSON has string IDs
  - [x] 10.15 Write property test for Property 18 (Evaluation Report Round-Trip): store EvaluationReport in MongoDB, retrieve via GET /result/{id}, verify structural equivalence

- [x] 11. Unit and Integration Tests (Backend)
  - [x] 11.1 Write unit tests for auth edge cases: duplicate email → 409, missing fields → 422, wrong password → 401, unknown email → 401
  - [x] 11.2 Write unit tests for upload edge cases: non-ZIP → 400, file > 50 MB → 413, missing problem_statement → 422
  - [x] 11.3 Write unit tests for protected endpoint access: no token → 401, expired token → 401, valid token → passes through
  - [x] 11.4 Write unit tests for ZIP_Processor error cases: corrupt ZIP → error in project record, encrypted ZIP → error in project record, no source files → empty language summary
  - [x] 11.5 Write unit tests for AI_Evaluator retry logic: OpenAI fails once → retries; fails twice → 502
  - [x] 11.6 Write integration test for full pipeline on a known test project: verify all MongoDB fields populated, status=completed
  - [x] 11.7 Write integration test for pipeline stage failure: mock each stage to fail, verify status=failed and error details stored
  - [x] 11.8 Write unit tests for result retrieval: processing → 202, failed → 200 with error, cross-user access → 404

- [x] 12. Authentication UI
  - [x] 12.1 Implement `auth/AuthContext.tsx` with JWT state management, `login()`, `logout()`, and `useAuth()` hook; read/write token from localStorage
  - [x] 12.2 Implement `auth/ProtectedRoute.tsx` — redirect to `/login` if no token present
  - [x] 12.3 Implement `auth/LoginPage.tsx` — email input, password input, submit button, inline error display, Framer Motion fade-and-scale card transition (300ms), 3D tilt effect on hover (max 10 degrees)
  - [x] 12.4 Implement `auth/SignupPage.tsx` — email, password, confirm-password inputs, submit button, inline error display, same Framer Motion and tilt effects as LoginPage
  - [x] 12.5 On successful login/signup, store JWT in localStorage and redirect to `/upload`

- [x] 13. Upload UI
  - [x] 13.1 Implement `components/DropZone.tsx` — drag-and-drop zone accepting `.zip` files, border colour animation on drag-over (150ms), rejection message for non-ZIP files
  - [x] 13.2 Implement `upload/UploadPage.tsx` — DropZone + problem statement textarea + submit button; on submit call POST /upload then POST /analyze sequentially; show Spinner during loading; display ErrorBanner on failure; navigate to `/result/{id}` on success

- [x] 14. Result Dashboard UI
  - [x] 14.1 Implement `result/ScoreGauge.tsx` — circular progress indicator showing numeric total score with colour-coded arc (green ≥ 70, amber 40–69, red < 40)
  - [x] 14.2 Implement `result/CategoryChart.tsx` — Recharts `BarChart` displaying all five category scores with labelled axes
  - [x] 14.3 Implement `result/InsightCards.tsx` — five visually distinct card sections for project_summary, features_implemented, missing_features, strengths, weaknesses
  - [x] 14.4 Implement `result/ResultPage.tsx` — on mount call GET /result/{id}; poll every 3 seconds while status=processing with animated loading state; render ScoreGauge, CategoryChart, InsightCards on completion; display error card on failure; staggered slide-up Framer Motion animation with 100ms delay between cards
  - [x] 14.5 Ensure full responsiveness from 320px to 1920px viewport width using Tailwind CSS responsive utilities

- [x] 15. App Routing and Final Integration
  - [x] 15.1 Implement `App.tsx` with React Router v6 routes: `/login`, `/signup`, `/upload` (protected), `/result/:id` (protected)
  - [x] 15.2 Wrap app in `AuthProvider` and configure 401 Axios interceptor to trigger logout and redirect to `/login`
  - [x] 15.3 Write frontend unit tests with React Testing Library + Vitest: auth form rendering, inline error display, DropZone rejection message, ScoreGauge colour logic, ResultPage polling behaviour, InsightCards rendering all five sections
