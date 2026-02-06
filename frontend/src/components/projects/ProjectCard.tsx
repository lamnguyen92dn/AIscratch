import { useNavigate } from 'react-router-dom'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import type { Project } from '@/types'

interface ProjectCardProps {
  project: Project
  onDelete: (projectId: string) => void
}

export const ProjectCard = ({ project, onDelete }: ProjectCardProps) => {
  const navigate = useNavigate()

  const getStatusColor = (status: Project['status']) => {
    switch (status) {
      case 'completed':
        return 'success'
      case 'analyzing':
        return 'warning'
      case 'failed':
        return 'error'
      default:
        return 'info'
    }
  }

  const getStatusText = (status: Project['status']) => {
    switch (status) {
      case 'uploaded':
        return 'Uploaded'
      case 'analyzing':
        return 'Analyzing'
      case 'completed':
        return 'Completed'
      case 'failed':
        return 'Failed'
      default:
        return status
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    })
  }

  const formatSize = (sizeMb: number) => {
    if (sizeMb < 1) {
      return `${(sizeMb * 1024).toFixed(0)} KB`
    }
    return `${sizeMb.toFixed(2)} MB`
  }

  const handleViewReport = () => {
    navigate(`/analysis/${project.id}`)
  }

  const handleAnalyze = () => {
    navigate(`/analysis/start?projectId=${project.id}`)
  }

  return (
    <Card className="hover:shadow-lg transition-shadow">
      <div className="p-6">
        {/* Header */}
        <div className="flex justify-between items-start mb-4">
          <div className="flex-1 min-w-0">
            <h3 className="text-lg font-semibold text-gray-900 truncate">
              {project.name}
            </h3>
            <p className="text-sm text-gray-600 mt-1">
              {formatDate(project.created_at)}
            </p>
          </div>
          <Badge severity={getStatusColor(project.status)}>
            {getStatusText(project.status)}
          </Badge>
        </div>

        {/* Project Info */}
        <div className="space-y-2 mb-4">
          <div className="flex items-center text-sm text-gray-600">
            <svg
              className="w-4 h-4 mr-2"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"
              />
            </svg>
            <span className="capitalize">{project.language}</span>
          </div>

          <div className="flex items-center text-sm text-gray-600">
            <svg
              className="w-4 h-4 mr-2"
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
            <span>{project.files_count} files</span>
          </div>

          <div className="flex items-center text-sm text-gray-600">
            <svg
              className="w-4 h-4 mr-2"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4"
              />
            </svg>
            <span>{formatSize(project.size_mb)}</span>
          </div>
        </div>

        {/* Actions */}
        <div className="flex gap-2">
          {project.status === 'completed' && (
            <Button
              onClick={handleViewReport}
              variant="primary"
              className="flex-1"
            >
              View Report
            </Button>
          )}
          {project.status === 'uploaded' && (
            <Button
              onClick={handleAnalyze}
              variant="primary"
              className="flex-1"
            >
              Analyze
            </Button>
          )}
          {project.status === 'analyzing' && (
            <Button
              disabled
              variant="secondary"
              className="flex-1"
            >
              Analyzing...
            </Button>
          )}
          {project.status === 'failed' && (
            <Button
              onClick={handleAnalyze}
              variant="primary"
              className="flex-1"
            >
              Retry
            </Button>
          )}
          <Button
            onClick={() => onDelete(project.id)}
            variant="danger"
            className="px-3"
            title="Delete project"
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
                d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
              />
            </svg>
          </Button>
        </div>
      </div>
    </Card>
  )
}
