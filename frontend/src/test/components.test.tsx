import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import React from 'react'

// Mock framer-motion to avoid animation issues in tests
vi.mock('framer-motion', () => ({
  motion: {
    div: ({ children, ...props }: React.HTMLAttributes<HTMLDivElement> & { children?: React.ReactNode }) => <div {...props}>{children}</div>,
    p: ({ children, ...props }: React.HTMLAttributes<HTMLParagraphElement> & { children?: React.ReactNode }) => <p {...props}>{children}</p>,
    circle: ({ children, ...props }: React.SVGProps<SVGCircleElement> & { children?: React.ReactNode }) => <circle {...props}>{children}</circle>,
  },
  useMotionValue: () => ({ set: vi.fn(), get: vi.fn(() => 0) }),
  useTransform: () => 0,
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}))

// Mock API client
vi.mock('../api/client', () => ({
  default: {},
  authApi: {
    login: vi.fn(),
    signup: vi.fn(),
  },
  projectApi: {
    upload: vi.fn(),
    analyze: vi.fn(),
    getResult: vi.fn(),
  },
}))

// Mock useNavigate
const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

import { AuthProvider } from '../auth/AuthContext'
import LoginPage from '../auth/LoginPage'
import SignupPage from '../auth/SignupPage'
import DropZone from '../components/DropZone'
import ScoreGauge from '../result/ScoreGauge'
import InsightCards from '../result/InsightCards'
import { authApi } from '../api/client'

function renderWithProviders(ui: React.ReactElement) {
  return render(
    <MemoryRouter>
      <AuthProvider>{ui}</AuthProvider>
    </MemoryRouter>
  )
}

// ---------------------------------------------------------------------------
// LoginPage tests
// ---------------------------------------------------------------------------
describe('LoginPage', () => {
  it('renders email, password inputs and submit button', () => {
    renderWithProviders(<LoginPage />)
    expect(screen.getByPlaceholderText(/you@example.com/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/••••••••/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /sign in/i })).toBeInTheDocument()
  })

  it('displays inline error on API failure', async () => {
    const mockLogin = vi.mocked(authApi.login)
    mockLogin.mockRejectedValueOnce({
      response: { data: { detail: 'Invalid credentials' } },
    })

    renderWithProviders(<LoginPage />)
    await userEvent.type(screen.getByPlaceholderText(/you@example.com/i), 'test@test.com')
    await userEvent.type(screen.getByPlaceholderText(/••••••••/), 'wrongpassword')
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Invalid credentials')
    })
  })
})

// ---------------------------------------------------------------------------
// SignupPage tests
// ---------------------------------------------------------------------------
describe('SignupPage', () => {
  it('renders email, password, confirm-password inputs and submit button', () => {
    renderWithProviders(<SignupPage />)
    expect(screen.getByPlaceholderText(/you@example.com/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/Min. 8 characters/i)).toBeInTheDocument()
    expect(screen.getAllByPlaceholderText(/••••••••/).length).toBeGreaterThanOrEqual(1)
    expect(screen.getByRole('button', { name: /create account/i })).toBeInTheDocument()
  })

  it('shows error when passwords do not match', async () => {
    renderWithProviders(<SignupPage />)
    await userEvent.type(screen.getByPlaceholderText(/you@example.com/i), 'test@test.com')
    await userEvent.type(screen.getByPlaceholderText(/Min. 8 characters/i), 'password123')
    await userEvent.type(screen.getByPlaceholderText(/••••••••/), 'different123')
    fireEvent.click(screen.getByRole('button', { name: /create account/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Passwords do not match')
    })
  })
})

// ---------------------------------------------------------------------------
// DropZone tests
// ---------------------------------------------------------------------------
describe('DropZone', () => {
  it('shows rejection message for non-ZIP files', () => {
    const onFileSelect = vi.fn()
    render(<DropZone onFileSelect={onFileSelect} selectedFile={null} />)

    const nonZipFile = new File(['content'], 'document.pdf', { type: 'application/pdf' })
    const dropZone = screen.getByRole('button', { name: /upload zip file/i })

    fireEvent.drop(dropZone, {
      dataTransfer: { files: [nonZipFile] },
    })

    expect(screen.getByRole('alert')).toHaveTextContent('Only .zip files are accepted')
    expect(onFileSelect).not.toHaveBeenCalled()
  })

  it('calls onFileSelect for valid ZIP files', () => {
    const onFileSelect = vi.fn()
    render(<DropZone onFileSelect={onFileSelect} selectedFile={null} />)

    const zipFile = new File(['PK'], 'project.zip', { type: 'application/zip' })
    const dropZone = screen.getByRole('button', { name: /upload zip file/i })

    fireEvent.drop(dropZone, {
      dataTransfer: { files: [zipFile] },
    })

    expect(onFileSelect).toHaveBeenCalledWith(zipFile)
  })
})

// ---------------------------------------------------------------------------
// ScoreGauge tests
// ---------------------------------------------------------------------------
describe('ScoreGauge', () => {
  it('renders score value', () => {
    render(<ScoreGauge score={75.5} />)
    expect(screen.getByText('75.5')).toBeInTheDocument()
  })

  it('shows "Good" label for score >= 70', () => {
    render(<ScoreGauge score={72} />)
    expect(screen.getByText('Good')).toBeInTheDocument()
  })

  it('shows "Average" label for score 55-69', () => {
    render(<ScoreGauge score={60} />)
    expect(screen.getByText('Average')).toBeInTheDocument()
  })

  it('shows "Poor" label for score < 40', () => {
    render(<ScoreGauge score={25} />)
    expect(screen.getByText('Poor')).toBeInTheDocument()
  })
})

// ---------------------------------------------------------------------------
// InsightCards tests
// ---------------------------------------------------------------------------
describe('InsightCards', () => {
  const mockEvaluation = {
    project_summary: 'A great hackathon project',
    features_implemented: ['Authentication', 'Dashboard'],
    missing_features: ['Export feature'],
    strengths: ['Clean code', 'Good architecture'],
    weaknesses: ['No tests'],
  }

  it('renders all five sections', () => {
    render(<InsightCards evaluation={mockEvaluation} />)
    expect(screen.getByText('Project Summary')).toBeInTheDocument()
    expect(screen.getByText('Features Implemented')).toBeInTheDocument()
    expect(screen.getByText('Missing Features')).toBeInTheDocument()
    expect(screen.getByText('Strengths')).toBeInTheDocument()
    expect(screen.getByText('Weaknesses')).toBeInTheDocument()
  })

  it('renders project summary content', () => {
    render(<InsightCards evaluation={mockEvaluation} />)
    expect(screen.getByText('A great hackathon project')).toBeInTheDocument()
  })

  it('renders features implemented', () => {
    render(<InsightCards evaluation={mockEvaluation} />)
    expect(screen.getByText('Authentication')).toBeInTheDocument()
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
  })

  it('renders missing features', () => {
    render(<InsightCards evaluation={mockEvaluation} />)
    expect(screen.getByText('Export feature')).toBeInTheDocument()
  })

  it('renders strengths and weaknesses', () => {
    render(<InsightCards evaluation={mockEvaluation} />)
    expect(screen.getByText('Clean code')).toBeInTheDocument()
    expect(screen.getByText('No tests')).toBeInTheDocument()
  })

  it('shows "None identified" for empty arrays', () => {
    const emptyEval = {
      project_summary: 'Test',
      features_implemented: [],
      missing_features: [],
      strengths: [],
      weaknesses: [],
    }
    render(<InsightCards evaluation={emptyEval} />)
    const noneItems = screen.getAllByText('None identified')
    expect(noneItems.length).toBeGreaterThanOrEqual(2)
  })
})
