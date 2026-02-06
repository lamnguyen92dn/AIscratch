import React from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { ProgressBar } from '@/components/ui/ProgressBar'
import type { TrainingJob } from '@/types'

interface TrainingOverviewProps {
  job: TrainingJob
}

const formatDate = (dateString: string): string => {
  return new Date(dateString).toLocaleString()
}

const formatDuration = (start: string, end?: string): string => {
  const startDate = new Date(start)
  const endDate = end ? new Date(end) : new Date()
  const diffMs = endDate.getTime() - startDate.getTime()
  const diffSecs = Math.floor(diffMs / 1000)
  
  if (diffSecs < 60) return `${diffSecs}s`
  if (diffSecs < 3600) return `${Math.floor(diffSecs / 60)}m ${diffSecs % 60}s`
  
  const hours = Math.floor(diffSecs / 3600)
  const minutes = Math.floor((diffSecs % 3600) / 60)
  return `${hours}h ${minutes}m`
}

export const TrainingOverview: React.FC<TrainingOverviewProps> = ({ job }) => {
  return (
    <div className="space-y-6">
      {/* Job Information */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Job Information</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Job Name</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.name}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Job ID</dt>
              <dd className="mt-1 text-sm text-gray-900 font-mono">{job.id}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Status</dt>
              <dd className="mt-1 text-sm text-gray-900 capitalize">{job.status}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Started At</dt>
              <dd className="mt-1 text-sm text-gray-900">{formatDate(job.started_at)}</dd>
            </div>
            {job.completed_at && (
              <div>
                <dt className="text-sm font-medium text-gray-600">Completed At</dt>
                <dd className="mt-1 text-sm text-gray-900">{formatDate(job.completed_at)}</dd>
              </div>
            )}
            <div>
              <dt className="text-sm font-medium text-gray-600">Duration</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {formatDuration(job.started_at, job.completed_at)}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Training Progress */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Training Progress</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-2">
                <span className="text-gray-700">
                  Epoch {job.current_epoch} / {job.total_epochs}
                </span>
                <span className="text-gray-600">{job.progress.toFixed(1)}%</span>
              </div>
              <ProgressBar
                progress={job.progress}
                showPercentage={false}
                animated={job.status === 'running'}
              />
            </div>

            <div className="grid grid-cols-2 gap-4 pt-4 border-t border-gray-200">
              <div>
                <dt className="text-sm font-medium text-gray-600">Current Epoch</dt>
                <dd className="mt-1 text-2xl font-semibold text-gray-900">
                  {job.current_epoch}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-600">Total Epochs</dt>
                <dd className="mt-1 text-2xl font-semibold text-gray-900">
                  {job.total_epochs}
                </dd>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Configuration Summary */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Configuration Summary</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Batch Size</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.config.batch_size}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Learning Rate</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.config.learning_rate}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Dataset Size</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {job.config.dataset_size.toLocaleString()} samples
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Validation Split</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {(job.config.validation_split * 100).toFixed(0)}%
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>
    </div>
  )
}
