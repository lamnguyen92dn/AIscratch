import React, { useState, useMemo } from 'react'
import { Badge, Card, Input, Select, type SelectOption } from '@/components/ui'
import type { DetectedError, ErrorSeverity } from '@/types'

export interface ErrorListProps {
  errors: DetectedError[]
}

type SortField = 'severity' | 'confidence' | 'file' | 'line'
type SortOrder = 'asc' | 'desc'

export const ErrorList: React.FC<ErrorListProps> = ({ errors }) => {
  const [searchQuery, setSearchQuery] = useState('')
  const [severityFilter, setSeverityFilter] = useState<ErrorSeverity | 'all'>('all')
  const [confidenceFilter, setConfidenceFilter] = useState<number>(0)
  const [sortField, setSortField] = useState<SortField>('severity')
  const [sortOrder, setSortOrder] = useState<SortOrder>('desc')
  const [expandedErrors, setExpandedErrors] = useState<Set<string>>(new Set())

  // Severity options for filter
  const severityOptions: SelectOption[] = [
    { value: 'all', label: 'All Severities' },
    { value: 'critical', label: 'Critical' },
    { value: 'high', label: 'High' },
    { value: 'medium', label: 'Medium' },
    { value: 'low', label: 'Low' }
  ]

  // Sort options
  const sortOptions: SelectOption[] = [
    { value: 'severity', label: 'Severity' },
    { value: 'confidence', label: 'Confidence' },
    { value: 'file', label: 'File' },
    { value: 'line', label: 'Line Number' }
  ]

  // Severity order for sorting
  const severityOrder: Record<ErrorSeverity, number> = {
    critical: 4,
    high: 3,
    medium: 2,
    low: 1
  }

  // Filter and sort errors
  const filteredAndSortedErrors = useMemo(() => {
    let result = [...errors]

    // Apply search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      result = result.filter(
        error =>
          error.message.toLowerCase().includes(query) ||
          error.type.toLowerCase().includes(query) ||
          error.file_path.toLowerCase().includes(query) ||
          error.explanation.toLowerCase().includes(query)
      )
    }

    // Apply severity filter
    if (severityFilter !== 'all') {
      result = result.filter(error => error.severity === severityFilter)
    }

    // Apply confidence filter
    result = result.filter(error => error.confidence >= confidenceFilter)

    // Apply sorting
    result.sort((a, b) => {
      let comparison = 0

      switch (sortField) {
        case 'severity':
          comparison = severityOrder[a.severity] - severityOrder[b.severity]
          break
        case 'confidence':
          comparison = a.confidence - b.confidence
          break
        case 'file':
          comparison = a.file_path.localeCompare(b.file_path)
          break
        case 'line':
          comparison = a.line_number - b.line_number
          break
      }

      return sortOrder === 'asc' ? comparison : -comparison
    })

    return result
  }, [errors, searchQuery, severityFilter, confidenceFilter, sortField, sortOrder])

  const toggleErrorExpansion = (errorId: string) => {
    setExpandedErrors(prev => {
      const newSet = new Set(prev)
      if (newSet.has(errorId)) {
        newSet.delete(errorId)
      } else {
        newSet.add(errorId)
      }
      return newSet
    })
  }

  const getConfidenceColor = (confidence: number): string => {
    if (confidence >= 0.8) return 'text-green-600'
    if (confidence >= 0.6) return 'text-yellow-600'
    return 'text-orange-600'
  }

  const getConfidenceLabel = (confidence: number): string => {
    if (confidence >= 0.8) return 'High Confidence'
    if (confidence >= 0.6) return 'Medium Confidence'
    return 'Low Confidence'
  }

  if (errors.length === 0) {
    return (
      <div className="text-center py-12">
        <svg
          className="mx-auto h-12 w-12 text-gray-400"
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
        <h3 className="mt-2 text-sm font-medium text-gray-900">No errors found</h3>
        <p className="mt-1 text-sm text-gray-500">
          Great! Your code analysis didn't detect any issues.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      {/* Filters and Search */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Input
          type="text"
          placeholder="Search errors..."
          value={searchQuery}
          onChange={e => setSearchQuery(e.target.value)}
          className="w-full"
        />

        <Select
          value={severityFilter}
          onChange={(value) => setSeverityFilter(value as ErrorSeverity | 'all')}
          options={severityOptions}
        />

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Min Confidence: {(confidenceFilter * 100).toFixed(0)}%
          </label>
          <input
            type="range"
            min="0"
            max="1"
            step="0.1"
            value={confidenceFilter}
            onChange={e => setConfidenceFilter(parseFloat(e.target.value))}
            className="w-full"
          />
        </div>

        <div className="flex gap-2">
          <Select
            value={sortField}
            onChange={(value) => setSortField(value as SortField)}
            options={sortOptions}
            className="flex-1"
          />
          <button
            onClick={() => setSortOrder(prev => (prev === 'asc' ? 'desc' : 'asc'))}
            className="px-3 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
            title={`Sort ${sortOrder === 'asc' ? 'descending' : 'ascending'}`}
          >
            <svg
              className={`w-5 h-5 transition-transform ${sortOrder === 'desc' ? 'rotate-180' : ''}`}
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M3 4h13M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12"
              />
            </svg>
          </button>
        </div>
      </div>

      {/* Results count */}
      <div className="text-sm text-gray-600">
        Showing {filteredAndSortedErrors.length} of {errors.length} errors
      </div>

      {/* Error Cards */}
      <div className="space-y-3">
        {filteredAndSortedErrors.map(error => (
          <Card key={error.id} padding="none" className="overflow-hidden">
            <div
              className="p-4 cursor-pointer hover:bg-gray-50 transition-colors"
              onClick={() => toggleErrorExpansion(error.id)}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-2">
                    <Badge severity={error.severity}>{error.severity}</Badge>
                    <span className="text-sm font-mono text-gray-600">{error.type}</span>
                    <span className={`text-sm font-medium ${getConfidenceColor(error.confidence)}`}>
                      {(error.confidence * 100).toFixed(0)}% {getConfidenceLabel(error.confidence)}
                    </span>
                  </div>
                  <h3 className="text-base font-semibold text-gray-900 mb-1">
                    {error.message}
                  </h3>
                  <div className="flex items-center gap-4 text-sm text-gray-600">
                    <span className="flex items-center gap-1">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                        />
                      </svg>
                      {error.file_path}
                    </span>
                    <span className="flex items-center gap-1">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M7 20l4-16m2 16l4-16M6 9h14M4 15h14"
                        />
                      </svg>
                      Line {error.line_number}:{error.column_number}
                    </span>
                  </div>
                </div>
                <button className="ml-4 text-gray-400 hover:text-gray-600">
                  <svg
                    className={`w-5 h-5 transition-transform ${
                      expandedErrors.has(error.id) ? 'rotate-180' : ''
                    }`}
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M19 9l-7 7-7-7"
                    />
                  </svg>
                </button>
              </div>
            </div>

            {/* Expanded Details */}
            {expandedErrors.has(error.id) && (
              <div className="border-t border-gray-200 bg-gray-50 p-4 space-y-4">
                {/* Explanation */}
                <div>
                  <h4 className="text-sm font-semibold text-gray-900 mb-2">Explanation</h4>
                  <p className="text-sm text-gray-700">{error.explanation}</p>
                </div>

                {/* Suggestion */}
                {error.suggestion && (
                  <div>
                    <h4 className="text-sm font-semibold text-gray-900 mb-2">Suggested Fix</h4>
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                      <p className="text-sm text-blue-900">{error.suggestion}</p>
                    </div>
                  </div>
                )}

                {/* Code Snippet Placeholder */}
                <div>
                  <h4 className="text-sm font-semibold text-gray-900 mb-2">Code Location</h4>
                  <div className="bg-gray-900 rounded-lg p-4 overflow-x-auto">
                    <pre className="text-sm text-gray-100 font-mono">
                      <code>
                        {`// ${error.file_path}\n`}
                        {`// Line ${error.line_number}:${error.column_number}\n`}
                        {`// Error: ${error.message}`}
                      </code>
                    </pre>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex gap-2">
                  <button className="px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50">
                    View in File
                  </button>
                  <button className="px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50">
                    Mark as False Positive
                  </button>
                  <button className="px-3 py-1.5 text-sm bg-white border border-gray-300 rounded-lg hover:bg-gray-50">
                    Provide Feedback
                  </button>
                </div>
              </div>
            )}
          </Card>
        ))}
      </div>

      {filteredAndSortedErrors.length === 0 && (
        <div className="text-center py-12">
          <svg
            className="mx-auto h-12 w-12 text-gray-400"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth={2}
              d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"
            />
          </svg>
          <h3 className="mt-2 text-sm font-medium text-gray-900">No matching errors</h3>
          <p className="mt-1 text-sm text-gray-500">
            Try adjusting your filters or search query.
          </p>
        </div>
      )}
    </div>
  )
}
