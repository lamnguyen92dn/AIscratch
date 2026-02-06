import apiClient from './client'
import type { ApiResponse } from '@/types'

export interface DashboardStats {
  total_projects: number
  total_errors: number
  avg_accuracy: number
  avg_fpr: number
  recent_analyses: any[]
  error_trends: {
    date: string
    count: number
  }[]
  language_distribution: {
    language: string
    count: number
  }[]
}

export interface TrendData {
  period: string
  accuracy: number
  fpr: number
  errors_found: number
}

/**
 * Get dashboard statistics
 */
export const getDashboardStats = async (): Promise<DashboardStats> => {
  const response = await apiClient.get<ApiResponse<DashboardStats>>(
    '/stats/dashboard'
  )
  return response.data.data
}

/**
 * Get trend data
 */
export const getTrends = async (params?: {
  period?: 'day' | 'week' | 'month'
  start_date?: string
  end_date?: string
}): Promise<TrendData[]> => {
  const response = await apiClient.get<ApiResponse<TrendData[]>>(
    '/stats/trends',
    { params }
  )
  return response.data.data
}
