import { useState, useCallback } from 'react'
import { motion } from 'framer-motion'

interface DropZoneProps {
  onFileSelect: (file: File) => void
  selectedFile: File | null
}

export default function DropZone({ onFileSelect, selectedFile }: DropZoneProps) {
  const [isDragging, setIsDragging] = useState(false)
  const [rejectionMessage, setRejectionMessage] = useState('')

  const validateAndSelect = useCallback((file: File) => {
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setRejectionMessage('Only .zip files are accepted')
      return
    }
    setRejectionMessage('')
    onFileSelect(file)
  }, [onFileSelect])

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => setIsDragging(false)

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) validateAndSelect(file)
  }

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) validateAndSelect(file)
  }

  return (
    <div>
      <motion.div
        animate={{
          borderColor: isDragging ? '#3b82f6' : selectedFile ? '#22c55e' : '#4b5563',
          backgroundColor: isDragging ? 'rgba(59,130,246,0.08)' : 'transparent',
        }}
        transition={{ duration: 0.15 }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className="border-2 border-dashed rounded-xl p-10 text-center cursor-pointer hover:border-blue-500 hover:bg-blue-500/5 transition-colors"
        onClick={() => document.getElementById('zip-input')?.click()}
        role="button"
        aria-label="Upload ZIP file"
        tabIndex={0}
        onKeyDown={e => e.key === 'Enter' && document.getElementById('zip-input')?.click()}
      >
        <input
          id="zip-input"
          type="file"
          accept=".zip"
          className="hidden"
          onChange={handleFileInput}
        />

        {selectedFile ? (
          <div className="flex flex-col items-center gap-2">
            <div className="w-12 h-12 rounded-full bg-green-500/20 flex items-center justify-center">
              <svg className="w-6 h-6 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <p className="text-green-400 font-medium">{selectedFile.name}</p>
            <p className="text-gray-500 text-sm">{(selectedFile.size / 1024).toFixed(1)} KB — click to change</p>
          </div>
        ) : (
          <div className="flex flex-col items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-gray-800 flex items-center justify-center">
              <svg className="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
              </svg>
            </div>
            <div>
              <p className="text-gray-300 font-medium">Drop your ZIP file here</p>
              <p className="text-gray-500 text-sm mt-1">or click to browse — max 50 MB</p>
            </div>
          </div>
        )}
      </motion.div>

      {rejectionMessage && (
        <motion.p
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-red-400 text-sm mt-2 flex items-center gap-1.5"
          role="alert"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          {rejectionMessage}
        </motion.p>
      )}
    </div>
  )
}
