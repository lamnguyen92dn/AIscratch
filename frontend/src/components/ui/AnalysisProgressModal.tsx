import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAnalysisProgress } from '@/hooks/useAnalysisProgress'
import { ProgressTracker } from './ProgressTracker'
import { cancelAnalysis } from '@/api/analysis'
import toast from 'react-hot-toast'

export interface AnalysisProgressModalProps {
  analysisId: string
  projectName: string
  isOpen: boolean
  onClose: () => void
  onComplete?: (analysisId: string) => void
}

/**
 * Modal for displaying real-time analysis progress
 */
export const AnalysisProgressModal = ({
  analysisId,
  projectName,
  isOpen,
  onClose,
  onComplete,
}: AnalysisProgressModalProps) => {
  const navigate = useNavigate()

  const {
    progress,
    stage,
    currentFile,
    status,
    error,
    isComplete,
  } = useAnalysisProgress(analysisId, {
    autoConnect: isOpen,
    onComplete: () => {
      toast.success('Analysis completed successfully!')
      onComplete?.(analysisId)
    },
    onError: (errorMessage) => {
      toast.error(`Analysis failed: ${errorMessage}`)
    },
  })

  /**
   * Handle cancel
   */
  const handleCancel = async () => {
    try {
      await cancelAnalysis(analysisId)
      toast.success('Analysis cancelled')
      onClose()
    } catch (error) {
      console.error('Failed to cancel analysis:', error)
      toast.error('Failed to cancel analysis')
    }
  }

  /**
   * Handle view report
   */
  const handleViewReport = () => {
    navigate(`/analysis/${analysisId}`)
    onClose()
  }

  // Auto-close on completion after delay
  useEffect(() => {
    if (isComplete) {
      const timeout = setTimeout(() => {
        handleViewReport()
      }, 2000)
      return () => clearTimeout(timeout)
    }
  }, [isComplete])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 transition-opacity"
        onClick={isComplete ? onClose : undefined}
      />

      {/* Modal */}
      <div className="flex min-h-full items-center justify-center p-4">
        <div className="relative bg-white rounded-lg shadow-xl max-w-2xl w-full">
          {/* Header */}
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-xl font-semibold text-gray-900">
              Analyzing: {projectName}
            </h2>
            <p className="text-sm text-gray-600 mt-1">
              Please wait while we analyze your code...
            </p>
          </div>

          {/* Content */}
          <div className="px-6 py-6">
            <ProgressTracker
              progress={progress}
              stage={stage}
              currentFile={currentFile}
              status={status}
              error={error}
              onCancel={!isComplete ? handleCancel : undefined}
              showCancel={!isComplete}
            />
          </div>

          {/* Footer */}
          <div className="px-6 py-4 border-t border-gray-200 flex justify-end gap-3">
            {isComplete ? (
              <>
                <button
                  onClick={onClose}
                  className="px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                >
                  Close
                </button>
                <button
                  onClick={handleViewReport}
                  className="px-4 py-2 text-white bg-blue-600 hover:bg-blue-700 rounded-lg transition-colors"
                >
                  View Report
                </button>
              </>
            ) : (
              <button
                onClick={handleCancel}
                className="px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                disabled={status === 'error'}
              >
                Cancel Analysis
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

