import apiClient from './client'
import type { Project, ProjectCreate, ApiResponse, PaginatedResponse } from '@/types'

/**
 * Upload project ZIP file
 */
export const uploadProject = async (file: File): Promise<Project> => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await apiClient.post<ApiResponse<Project>>(
    '/projects/upload',
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  )
  return response.data.data
}

/**
 * Create project from folder path
 */
export const createProjectFromFolder = async (
  folderPath: string
): Promise<Project> => {
  const response = await apiClient.post<ApiResponse<Project>>('/projects/folder', {
    folder_path: folderPath,
  })
  return response.data.data
}

/**
 * Get all projects with pagination
 */
export const getProjects = async (params?: {
  skip?: number
  limit?: number
  language?: string
  status?: string
}): Promise<PaginatedResponse<Project>> => {
  const response = await apiClient.get<PaginatedResponse<Project>>('/projects', {
    params,
  })
  return response.data
}

/**
 * Get project by ID
 */
export const getProject = async (projectId: string): Promise<Project> => {
  const response = await apiClient.get<ApiResponse<Project>>(
    `/projects/${projectId}`
  )
  return response.data.data
}

/**
 * Delete project
 */
export const deleteProject = async (projectId: string): Promise<void> => {
  await apiClient.delete(`/projects/${projectId}`)
}

/**
 * Update project
 */
export const updateProject = async (
  projectId: string,
  data: Partial<ProjectCreate>
): Promise<Project> => {
  const response = await apiClient.patch<ApiResponse<Project>>(
    `/projects/${projectId}`,
    data
  )
  return response.data.data
}
