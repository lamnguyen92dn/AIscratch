import React, { useState, useEffect } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { TrainingJobCard } from '@/components/training/TrainingJobCard'
import { TrainingHistoryTable } from '@/components/training/TrainingHistoryTable'
import { NewTrainingJobModal } from '@/components/training/NewTrainingJobModal'
import { TrainingDetailsModal } from '@/components/training/TrainingDetailsModal'
import { getTrainingJobs } from '@/api/training'
import type { TrainingJob } from '@/types'
import toast from 'react-hot-toast'

export const TrainingDashboard: React.FC = () => {
  const [activeJobs, setActiveJobs] = useState<TrainingJob[]>([])
  const [selectedJob, setSelectedJob] = useState<string | null>(null)
  const [showNewJobModal, setShowNewJobModal] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    loadTrainingJobs()
    
    // Poll for updates every 5 seconds
    const interval = setInterval(loadTrainingJobs, 5000)
    
    return () => clearInterval(interval)
  }, [])

  const loadTrainingJobs = async () => {
    try {
      const jobs = await getTrainingJobs()
      // Filter active jobs (running or queued)
      const active = jobs.filter(
        (job) => job.status === 'running' || job.status === 'queued'
      )
      setActiveJobs(active)
    } catch (error) {
      console.error('Failed to load training jobs:', error)
      toast.error('Failed to load training jobs')
    } finally {
      setIsLoading(false)
    }
  }

  const handleJobSelect = (jobId: string) => {
    setSelectedJob(jobId)
  }

  const handleNewJobSuccess = () => {
    setShowNewJobModal(false)
    loadTrainingJobs()
    toast.success('Training job started successfully')
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Model Training</h1>
          <p className="text-gray-600 mt-1">
            Manage and monitor your model training jobs
          </p>
        </div>
        <Button
          onClick={() => setShowNewJobModal(true)}
          variant="primary"
          className="flex items-center gap-2"
        >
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
              d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
            />
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
            />
          </svg>
          Start New Training
        </Button>
      </div>

      {/* Active Training Jobs */}
      {activeJobs.length > 0 && (
        <div className="mb-8">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Active Training Jobs
          </h2>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {activeJobs.map((job) => (
              <TrainingJobCard
                key={job.id}
                job={job}
                onSelect={() => handleJobSelect(job.id)}
              />
            ))}
          </div>
        </div>
      )}

      {/* Empty state for active jobs */}
      {!isLoading && activeJobs.length === 0 && (
        <div className="mb-8">
          <Card className="text-center py-12">
            <div className="flex flex-col items-center">
              <svg
                className="w-16 h-16 text-gray-400 mb-4"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                No Active Training Jobs
              </h3>
              <p className="text-gray-600 mb-4">
                Start a new training job to improve your model
              </p>
              <Button
                onClick={() => setShowNewJobModal(true)}
                variant="primary"
              >
                Start Training
              </Button>
            </div>
          </Card>
        </div>
      )}

      {/* Training History */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-gray-900">
            Training History
          </h2>
        </CardHeader>
        <CardContent>
          <TrainingHistoryTable onJobSelect={handleJobSelect} />
        </CardContent>
      </Card>

      {/* New Training Job Modal */}
      <NewTrainingJobModal
        isOpen={showNewJobModal}
        onClose={() => setShowNewJobModal(false)}
        onSuccess={handleNewJobSuccess}
      />

      {/* Training Details Modal */}
      {selectedJob && (
        <TrainingDetailsModal
          jobId={selectedJob}
          isOpen={!!selectedJob}
          onClose={() => setSelectedJob(null)}
        />
      )}
    </div>
  )
}
