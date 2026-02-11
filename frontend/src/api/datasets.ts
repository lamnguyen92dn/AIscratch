import apiClient from './client'
import type { DatasetStats, DataSource, ApiResponse } from '@/types'

/**
 * Get dataset statistics
 */
export const getDatasetStats = async (): Promise<DatasetStats> => {
  const response = await apiClient.get<DatasetStats>('/datasets/stats')
  return response.data
}

/**
 * Start data collection
 */
export const collectData = async (sources?: string[]): Promise<void> => {
  // Increase timeout to 5 minutes for data collection
  await apiClient.post('/datasets/collect', { sources }, { timeout: 300000 })
}

/**
 * Get all data sources
 */
export const getDataSources = async (): Promise<DataSource[]> => {
  const response = await apiClient.get<ApiResponse<DataSource[]>>(
    '/datasets/sources'
  )
  return response.data.data
}

/**
 * Validate dataset quality
 */
export const validateDataset = async (): Promise<{
  is_valid: boolean
  issues: string[]
}> => {
  const response = await apiClient.get('/datasets/validate')
  return response.data.data
}
