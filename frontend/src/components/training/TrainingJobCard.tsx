import React, { useState, useEffect, useRef } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { ProgressBar } from '@/components/ui/ProgressBar'
import type { TrainingJob, TrainingMetrics, WSMessage } from '@/types'

interface TrainingJobCardProps {
  job: TrainingJob
  onSelect: () => void
}

interface MetricDisplayProps {
  label: string
  value: string
  trend?: 'up' | 'down' | 'neutral'
}

const MetricDisplay: React.FC<MetricDisplayProps> = ({ label, value, trend }) => {
  const trendIcon = {
    up: (
      <svg className="w-4 h-4 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
      </svg>
    ),
    down: (
      <svg className="w-4 h-4 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
      </svg>
    ),
    neutral: null
  }

  return (
    <div className="flex flex-col">
      <span className="text-xs text-gray-600">{label}</span>
      <div className="flex items-center gap-1">
        <span className="text-sm font-semibold text-gray-900">{value}</span>
        {trend && trendIcon[trend]}
      </div>
    </div>
  )
}

const getStatusColor = (status: string): 'info' | 'success' | 'warning' | 'error' => {
  switch (status) {
    case 'running':
      return 'info'
    case 'completed':
      return 'success'
    case 'queued':
      return 'warning'
    case 'failed':
    case 'cancelled':
      return 'error'
    default:
      return 'info'
  }
}

const formatDate = (dateString: string): string => {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMs / 3600000)
  const diffDays = Math.floor(diffMs / 86400000)

  if (diffMins < 1) return 'just now'
  if (diffMins < 60) return `${diffMins} min ago`
  if (diffHours < 24) return `${diffHours} hour${diffHours > 1 ? 's' : ''} ago`
  if (diffDays < 7) return `${diffDays} day${diffDays > 1 ? 's' : ''} ago`
  
  return date.toLocaleDateString()
}

const formatDuration = (seconds: number): string => {
  if (seconds < 60) return `${Math.floor(seconds)}s`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${Math.floor(seconds % 60)}s`
  
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  return `${hours}h ${minutes}m`
}

const calculateTrend = (currentValue: number, previousValue?: number): 'up' | 'down' | 'neutral' => {
  if (!previousValue) return 'neutral'
  if (currentValue > previousValue) return 'up'
  if (currentValue < previousValue) return 'down'
  return 'neutral'
}

export const TrainingJobCard: React.FC<TrainingJobCardProps> = ({ job, onSelect }) => {
  const [metrics, setMetrics] = useState<TrainingMetrics | null>(null)
  const [previousMetrics, setPreviousMetrics] = useState<TrainingMetrics | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    // Only connect WebSocket for running jobs
    if (job.status !== 'running') {
      return
    }

    // Connect to WebSocket for real-time updates
    const wsUrl = `ws://localhost:8000/ws/training/${job.id}`
    const ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      console.log(`WebSocket connected for job ${job.id}`)
    }

    ws.onmessage = (event) => {
      try {
        const message: WSMessage = JSON.parse(event.data)
        
        if (message.type === 'training_progress' && message.data) {
          setPreviousMetrics(metrics)
          setMetrics(message.data as TrainingMetrics)
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error)
      }
    }

    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }

    ws.onclose = () => {
      console.log(`WebSocket closed for job ${job.id}`)
    }

    wsRef.current = ws

    return () => {
      if (wsRef.current) {
        wsRef.current.close()
        wsRef.current = null
      }
    }
  }, [job.id, job.status])

  const currentEpoch = metrics?.epoch || job.current_epoch || 0
  const progress = metrics?.progress || job.progress || 0

  return (
    <Card
      className="cursor-pointer hover:shadow-lg transition-shadow"
      onClick={onSelect}
    >
      <CardHeader>
        <div className="flex justify-between items-start">
          <div className="flex-1">
            <h3 className="text-lg font-semibold text-gray-900 mb-1">
              {job.name}
            </h3>
            <p className="text-sm text-gray-600">
              Started {formatDate(job.started_at)}
            </p>
          </div>
          <Badge severity={getStatusColor(job.status)}>
            {job.status.charAt(0).toUpperCase() + job.status.slice(1)}
          </Badge>
        </div>
      </CardHeader>

      <CardContent>
        {/* Progress Bar */}
        <div className="mb-4">
          <div className="flex justify-between text-sm mb-1">
            <span className="text-gray-700">
              Epoch {currentEpoch} / {job.total_epochs}
            </span>
            <span className="text-gray-600">{progress.toFixed(0)}%</span>
          </div>
          <ProgressBar
            progress={progress}
            showPercentage={false}
            animated={job.status === 'running'}
          />
        </div>

        {/* Real-time Metrics */}
        {metrics && job.status === 'running' && (
          <div className="grid grid-cols-2 gap-4 mb-4">
            <MetricDisplay
              label="Train Loss"
              value={metrics.train_loss.toFixed(4)}
              trend={calculateTrend(metrics.train_loss, previousMetrics?.train_loss)}
            />
            <MetricDisplay
              label="Train Accuracy"
              value={`${(metrics.train_accuracy * 100).toFixed(2)}%`}
              trend={calculateTrend(metrics.train_accuracy, previousMetrics?.train_accuracy)}
            />
            <MetricDisplay
              label="Val Loss"
              value={metrics.val_loss.toFixed(4)}
              trend={calculateTrend(metrics.val_loss, previousMetrics?.val_loss)}
            />
            <MetricDisplay
              label="Val Accuracy"
              value={`${(metrics.val_accuracy * 100).toFixed(2)}%`}
              trend={calculateTrend(metrics.val_accuracy, previousMetrics?.val_accuracy)}
            />
          </div>
        )}

        {/* Time Remaining */}
        {metrics?.time_remaining && job.status === 'running' && (
          <div className="flex items-center text-sm text-gray-600">
            <svg
              className="w-4 h-4 mr-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            Estimated time remaining: {formatDuration(metrics.time_remaining)}
          </div>
        )}

        {/* Queued Status */}
        {job.status === 'queued' && (
          <div className="flex items-center text-sm text-gray-600">
            <svg
              className="w-4 h-4 mr-1 animate-spin"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
              />
            </svg>
            Waiting in queue...
          </div>
        )}

        {/* Completed Status */}
        {job.status === 'completed' && job.completed_at && (
          <div className="flex items-center text-sm text-green-600">
            <svg
              className="w-4 h-4 mr-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            Completed {formatDate(job.completed_at)}
          </div>
        )}

        {/* Failed Status */}
        {job.status === 'failed' && (
          <div className="flex items-center text-sm text-red-600">
            <svg
              className="w-4 h-4 mr-1"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
              />
            </svg>
            Training failed
          </div>
        )}
      </CardContent>
    </Card>
  )
}
