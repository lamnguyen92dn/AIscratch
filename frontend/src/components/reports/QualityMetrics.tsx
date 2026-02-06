import React from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui'
import type { QualityMetrics as QualityMetricsType } from '@/types'

export interface QualityMetricsProps {
  metrics: QualityMetricsType
}

export const QualityMetrics: React.FC<QualityMetricsProps> = ({ metrics }) => {
  const getScoreColor = (score: number): string => {
    if (score >= 80) return 'text-green-600'
    if (score >= 60) return 'text-yellow-600'
    return 'text-red-600'
  }

  const getScoreLabel = (score: number): string => {
    if (score >= 80) return 'Excellent'
    if (score >= 60) return 'Good'
    if (score >= 40) return 'Fair'
    return 'Needs Improvement'
  }

  return (
    <div className="space-y-6">
      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card padding="md">
          <div className="text-center">
            <p className="text-sm font-medium text-gray-600 mb-2">Error Density</p>
            <p className="text-3xl font-bold text-gray-900">
              {metrics.error_density.toFixed(2)}
            </p>
            <p className="text-xs text-gray-500 mt-1">errors per 1000 lines</p>
          </div>
        </Card>

        <Card padding="md">
          <div className="text-center">
            <p className="text-sm font-medium text-gray-600 mb-2">Code Quality Score</p>
            <p className={`text-3xl font-bold ${getScoreColor(metrics.code_quality_score)}`}>
              {metrics.code_quality_score.toFixed(0)}
            </p>
            <p className="text-xs text-gray-500 mt-1">
              {getScoreLabel(metrics.code_quality_score)}
            </p>
          </div>
        </Card>

        <Card padding="md">
          <div className="text-center">
            <p className="text-sm font-medium text-gray-600 mb-2">Maintainability Index</p>
            <p className={`text-3xl font-bold ${getScoreColor(metrics.maintainability_index)}`}>
              {metrics.maintainability_index.toFixed(0)}
            </p>
            <p className="text-xs text-gray-500 mt-1">
              {getScoreLabel(metrics.maintainability_index)}
            </p>
          </div>
        </Card>

        <Card padding="md">
          <div className="text-center">
            <p className="text-sm font-medium text-gray-600 mb-2">Cyclomatic Complexity</p>
            <p className="text-3xl font-bold text-gray-900">
              {metrics.cyclomatic_complexity.toFixed(1)}
            </p>
            <p className="text-xs text-gray-500 mt-1">average complexity</p>
          </div>
        </Card>
      </div>

      {/* Detailed Metrics */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Detailed Metrics</h3>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-medium text-gray-700">Code Quality Score</span>
                <span className={`text-sm font-semibold ${getScoreColor(metrics.code_quality_score)}`}>
                  {metrics.code_quality_score.toFixed(0)}/100
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className={`h-2 rounded-full ${
                    metrics.code_quality_score >= 80
                      ? 'bg-green-600'
                      : metrics.code_quality_score >= 60
                      ? 'bg-yellow-600'
                      : 'bg-red-600'
                  }`}
                  style={{ width: `${metrics.code_quality_score}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between items-center mb-2">
                <span className="text-sm font-medium text-gray-700">Maintainability Index</span>
                <span className={`text-sm font-semibold ${getScoreColor(metrics.maintainability_index)}`}>
                  {metrics.maintainability_index.toFixed(0)}/100
                </span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2">
                <div
                  className={`h-2 rounded-full ${
                    metrics.maintainability_index >= 80
                      ? 'bg-green-600'
                      : metrics.maintainability_index >= 60
                      ? 'bg-yellow-600'
                      : 'bg-red-600'
                  }`}
                  style={{ width: `${metrics.maintainability_index}%` }}
                />
              </div>
            </div>

            <div className="pt-4 border-t border-gray-200">
              <h4 className="text-sm font-semibold text-gray-900 mb-3">Recommendations</h4>
              <ul className="space-y-2">
                {metrics.error_density > 10 && (
                  <li className="flex items-start gap-2 text-sm text-gray-700">
                    <svg className="w-5 h-5 text-yellow-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    <span>High error density detected. Consider refactoring critical sections.</span>
                  </li>
                )}
                {metrics.cyclomatic_complexity > 15 && (
                  <li className="flex items-start gap-2 text-sm text-gray-700">
                    <svg className="w-5 h-5 text-yellow-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    <span>High cyclomatic complexity. Break down complex functions into smaller units.</span>
                  </li>
                )}
                {metrics.maintainability_index < 60 && (
                  <li className="flex items-start gap-2 text-sm text-gray-700">
                    <svg className="w-5 h-5 text-yellow-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                    </svg>
                    <span>Low maintainability index. Improve code documentation and reduce complexity.</span>
                  </li>
                )}
                {metrics.code_quality_score >= 80 && metrics.maintainability_index >= 80 && metrics.error_density < 5 && (
                  <li className="flex items-start gap-2 text-sm text-gray-700">
                    <svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <span>Excellent code quality! Keep up the good work.</span>
                  </li>
                )}
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
