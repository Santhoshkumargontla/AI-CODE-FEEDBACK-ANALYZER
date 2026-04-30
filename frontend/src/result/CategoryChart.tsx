import { useState, useEffect } from 'react'
import { motion } from 'framer-motion'
import type { Scores } from '../api/client'
import { projectApi } from '../api/client'

interface CategoryChartProps {
  scores: Scores
  projectId: string
  onScoresUpdated: (scores: Scores) => void
}

const CATEGORIES = [
  { key: 'problem_match', label: 'Problem Match', weight: 0.30, weightLabel: '30%', color: 'bg-blue-500' },
  { key: 'code_quality', label: 'Code Quality', weight: 0.20, weightLabel: '20%', color: 'bg-purple-500' },
  { key: 'execution_structure', label: 'Execution / Structure', weight: 0.25, weightLabel: '25%', color: 'bg-cyan-500' },
  { key: 'documentation', label: 'Documentation', weight: 0.10, weightLabel: '10%', color: 'bg-yellow-500' },
  { key: 'innovation', label: 'Innovation', weight: 0.15, weightLabel: '15%', color: 'bg-pink-500' },
]

function getBarColor(value: number): string {
  if (value >= 70) return 'bg-green-500'
  if (value >= 40) return 'bg-amber-500'
  return 'bg-red-500'
}

function getTextColor(value: number): string {
  if (value >= 70) return 'text-green-400'
  if (value >= 40) return 'text-amber-400'
  return 'text-red-400'
}

export default function CategoryChart({ scores, projectId, onScoresUpdated }: CategoryChartProps) {
  const [editedScores, setEditedScores] = useState<Omit<Scores, 'total'>>({
    problem_match: scores.problem_match,
    code_quality: scores.code_quality,
    execution_structure: scores.execution_structure,
    documentation: scores.documentation,
    innovation: scores.innovation,
  })
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState('')
  const [isDirty, setIsDirty] = useState(false)

  // Recompute total locally as user drags
  const computedTotal = Math.round(
    (CATEGORIES.reduce((sum, cat) => sum + (editedScores[cat.key as keyof typeof editedScores] * cat.weight), 0)) * 10
  ) / 10

  useEffect(() => {
    const dirty = CATEGORIES.some(
      cat => editedScores[cat.key as keyof typeof editedScores] !== scores[cat.key as keyof Scores]
    )
    setIsDirty(dirty)
  }, [editedScores, scores])

  const handleChange = (key: string, value: number) => {
    setEditedScores(prev => ({ ...prev, [key]: Math.max(0, Math.min(100, value)) }))
    setSaveMsg('')
  }

  const handleSave = async () => {
    setSaving(true)
    setSaveMsg('')
    try {
      const res = await projectApi.updateScores(projectId, editedScores)
      onScoresUpdated(res.data.scores)
      setSaveMsg('Saved!')
      setIsDirty(false)
      setTimeout(() => setSaveMsg(''), 2500)
    } catch {
      setSaveMsg('Failed to save. Try again.')
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setEditedScores({
      problem_match: scores.problem_match,
      code_quality: scores.code_quality,
      execution_structure: scores.execution_structure,
      documentation: scores.documentation,
      innovation: scores.innovation,
    })
    setSaveMsg('')
  }

  return (
    <div className="bg-gray-900 border border-gray-700 rounded-2xl p-6">
      {/* Header */}
      <div className="flex items-center justify-between mb-5">
        <div>
          <h3 className="text-lg font-semibold text-white">Score Breakdown</h3>
          <p className="text-gray-500 text-xs mt-0.5">Drag sliders to adjust rubric scores</p>
        </div>
        <div className="flex items-center gap-3">
          {saveMsg && (
            <motion.span
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              className={`text-sm font-medium ${saveMsg === 'Saved!' ? 'text-green-400' : 'text-red-400'}`}
            >
              {saveMsg}
            </motion.span>
          )}
          {isDirty && (
            <button
              onClick={handleReset}
              className="text-xs text-gray-400 hover:text-white transition-colors px-2 py-1 rounded border border-gray-600 hover:border-gray-400"
            >
              Reset
            </button>
          )}
          <button
            onClick={handleSave}
            disabled={saving || !isDirty}
            className="flex items-center gap-1.5 px-4 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:bg-gray-700 disabled:cursor-not-allowed text-white text-sm font-medium rounded-lg transition-colors"
          >
            {saving ? (
              <>
                <svg className="animate-spin h-3.5 w-3.5" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
                Saving...
              </>
            ) : (
              <>
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
                Save
              </>
            )}
          </button>
        </div>
      </div>

      {/* Category sliders */}
      <div className="space-y-5">
        {CATEGORIES.map(cat => {
          const val = editedScores[cat.key as keyof typeof editedScores]
          return (
            <div key={cat.key}>
              <div className="flex items-center justify-between mb-1.5">
                <div className="flex items-center gap-2">
                  <span className={`w-2 h-2 rounded-full ${cat.color}`} />
                  <span className="text-sm text-gray-300 font-medium">{cat.label}</span>
                  <span className="text-xs text-gray-500 bg-gray-800 px-1.5 py-0.5 rounded">{cat.weightLabel}</span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    min={0}
                    max={100}
                    value={Math.round(val)}
                    onChange={e => handleChange(cat.key, Number(e.target.value))}
                    className="w-14 text-right bg-gray-800 border border-gray-600 rounded px-2 py-0.5 text-sm font-bold focus:outline-none focus:ring-1 focus:ring-blue-500 text-white"
                  />
                  <span className={`text-xs font-semibold w-6 ${getTextColor(val)}`}>
                    {val >= 70 ? '✓' : val >= 40 ? '~' : '✗'}
                  </span>
                </div>
              </div>
              {/* Slider */}
              <div className="relative h-2 bg-gray-700 rounded-full">
                <motion.div
                  className={`absolute left-0 top-0 h-2 rounded-full ${getBarColor(val)}`}
                  animate={{ width: `${val}%` }}
                  transition={{ duration: 0.15 }}
                />
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={1}
                  value={Math.round(val)}
                  onChange={e => handleChange(cat.key, Number(e.target.value))}
                  className="absolute inset-0 w-full h-2 opacity-0 cursor-pointer"
                  aria-label={`${cat.label} score`}
                />
              </div>
            </div>
          )
        })}
      </div>

      {/* Computed total */}
      <div className="mt-6 pt-4 border-t border-gray-700 flex items-center justify-between">
        <span className="text-sm text-gray-400 font-medium">Weighted Total</span>
        <span className={`text-2xl font-bold ${getTextColor(computedTotal)}`}>
          {computedTotal.toFixed(1)}
          <span className="text-gray-500 text-sm font-normal"> / 100</span>
        </span>
      </div>
    </div>
  )
}
