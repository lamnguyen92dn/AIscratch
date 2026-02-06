import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import type { ErrorSeverity } from '@/types'

interface RecentAnalysis {
  id: string
  project_name: string
  timestamp: string
  duration: number
  total_errors: number
  critical: number
  high: number
  status: 'completed' | 'failed'
}

export interface RecentAnalysisListProps {
  analyses: RecentAnalysis[]
  isLoading?: boolean
}

export const RecentAnalysisList: React.FC<RecentAnalysisListProps> = ({
  analyses,
  isLoading = false
}) => {
  const navigate = useNavigate()

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)

    if (diffMins < 60) {
      return `${diffMins} minutes ago`
    } else if (diffHours < 24) {
      return `${diffHours} hours ago`
    } else if (diffDays < 7) {
      return `${diffDays} days ago`
    } else {
      return date.toLocaleDateString()
    }
  }

  const getSeverityBadge = (critical: number, high: number): ErrorSeverity => {
    if (critical > 0) return 'critical'
    if (high > 0) return 'high'
    return 'low'
  }

  if (isLoading) {
    return (
      <Card>
        <CardHeader>
          <h2 className="text-lg font-semibold text-gray-900">Recent Analysis</h2>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-center py-8">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
          </div>
        </CardContent>
      </Card>
    )
  }

  if (analyses.length === 0) {
    return (
      <Card>
        <CardHeader>
          <h2 className="text-lg font-semibold text-gray-900">Recent Analysis</h2>
        </CardHeader>
        <CardContent>
          <div className="text-center py-8 text-gray-500">
            No recent analyses found. Upload a project to get started.
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Card>
      <CardHeader>
        <h2 className="text-lg font-semibold text-gray-900">Recent Analysis</h2>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {analyses.map((analysis) => (
            <div
              key={analysis.id}
              onClick={() => navigate(`/analysis/${analysis.id}`)}
              className="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:bg-gray-50 cursor-pointer transition-colors"
            >
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <h3 className="font-medium text-gray-900">
                    {analysis.project_name}
                  </h3>
                  <Badge
                    severity={
                      analysis.status === 'completed'
                        ? getSeverityBadge(analysis.critical, analysis.high)
                        : 'error'
                    }
                    size="sm"
                  >
                    {analysis.status === 'completed'
                      ? `${analysis.total_errors} errors`
                      : 'Failed'}
                  </Badge>
                </div>
                <div className="flex items-center gap-4 text-sm text-gray-600">
                  <span>{formatDate(analysis.timestamp)}</span>
                  <span>•</span>
                  <span>{analysis.duration}s</span>
                  {analysis.status === 'completed' && (
                    <>
                      <span>•</span>
                      <span>
                        {analysis.critical > 0 && (
                          <span className="text-red-600 font-medium">
                            {analysis.critical} critical
                          </span>
                        )}
                        {analysis.critical > 0 && analysis.high > 0 && ', '}
                        {analysis.high > 0 && (
                          <span className="text-orange-600 font-medium">
                            {analysis.high} high
                          </span>
                        )}
                      </span>
                    </>
                  )}
                </div>
              </div>
              <div className="flex-shrink-0 ml-4">
                <svg
                  className="w-5 h-5 text-gray-400"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={2}
                    d="M9 5l7 7-7 7"
                  />
                </svg>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  )
}
