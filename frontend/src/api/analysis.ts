import apiClient from './client'
import type { AnalysisReport, ApiResponse } from '@/types'

export interface StartAnalysisRequest {
  confidence_threshold?: number
  languages?: string[]
  max_analysis_time?: number
}

export interface AnalysisStatus {
  analysis_id: string
  project_id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  progress: number
  stage?: string
  current_file?: string
  estimated_duration?: number
}

/**
 * Start analysis for a project
 */
export const startAnalysis = async (
  projectId: string,
  config?: StartAnalysisRequest
): Promise<AnalysisStatus> => {
  const response = await apiClient.post<ApiResponse<AnalysisStatus>>(
    `/analysis/start`,
    {
      project_id: projectId,
      ...config,
    }
  )
  return response.data.data
}

/**
 * Get analysis status
 */
export const getAnalysisStatus = async (
  analysisId: string
): Promise<AnalysisStatus> => {
  const response = await apiClient.get<ApiResponse<AnalysisStatus>>(
    `/analysis/${analysisId}/status`
  )
  return response.data.data
}

/**
 * Get analysis report
 */
export const getAnalysisReport = async (
  analysisId: string
): Promise<AnalysisReport> => {
  const response = await apiClient.get<ApiResponse<AnalysisReport>>(
    `/analysis/${analysisId}/report`
  )
  return response.data.data
}

/**
 * Cancel analysis
 */
export const cancelAnalysis = async (analysisId: string): Promise<void> => {
  await apiClient.post(`/analysis/${analysisId}/cancel`)
}

export interface AnalysisHistoryItem {
  id: string
  project_id: string
  project_name: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  started_at: string
  completed_at?: string
  duration_seconds?: number
  total_errors_found?: number
  critical_count?: number
  high_count?: number
  medium_count?: number
  low_count?: number
  accuracy_estimate?: number
  false_positive_estimate?: number
}

export interface AnalysisHistoryFilters {
  status?: string
  project_id?: string
  date_from?: string
  date_to?: string
}

/**
 * Get analysis history with pagination and filters
 */
export const getAnalysisHistory = async (
  skip: number = 0,
  limit: number = 20,
  filters?: AnalysisHistoryFilters
): Promise<{
  data: AnalysisHistoryItem[]
  pagination: {
    total: number
    skip: number
    limit: number
    has_more: boolean
  }
}> => {
  const params = new URLSearchParams({
    skip: skip.toString(),
    limit: limit.toString(),
  })

  if (filters?.status) params.append('status', filters.status)
  if (filters?.project_id) params.append('project_id', filters.project_id)
  if (filters?.date_from) params.append('date_from', filters.date_from)
  if (filters?.date_to) params.append('date_to', filters.date_to)

  const response = await apiClient.get<{
    data: {
      data: AnalysisHistoryItem[]
      pagination: {
        total: number
        skip: number
        limit: number
        has_more: boolean
      }
    }
  }>(`/analysis/history?${params.toString()}`)
  
  return response.data.data
}
