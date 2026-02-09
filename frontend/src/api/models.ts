import apiClient from './client'
import type { ModelInfo } from '@/types'

/**
 * Get current model information
 */
export const getCurrentModel = async (): Promise<ModelInfo> => {
  const response = await apiClient.get<ModelInfo>('/models/current')
  return response.data
}

/**
 * Get all model versions
 */
export const getModelVersions = async (): Promise<ModelInfo[]> => {
  const response = await apiClient.get<ModelInfo[]>('/models/versions')
  return response.data
}

/**
 * Update to new model version
 */
export const updateModel = async (modelId: string): Promise<ModelInfo> => {
  const response = await apiClient.post<ModelInfo>('/models/update', {
    version_id: modelId,
  })
  return response.data
}

/**
 * Rollback to previous model version
 */
export const rollbackModel = async (modelId: string): Promise<ModelInfo> => {
  const response = await apiClient.post<ModelInfo>('/models/rollback', {
    version_id: modelId,
  })
  return response.data
}
