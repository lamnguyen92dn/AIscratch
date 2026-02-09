import React, { useState, useEffect } from 'react'
import { Button } from '@/components/ui/Button'
// import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Spinner } from '@/components/ui/Spinner'
import { TrainingOverview } from './TrainingOverview'
import { TrainingMetricsCharts } from './TrainingMetricsCharts'
import { TrainingConfiguration } from './TrainingConfiguration'
import { TrainingLogs } from './TrainingLogs'
import { getTrainingJob, getTrainingMetrics, cancelTraining } from '@/api/training'
import type { TrainingJob, TrainingMetrics } from '@/types'
import toast from 'react-hot-toast'

interface TrainingDetailsModalProps {
  jobId: string
  isOpen: boolean
  onClose: () => void
}

type TabValue = 'overview' | 'metrics' | 'config' | 'logs'

export const TrainingDetailsModal: React.FC<TrainingDetailsModalProps> = ({
  jobId,
  isOpen,
  onClose
}) => {
  const [job, setJob] = useState<TrainingJob | null>(null)
  const [metrics, setMetrics] = useState<TrainingMetrics[]>([])
  const [activeTab, setActiveTab] = useState<TabValue>('overview')
  const [isLoading, setIsLoading] = useState(true)
  const [isCancelling, setIsCancelling] = useState(false)

  useEffect(() => {
    if (isOpen && jobId) {
      loadJobDetails()
    }
  }, [isOpen, jobId])

  const loadJobDetails = async () => {
    try {
      setIsLoading(true)
      const [jobData, metricsData] = await Promise.all([
        getTrainingJob(jobId),
        getTrainingMetrics(jobId)
      ])
      setJob(jobData)
      setMetrics(metricsData)
    } catch (error) {
      console.error('Failed to load job details:', error)
      toast.error('Failed to load training job details')
    } finally {
      setIsLoading(false)
    }
  }

  const handleCancelTraining = async () => {
    if (!job || job.status !== 'running') return

    if (!confirm('Are you sure you want to cancel this training job?')) {
      return
    }

    try {
      setIsCancelling(true)
      await cancelTraining(jobId)
      toast.success('Training job cancelled successfully')
      await loadJobDetails()
    } catch (error) {
      console.error('Failed to cancel training:', error)
      toast.error('Failed to cancel training job')
    } finally {
      setIsCancelling(false)
    }
  }

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div
          className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75"
          onClick={onClose}
        />

        {/* Modal panel */}
        <div className="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-5xl sm:w-full">
          {/* Header */}
          <div className="bg-white px-6 pt-6 pb-4 border-b border-gray-200">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <h2 className="text-2xl font-bold text-gray-900">
                  Training Job Details
                </h2>
                {job && (
                  <Badge
                    severity={
                      job.status === 'running'
                        ? 'info'
                        : job.status === 'completed'
                        ? 'success'
                        : job.status === 'failed'
                        ? 'error'
                        : 'warning'
                    }
                  >
                    {job.status.charAt(0).toUpperCase() + job.status.slice(1)}
                  </Badge>
                )}
              </div>
              <button
                onClick={onClose}
                className="text-gray-400 hover:text-gray-500"
              >
                <svg
                  className="w-6 h-6"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>

            {/* Tabs */}
            <div className="mt-4 flex gap-4 border-b border-gray-200">
              <button
                onClick={() => setActiveTab('overview')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'overview'
                    ? 'border-blue-600 text-blue-600'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                Overview
              </button>
              <button
                onClick={() => setActiveTab('metrics')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'metrics'
                    ? 'border-blue-600 text-blue-600'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                Metrics
              </button>
              <button
                onClick={() => setActiveTab('config')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'config'
                    ? 'border-blue-600 text-blue-600'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                Configuration
              </button>
              <button
                onClick={() => setActiveTab('logs')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm transition-colors ${
                  activeTab === 'logs'
                    ? 'border-blue-600 text-blue-600'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                Logs
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="bg-gray-50 px-6 py-6 max-h-[600px] overflow-y-auto">
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Spinner size="lg" />
              </div>
            ) : (
              <>
                {activeTab === 'overview' && job && (
                  <TrainingOverview job={job} />
                )}

                {activeTab === 'metrics' && (
                  <TrainingMetricsCharts metrics={metrics} />
                )}

                {activeTab === 'config' && job && (
                  <TrainingConfiguration config={job.config} />
                )}

                {activeTab === 'logs' && (
                  <TrainingLogs jobId={jobId} />
                )}
              </>
            )}
          </div>

          {/* Footer */}
          <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 flex justify-between items-center">
            <div>
              {job?.status === 'running' && (
                <Button
                  onClick={handleCancelTraining}
                  disabled={isCancelling}
                  variant="danger"
                  className="flex items-center gap-2"
                >
                  {isCancelling ? (
                    <>
                      <Spinner size="sm" />
                      Cancelling...
                    </>
                  ) : (
                    <>
                      <svg
                        className="w-4 h-4"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M6 18L18 6M6 6l12 12"
                        />
                      </svg>
                      Cancel Training
                    </>
                  )}
                </Button>
              )}
            </div>
            <Button onClick={onClose} variant="secondary">
              Close
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
