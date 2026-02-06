import { useState, useEffect } from 'react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Spinner } from '@/components/ui/Spinner'
import { ProjectCard } from '@/components/projects/ProjectCard'
import { UploadModal } from '@/components/projects/UploadModal'
import { FolderSelectModal } from '@/components/projects/FolderSelectModal'
import { getProjects, deleteProject } from '@/api/projects'
import type { Project } from '@/types'
import toast from 'react-hot-toast'

export const ProjectManagement = () => {
  const [projects, setProjects] = useState<Project[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [uploadModalOpen, setUploadModalOpen] = useState(false)
  const [folderModalOpen, setFolderModalOpen] = useState(false)
  
  // Filters
  const [searchQuery, setSearchQuery] = useState('')
  const [languageFilter, setLanguageFilter] = useState<string>('')
  const [statusFilter, setStatusFilter] = useState<string>('')
  
  // Pagination
  const [skip, setSkip] = useState(0)
  const [limit] = useState(12)
  const [total, setTotal] = useState(0)
  const [hasMore, setHasMore] = useState(false)

  // Load projects
  const loadProjects = async () => {
    try {
      setIsLoading(true)
      const response = await getProjects({
        skip,
        limit,
        language: languageFilter || undefined,
        status: statusFilter || undefined,
      })
      
      setProjects(response.data)
      setTotal(response.pagination.total)
      setHasMore(response.pagination.has_more)
    } catch (error) {
      console.error('Failed to load projects:', error)
      toast.error('Failed to load projects')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadProjects()
  }, [skip, languageFilter, statusFilter])

  // Filter projects by search query (client-side)
  const filteredProjects = projects.filter(project =>
    project.name.toLowerCase().includes(searchQuery.toLowerCase())
  )

  const handleDeleteProject = async (projectId: string) => {
    if (!confirm('Are you sure you want to delete this project?')) {
      return
    }

    try {
      await deleteProject(projectId)
      toast.success('Project deleted successfully')
      loadProjects()
    } catch (error) {
      console.error('Failed to delete project:', error)
      toast.error('Failed to delete project')
    }
  }

  const handleUploadSuccess = () => {
    setUploadModalOpen(false)
    loadProjects()
    toast.success('Project uploaded successfully')
  }

  const handleFolderSelectSuccess = () => {
    setFolderModalOpen(false)
    loadProjects()
    toast.success('Project loaded successfully')
  }

  const handleNextPage = () => {
    if (hasMore) {
      setSkip(skip + limit)
    }
  }

  const handlePrevPage = () => {
    if (skip > 0) {
      setSkip(Math.max(0, skip - limit))
    }
  }

  const handleResetFilters = () => {
    setSearchQuery('')
    setLanguageFilter('')
    setStatusFilter('')
    setSkip(0)
  }

  return (
    <div className="max-w-7xl mx-auto px-4 py-8">
      {/* Header with Actions */}
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Projects</h1>
          <p className="text-gray-600 mt-1">
            Manage and analyze your code projects
          </p>
        </div>
        <div className="flex gap-3">
          <Button
            onClick={() => setUploadModalOpen(true)}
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
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
              />
            </svg>
            Upload Project
          </Button>
          <Button
            onClick={() => setFolderModalOpen(true)}
            variant="secondary"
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
                d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
              />
            </svg>
            Select Folder
          </Button>
        </div>
      </div>

      {/* Filters and Search */}
      <Card className="mb-6">
        <div className="p-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {/* Search */}
            <div className="md:col-span-2">
              <Input
                type="text"
                placeholder="Search projects..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full"
              />
            </div>

            {/* Language Filter */}
            <Select
              value={languageFilter}
              onChange={(value) => {
                setLanguageFilter(value)
                setSkip(0)
              }}
              options={[
                { value: '', label: 'All Languages' },
                { value: 'python', label: 'Python' },
                { value: 'javascript', label: 'JavaScript' },
                { value: 'typescript', label: 'TypeScript' },
                { value: 'java', label: 'Java' },
                { value: 'cpp', label: 'C++' },
                { value: 'csharp', label: 'C#' },
                { value: 'go', label: 'Go' },
                { value: 'rust', label: 'Rust' },
                { value: 'php', label: 'PHP' },
                { value: 'ruby', label: 'Ruby' },
              ]}
              className="w-full"
            />

            {/* Status Filter */}
            <Select
              value={statusFilter}
              onChange={(value) => {
                setStatusFilter(value)
                setSkip(0)
              }}
              options={[
                { value: '', label: 'All Status' },
                { value: 'uploaded', label: 'Uploaded' },
                { value: 'analyzing', label: 'Analyzing' },
                { value: 'completed', label: 'Completed' },
                { value: 'failed', label: 'Failed' },
              ]}
              className="w-full"
            />
          </div>

          {/* Active Filters */}
          {(searchQuery || languageFilter || statusFilter) && (
            <div className="mt-4 flex items-center gap-2">
              <span className="text-sm text-gray-600">Active filters:</span>
              {searchQuery && (
                <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-sm">
                  Search: {searchQuery}
                </span>
              )}
              {languageFilter && (
                <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-sm">
                  Language: {languageFilter}
                </span>
              )}
              {statusFilter && (
                <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded text-sm">
                  Status: {statusFilter}
                </span>
              )}
              <button
                onClick={handleResetFilters}
                className="text-sm text-blue-600 hover:text-blue-800"
              >
                Clear all
              </button>
            </div>
          )}
        </div>
      </Card>

      {/* Projects Grid */}
      {isLoading ? (
        <div className="flex justify-center items-center py-12">
          <Spinner size="lg" />
        </div>
      ) : filteredProjects.length === 0 ? (
        <Card className="p-12 text-center">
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
              d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"
            />
          </svg>
          <h3 className="mt-2 text-sm font-medium text-gray-900">No projects</h3>
          <p className="mt-1 text-sm text-gray-500">
            Get started by uploading a project or selecting a folder.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Button onClick={() => setUploadModalOpen(true)} variant="primary">
              Upload Project
            </Button>
            <Button onClick={() => setFolderModalOpen(true)} variant="secondary">
              Select Folder
            </Button>
          </div>
        </Card>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProjects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                onDelete={handleDeleteProject}
              />
            ))}
          </div>

          {/* Pagination */}
          {total > limit && (
            <div className="mt-8 flex items-center justify-between">
              <div className="text-sm text-gray-700">
                Showing {skip + 1} to {Math.min(skip + limit, total)} of {total}{' '}
                projects
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={handlePrevPage}
                  disabled={skip === 0}
                  variant="secondary"
                >
                  Previous
                </Button>
                <Button
                  onClick={handleNextPage}
                  disabled={!hasMore}
                  variant="secondary"
                >
                  Next
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      {/* Upload Modal */}
      <UploadModal
        isOpen={uploadModalOpen}
        onClose={() => setUploadModalOpen(false)}
        onSuccess={handleUploadSuccess}
      />

      {/* Folder Select Modal */}
      <FolderSelectModal
        isOpen={folderModalOpen}
        onClose={() => setFolderModalOpen(false)}
        onSuccess={handleFolderSelectSuccess}
      />
    </div>
  )
}
