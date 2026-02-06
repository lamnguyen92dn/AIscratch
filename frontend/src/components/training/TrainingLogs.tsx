import React, { useState, useEffect, useRef } from 'react'
import { Card, CardContent } from '@/components/ui/Card'
import { Spinner } from '@/components/ui/Spinner'
import { getTrainingLogs } from '@/api/training'
import toast from 'react-hot-toast'

interface TrainingLogsProps {
  jobId: string
}

export const TrainingLogs: React.FC<TrainingLogsProps> = ({ jobId }) => {
  const [logs, setLogs] = useState<string[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [autoScroll, setAutoScroll] = useState(true)
  const logsEndRef = useRef<HTMLDivElement>(null)
  const logsContainerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    loadLogs()

    // Poll for new logs every 2 seconds
    const interval = setInterval(loadLogs, 2000)

    return () => clearInterval(interval)
  }, [jobId])

  useEffect(() => {
    if (autoScroll && logsEndRef.current) {
      logsEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [logs, autoScroll])

  const loadLogs = async () => {
    try {
      const logsData = await getTrainingLogs(jobId)
      setLogs(logsData)
    } catch (error) {
      console.error('Failed to load logs:', error)
      if (isLoading) {
        toast.error('Failed to load training logs')
      }
    } finally {
      setIsLoading(false)
    }
  }

  const handleScroll = () => {
    if (!logsContainerRef.current) return

    const { scrollTop, scrollHeight, clientHeight } = logsContainerRef.current
    const isAtBottom = scrollHeight - scrollTop - clientHeight < 50

    setAutoScroll(isAtBottom)
  }

  const handleDownloadLogs = () => {
    const logsText = logs.join('\n')
    const blob = new Blob([logsText], { type: 'text/plain' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `training-logs-${jobId}.txt`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  if (isLoading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-12">
          <Spinner size="lg" />
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardContent className="p-0">
        {/* Logs Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-gray-200 bg-gray-50">
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-gray-700">
              Training Logs
            </span>
            <span className="text-xs text-gray-500">
              ({logs.length} lines)
            </span>
          </div>
          <div className="flex items-center gap-2">
            <label className="flex items-center gap-2 text-sm text-gray-600">
              <input
                type="checkbox"
                checked={autoScroll}
                onChange={(e) => setAutoScroll(e.target.checked)}
                className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
              />
              Auto-scroll
            </label>
            <button
              onClick={handleDownloadLogs}
              className="px-3 py-1 text-sm bg-white border border-gray-300 rounded hover:bg-gray-50 flex items-center gap-1"
            >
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
                  d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
                />
              </svg>
              Download
            </button>
          </div>
        </div>

        {/* Logs Content */}
        <div
          ref={logsContainerRef}
          onScroll={handleScroll}
          className="bg-gray-900 text-gray-100 font-mono text-xs p-4 h-96 overflow-y-auto"
        >
          {logs.length === 0 ? (
            <div className="text-gray-500 text-center py-8">
              No logs available yet
            </div>
          ) : (
            <div className="space-y-0.5">
              {logs.map((log, index) => (
                <div key={index} className="hover:bg-gray-800 px-2 py-0.5 rounded">
                  <span className="text-gray-500 mr-2">{index + 1}</span>
                  <span className="whitespace-pre-wrap break-all">{log}</span>
                </div>
              ))}
              <div ref={logsEndRef} />
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
