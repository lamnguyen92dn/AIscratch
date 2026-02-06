import React from 'react'
import { Card } from '@/components/ui'

export interface FileAnalysisProps {
  projectId: string
}

export const FileAnalysis: React.FC<FileAnalysisProps> = ({ projectId }) => {
  // Placeholder component - will be implemented with actual file analysis data
  return (
    <div className="space-y-4">
      <Card padding="md">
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
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
            />
          </svg>
          <h3 className="mt-2 text-sm font-medium text-gray-900">File Analysis</h3>
          <p className="mt-1 text-sm text-gray-500">
            Detailed file-by-file analysis will be displayed here.
          </p>
          <p className="mt-1 text-xs text-gray-400">Project ID: {projectId}</p>
        </div>
      </Card>
    </div>
  )
}
