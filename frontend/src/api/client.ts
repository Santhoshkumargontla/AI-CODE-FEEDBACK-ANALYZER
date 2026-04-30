import axios from 'axios'

const apiClient = axios.create({
  baseURL: '',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor: attach JWT Bearer token from localStorage
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor: handle 401 by clearing token
// (redirect is handled by AuthContext listener)
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      window.dispatchEvent(new Event('auth:logout'))
    }
    return Promise.reject(error)
  }
)

export default apiClient

// Typed API helpers
export interface TokenResponse {
  access_token: string
  token_type: string
}

export interface UploadResponse {
  project_id: string
}

export interface AnalyzeResponse {
  project_id: string
  status: string
}

export interface LanguageStat {
  language: string
  file_count: number
}

export interface CodeAnalysis {
  total_files: number
  total_lines: number
  languages: LanguageStat[]
  has_readme: boolean
  directory_structure: string[]
}

export interface AIEvaluation {
  project_summary: string
  features_implemented: string[]
  missing_features: string[]
  strengths: string[]
  weaknesses: string[]
}

export interface Scores {
  problem_match: number
  code_quality: number
  execution_structure: number
  documentation: number
  innovation: number
  total: number
}

export interface ErrorDetail {
  stage: string
  message: string
}

export interface EvaluationReport {
  project_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  uploaded_at: string
  problem_statement: string
  code_analysis?: CodeAnalysis
  ai_evaluation?: AIEvaluation
  scores?: Scores
  error?: ErrorDetail
}

// API call functions
export const authApi = {
  signup: (email: string, password: string) =>
    apiClient.post<TokenResponse>('/auth/signup', { email, password }),
  login: (email: string, password: string) =>
    apiClient.post<TokenResponse>('/auth/login', { email, password }),
}

export const projectApi = {
  upload: (file: File, problemStatement: string) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('problem_statement', problemStatement)
    return apiClient.post<UploadResponse>('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  analyze: (projectId: string) =>
    apiClient.post<AnalyzeResponse>('/analyze', { project_id: projectId }),
  getResult: (projectId: string) =>
    apiClient.get<EvaluationReport>(`/result/${projectId}`),
  updateScores: (projectId: string, scores: Omit<Scores, 'total'>) =>
    apiClient.patch<{ scores: Scores }>(`/result/${projectId}/scores`, scores),
}
