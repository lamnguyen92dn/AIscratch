import apiClient from './client'
import type { ModelInfo, ApiResponse } from '@/types'

/**
 * Get current model information
 */
export const getCurrentModel = async (): Promise<ModelInfo> => {
  const response = await apiClient.get<ApiResponse<ModelInfo>>('/models/current')
  return response.data.data
}

/**
 * Get all model versions
 */
export const getModelVersions = async (): Promise<ModelInfo[]> => {
  const response = await apiClient.get<ApiResponse<ModelInfo[]>>(
    '/models/versions'
  )
  return response.data.data
}

/**
 * Update to new model version
 */
export const updateModel = async (modelId: string): Promise<ModelInfo> => {
  const response = await apiClient.post<ApiResponse<ModelInfo>>(
    '/models/update',
    {
      model_id: modelId,
    }
  )
  return response.data.data
}

/**
 * Rollback to previous model version
 */
export const rollbackModel = async (modelId: string): Promise<ModelInfo> => {
  const response = await apiClient.post<ApiResponse<ModelInfo>>(
    '/models/rollback',
    {
      model_id: modelId,
    }
  )
  return response.data.data
}
