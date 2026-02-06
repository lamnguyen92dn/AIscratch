import { useEffect, useState } from 'react'
import { XMarkIcon, ClockIcon } from '@heroicons/react/24/outline'

export interface ProgressTrackerProps {
  progress: number
  stage: string
  currentFile?: string
  status: 'connecting' | 'connected' | 'disconnected' | 'error'
  error?: string
  estimatedTimeRemaining?: number
  onCancel?: () => void
  showCancel?: boolean
}

/**
 * Progress tracker component for real-time analysis progress
 */
export const ProgressTracker = ({
  progress,
  stage,
  currentFile,
  status,
  error,
  estimatedTimeRemaining,
  onCancel,
  showCancel = true,
}: ProgressTrackerProps) => {
  const [elapsedTime, setElapsedTime] = useState(0)

  // Track elapsed time
  useEffect(() => {
    if (status === 'connected' && progress < 100) {
      const startTime = Date.now()
      const interval = setInterval(() => {
        setElapsedTime(Math.floor((Date.now() - startTime) / 1000))
      }, 1000)

      return () => clearInterval(interval)
    }
  }, [status, progress])

  /**
   * Format time in seconds to human readable format
   */
  const formatTime = (seconds: number): string => {
    if (seconds < 60) {
      return `${seconds}s`
    }
    const minutes = Math.floor(seconds / 60)
    const remainingSeconds = seconds % 60
    return `${minutes}m ${remainingSeconds}s`
  }

  /**
   * Get status color
   */
  const getStatusColor = () => {
    switch (status) {
      case 'connecting':
        return 'text-yellow-600'
      case 'connected':
        return 'text-green-600'
      case 'error':
        return 'text-red-600'
      default:
        return 'text-gray-600'
    }
  }

  /**
   * Get progress bar color
   */
  const getProgressColor = () => {
    if (error) return 'bg-red-600'
    if (progress === 100) return 'bg-green-600'
    return 'bg-blue-600'
  }

  return (
    <div className="bg-white rounded-lg shadow-sm p-6">
      {/* Header */}
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">
            Analysis Progress
          </h3>
          <p className={`text-sm ${getStatusColor()}`}>
            {status === 'connecting' && 'Connecting...'}
            {status === 'connected' && 'In Progress'}
            {status === 'disconnected' && 'Disconnected'}
            {status === 'error' && 'Error'}
          </p>
        </div>
        {showCancel && onCancel && progress < 100 && (
          <button
            onClick={onCancel}
            className="text-gray-400 hover:text-gray-600 transition-colors"
            aria-label="Cancel analysis"
          >
            <XMarkIcon className="w-6 h-6" />
          </button>
        )}
      </div>

      {/* Error Message */}
      {error && (
        <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}

      {/* Progress Bar */}
      <div className="mb-4">
        <div className="flex justify-between text-sm text-gray-600 mb-2">
          <span className="font-medium">{stage}</span>
          <span className="font-semibold">{progress}%</span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-3 overflow-hidden">
          <div
            className={`h-full ${getProgressColor()} transition-all duration-300 ease-out rounded-full`}
            style={{ width: `${progress}%` }}
          >
            {/* Animated shimmer effect */}
            {progress < 100 && status === 'connected' && (
              <div className="h-full w-full bg-gradient-to-r from-transparent via-white/30 to-transparent animate-shimmer" />
            )}
          </div>
        </div>
      </div>

      {/* Current File */}
      {currentFile && (
        <div className="mb-4 p-3 bg-gray-50 rounded-lg">
          <p className="text-xs text-gray-500 mb-1">Processing:</p>
          <p className="text-sm text-gray-900 font-mono truncate">
            {currentFile}
          </p>
        </div>
      )}

      {/* Time Information */}
      <div className="flex justify-between items-center text-sm text-gray-600">
        <div className="flex items-center gap-2">
          <ClockIcon className="w-4 h-4" />
          <span>Elapsed: {formatTime(elapsedTime)}</span>
        </div>
        {estimatedTimeRemaining !== undefined && estimatedTimeRemaining > 0 && (
          <div className="flex items-center gap-2">
            <span>Remaining: ~{formatTime(estimatedTimeRemaining)}</span>
          </div>
        )}
      </div>

      {/* Stage Indicators */}
      <div className="mt-4 pt-4 border-t border-gray-200">
        <div className="flex justify-between items-center text-xs">
          <StageIndicator
            label="Loading"
            active={stage === 'loading'}
            completed={progress > 10}
          />
          <StageIndicator
            label="Parsing"
            active={stage === 'parsing'}
            completed={progress > 30}
          />
          <StageIndicator
            label="Analyzing"
            active={stage === 'analyzing'}
            completed={progress > 70}
          />
          <StageIndicator
            label="Generating Report"
            active={stage === 'generating_report'}
            completed={progress === 100}
          />
        </div>
      </div>
    </div>
  )
}

interface StageIndicatorProps {
  label: string
  active: boolean
  completed: boolean
}

const StageIndicator = ({ label, active, completed }: StageIndicatorProps) => {
  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={`w-8 h-8 rounded-full flex items-center justify-center transition-colors ${
          completed
            ? 'bg-green-600 text-white'
            : active
            ? 'bg-blue-600 text-white'
            : 'bg-gray-200 text-gray-400'
        }`}
      >
        {completed ? (
          <svg
            className="w-5 h-5"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M5 13l4 4L19 7"
            />
          </svg>
        ) : (
          <div
            className={`w-2 h-2 rounded-full ${
              active ? 'bg-white animate-pulse' : 'bg-current'
            }`}
          />
        )}
      </div>
      <span
        className={`text-xs ${
          completed || active ? 'text-gray-900 font-medium' : 'text-gray-500'
        }`}
      >
        {label}
      </span>
    </div>
  )
}

