import { motion } from 'framer-motion'

interface ScoreGaugeProps {
  score: number
}

function getColor(score: number): { stroke: string; text: string; bg: string } {
  if (score >= 70) return { stroke: '#22c55e', text: 'text-green-400', bg: 'bg-green-500/10' }
  if (score >= 40) return { stroke: '#f59e0b', text: 'text-amber-400', bg: 'bg-amber-500/10' }
  return { stroke: '#ef4444', text: 'text-red-400', bg: 'bg-red-500/10' }
}

function getLabel(score: number): string {
  if (score >= 80) return 'Excellent'
  if (score >= 70) return 'Good'
  if (score >= 55) return 'Average'
  if (score >= 40) return 'Below Average'
  return 'Poor'
}

export default function ScoreGauge({ score }: ScoreGaugeProps) {
  const { stroke, text, bg } = getColor(score)
  const radius = 70
  const circumference = 2 * Math.PI * radius
  // Arc covers 270 degrees (from 135° to 405°)
  const arcLength = circumference * 0.75
  const dashOffset = arcLength - (arcLength * Math.min(score, 100)) / 100

  return (
    <div className={`flex flex-col items-center justify-center p-6 rounded-2xl ${bg} border border-gray-700`}>
      <div className="relative w-48 h-48">
        <svg className="w-full h-full -rotate-[135deg]" viewBox="0 0 180 180">
          {/* Background arc */}
          <circle
            cx="90"
            cy="90"
            r={radius}
            fill="none"
            stroke="#374151"
            strokeWidth="12"
            strokeDasharray={`${arcLength} ${circumference}`}
            strokeLinecap="round"
          />
          {/* Score arc */}
          <motion.circle
            cx="90"
            cy="90"
            r={radius}
            fill="none"
            stroke={stroke}
            strokeWidth="12"
            strokeDasharray={`${arcLength} ${circumference}`}
            strokeLinecap="round"
            initial={{ strokeDashoffset: arcLength }}
            animate={{ strokeDashoffset: dashOffset }}
            transition={{ duration: 1.2, ease: 'easeOut' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <motion.span
            className={`text-4xl font-bold ${text}`}
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.5, duration: 0.4 }}
          >
            {score.toFixed(1)}
          </motion.span>
          <span className="text-gray-400 text-sm mt-1">/ 100</span>
        </div>
      </div>
      <p className={`text-lg font-semibold mt-2 ${text}`}>{getLabel(score)}</p>
      <p className="text-gray-400 text-sm">Overall Score</p>
    </div>
  )
}
