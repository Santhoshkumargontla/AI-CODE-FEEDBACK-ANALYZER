import { useEffect, useState, useRef } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import ScoreGauge from './ScoreGauge'
import CategoryChart from './CategoryChart'
import InsightCards from './InsightCards'
import Spinner from '../components/Spinner'
import ErrorBanner from '../components/ErrorBanner'
import { projectApi, type EvaluationReport } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export default function ResultPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { logout } = useAuth()
  const [report, setReport] = useState<EvaluationReport | null>(null)
  const [error, setError] = useState('')
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetchResult = async () => {
    if (!id) return
    try {
      const res = await projectApi.getResult(id)
      const data = res.data

      if (data.status === 'completed') {
        setReport(data)
        if (pollRef.current) clearInterval(pollRef.current)
      } else if (data.status === 'failed') {
        setReport(data)
        if (pollRef.current) clearInterval(pollRef.current)
      }
      // If processing, keep polling
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg || 'Failed to load results.')
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }

  // Called by CategoryChart when user saves edited scores
  const handleScoresUpdated = (updatedScores: import('../api/client').Scores) => {
    setReport(prev => prev ? { ...prev, scores: updatedScores } : prev)
  }

  useEffect(() => {
    fetchResult()
    pollRef.current = setInterval(fetchResult, 3000)
    return () => {
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [id])

  const isProcessing = !report && !error

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-blue-950 px-4 py-12">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-10">
          <div>
            <button
              onClick={() => navigate('/upload')}
              className="flex items-center gap-1.5 text-gray-400 hover:text-white text-sm transition-colors mb-2"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
              </svg>
              New evaluation
            </button>
            <h1 className="text-3xl font-bold text-white">Evaluation Report</h1>
          </div>
          <button onClick={logout} className="text-gray-400 hover:text-white text-sm transition-colors">
            Sign out
          </button>
        </div>

        {/* Processing state */}
        {isProcessing && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex flex-col items-center justify-center py-24 gap-6"
          >
            <div className="relative">
              <div className="w-20 h-20 rounded-full border-4 border-blue-900 border-t-blue-400 animate-spin" />
              <div className="absolute inset-0 flex items-center justify-center">
                <svg className="w-8 h-8 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                </svg>
              </div>
            </div>
            <div className="text-center">
              <p className="text-white text-xl font-semibold">Analyzing your project...</p>
              <p className="text-gray-400 mt-2">AI is evaluating the code against the problem statement</p>
            </div>
          </motion.div>
        )}

        {/* Error state */}
        {error && (
          <div className="py-12">
            <ErrorBanner message={error} />
            <button
              onClick={() => navigate('/upload')}
              className="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm transition-colors"
            >
              Try again
            </button>
          </div>
        )}

        {/* Failed pipeline state */}
        {report?.status === 'failed' && (
          <div className="py-12">
            <ErrorBanner
              message={`Analysis failed at stage: ${report.error?.stage ?? 'unknown'}. ${report.error?.message ?? ''}`}
            />
            <button
              onClick={() => navigate('/upload')}
              className="mt-4 px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white rounded-lg text-sm transition-colors"
            >
              Try again
            </button>
          </div>
        )}

        {/* Completed report */}
        {report?.status === 'completed' && report.scores && report.ai_evaluation && (
          <div className="space-y-6">
            {/* Score row */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.0 }}
              className="grid grid-cols-1 md:grid-cols-2 gap-6"
            >
              <ScoreGauge score={report.scores.total} />
              <CategoryChart scores={report.scores} projectId={id!} onScoresUpdated={handleScoresUpdated} />
            </motion.div>

            {/* Problem statement */}
            {report.problem_statement && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.05 }}
                className="bg-gray-900 border border-gray-700 rounded-2xl p-6"
              >
                <h3 className="text-base font-semibold text-gray-300 mb-2">Problem Statement</h3>
                <p className="text-gray-400 text-sm leading-relaxed">{report.problem_statement}</p>
              </motion.div>
            )}

            {/* Code stats */}
            {report.code_analysis && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                className="bg-gray-900 border border-gray-700 rounded-2xl p-6"
              >
                <h3 className="text-base font-semibold text-white mb-4">Code Statistics</h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                  <Stat label="Files" value={report.code_analysis.total_files} />
                  <Stat label="Lines" value={report.code_analysis.total_lines.toLocaleString()} />
                  <Stat label="Languages" value={report.code_analysis.languages.length} />
                  <Stat label="README" value={report.code_analysis.has_readme ? '✓' : '✗'} />
                </div>
                {report.code_analysis.languages.length > 0 && (
                  <div className="mt-4 flex flex-wrap gap-2">
                    {report.code_analysis.languages.map(lang => (
                      <span key={lang.language} className="px-2.5 py-1 bg-blue-900/30 border border-blue-700/50 rounded-full text-blue-300 text-xs">
                        {lang.language} ({lang.file_count})
                      </span>
                    ))}
                  </div>
                )}
              </motion.div>
            )}

            {/* AI Insights */}
            <InsightCards evaluation={report.ai_evaluation} />
          </div>
        )}
      </div>
    </div>
  )
}

function Stat({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-gray-800 rounded-xl p-4 text-center">
      <p className="text-2xl font-bold text-white">{value}</p>
      <p className="text-gray-400 text-xs mt-1">{label}</p>
    </div>
  )
}
