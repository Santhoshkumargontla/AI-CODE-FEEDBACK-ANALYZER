import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import DropZone from '../components/DropZone'
import Spinner from '../components/Spinner'
import ErrorBanner from '../components/ErrorBanner'
import { projectApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'

type Stage = 'idle' | 'uploading' | 'analyzing' | 'done'

export default function UploadPage() {
  const [file, setFile] = useState<File | null>(null)
  const [problemStatement, setProblemStatement] = useState('')
  const [stage, setStage] = useState<Stage>('idle')
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const { logout } = useAuth()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setError('')

    try {
      setStage('uploading')
      const uploadRes = await projectApi.upload(file, problemStatement)
      const projectId = uploadRes.data.project_id

      setStage('analyzing')
      await projectApi.analyze(projectId)

      setStage('done')
      navigate(`/result/${projectId}`)
    } catch (err: unknown) {
      setStage('idle')
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg || 'Something went wrong. Please try again.')
    }
  }

  const isLoading = stage === 'uploading' || stage === 'analyzing'

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-950 via-gray-900 to-blue-950 px-4 py-12">
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-10">
          <div>
            <h1 className="text-3xl font-bold text-white">Evaluate Project</h1>
            <p className="text-gray-400 mt-1">Upload a ZIP and describe the problem to get an AI-powered evaluation</p>
          </div>
          <button
            onClick={logout}
            className="text-gray-400 hover:text-white text-sm transition-colors"
          >
            Sign out
          </button>
        </div>

        <motion.form
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          onSubmit={handleSubmit}
          className="space-y-6"
        >
          {/* Drop Zone */}
          <div className="bg-gray-900 border border-gray-700 rounded-2xl p-6">
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-blue-600 text-white text-xs flex items-center justify-center font-bold">1</span>
              Upload Project ZIP
            </h2>
            <DropZone onFileSelect={setFile} selectedFile={file} />
          </div>

          {/* Problem Statement */}
          <div className="bg-gray-900 border border-gray-700 rounded-2xl p-6">
            <h2 className="text-lg font-semibold text-white mb-4 flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-blue-600 text-white text-xs flex items-center justify-center font-bold">2</span>
              Problem Statement
            </h2>
            <textarea
              value={problemStatement}
              onChange={e => setProblemStatement(e.target.value)}
              required
              rows={5}
              placeholder="Describe the problem this project is supposed to solve. Be specific about required features, constraints, and goals..."
              className="w-full px-4 py-3 bg-gray-800 border border-gray-600 rounded-lg text-white placeholder-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent transition resize-none"
            />
          </div>

          {/* Error */}
          {error && (
            <ErrorBanner message={error} onDismiss={() => setError('')} />
          )}

          {/* Loading status */}
          {isLoading && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center gap-3 bg-blue-900/20 border border-blue-700 rounded-lg px-4 py-3"
            >
              <Spinner size="sm" />
              <p className="text-blue-300 text-sm">
                {stage === 'uploading' ? 'Uploading project...' : 'Analyzing with AI — this may take a minute...'}
              </p>
            </motion.div>
          )}

          {/* Submit */}
          <button
            type="submit"
            disabled={!file || !problemStatement.trim() || isLoading}
            className="w-full py-3 px-6 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:cursor-not-allowed text-white font-semibold rounded-xl transition-colors duration-200 flex items-center justify-center gap-2 text-base"
          >
            {isLoading ? (
              <>
                <Spinner size="sm" />
                {stage === 'uploading' ? 'Uploading...' : 'Analyzing...'}
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                </svg>
                Evaluate Project
              </>
            )}
          </button>
        </motion.form>
      </div>
    </div>
  )
}
