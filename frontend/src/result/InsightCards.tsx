import { motion } from 'framer-motion'
import type { AIEvaluation } from '../api/client'

interface InsightCardsProps {
  evaluation: AIEvaluation
}

interface CardProps {
  title: string
  icon: React.ReactNode
  accentClass: string
  borderClass: string
  children: React.ReactNode
  delay: number
}

function InsightCard({ title, icon, accentClass, borderClass, children, delay }: CardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay, duration: 0.4 }}
      className={`bg-gray-900 border ${borderClass} rounded-2xl p-6`}
    >
      <h3 className={`text-base font-semibold ${accentClass} flex items-center gap-2 mb-4`}>
        {icon}
        {title}
      </h3>
      {children}
    </motion.div>
  )
}

function ListItems({ items, bulletClass }: { items: string[]; bulletClass: string }) {
  if (!items.length) return <p className="text-gray-500 text-sm italic">None identified</p>
  return (
    <ul className="space-y-2">
      {items.map((item, i) => (
        <li key={i} className="flex items-start gap-2 text-gray-300 text-sm">
          <span className={`mt-1.5 w-1.5 h-1.5 rounded-full flex-shrink-0 ${bulletClass}`} />
          {item}
        </li>
      ))}
    </ul>
  )
}

export default function InsightCards({ evaluation }: InsightCardsProps) {
  return (
    <div className="space-y-4">
      {/* Project Summary */}
      <InsightCard
        title="Project Summary"
        delay={0.1}
        accentClass="text-blue-400"
        borderClass="border-blue-800/50"
        icon={
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        }
      >
        <p className="text-gray-300 text-sm leading-relaxed">{evaluation.project_summary || 'No summary available.'}</p>
      </InsightCard>

      {/* Features Implemented */}
      <InsightCard
        title="Features Implemented"
        delay={0.2}
        accentClass="text-green-400"
        borderClass="border-green-800/50"
        icon={
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      >
        <ListItems items={evaluation.features_implemented} bulletClass="bg-green-400" />
      </InsightCard>

      {/* Missing Features */}
      <InsightCard
        title="Missing Features"
        delay={0.3}
        accentClass="text-red-400"
        borderClass="border-red-800/50"
        icon={
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        }
      >
        <ListItems items={evaluation.missing_features} bulletClass="bg-red-400" />
      </InsightCard>

      {/* Strengths & Weaknesses side by side on larger screens */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <InsightCard
          title="Strengths"
          delay={0.4}
          accentClass="text-emerald-400"
          borderClass="border-emerald-800/50"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          }
        >
          <ListItems items={evaluation.strengths} bulletClass="bg-emerald-400" />
        </InsightCard>

        <InsightCard
          title="Weaknesses"
          delay={0.5}
          accentClass="text-orange-400"
          borderClass="border-orange-800/50"
          icon={
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          }
        >
          <ListItems items={evaluation.weaknesses} bulletClass="bg-orange-400" />
        </InsightCard>
      </div>
    </div>
  )
}
