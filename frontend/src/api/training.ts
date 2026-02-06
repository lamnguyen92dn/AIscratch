import apiClient from './client'
import type {
  TrainingJob,
  TrainingConfig,
  TrainingMetrics,
  ApiResponse,
} from '@/types'

export interface StartTrainingRequest {
  name: string
  config: TrainingConfig
}

/**
 * Start a new training job
 */
export const startTraining = async (
  request: StartTrainingRequest
): Promise<TrainingJob> => {
  const response = await apiClient.post<ApiResponse<TrainingJob>>(
    '/training/start',
    request
  )
  return response.data.data
}

/**
 * Get all training jobs
 */
export const getTrainingJobs = async (): Promise<TrainingJob[]> => {
  const response = await apiClient.get<ApiResponse<TrainingJob[]>>(
    '/training/jobs'
  )
  return response.data.data
}

/**
 * Get training job by ID
 */
export const getTrainingJob = async (jobId: string): Promise<TrainingJob> => {
  const response = await apiClient.get<ApiResponse<TrainingJob>>(
    `/training/jobs/${jobId}`
  )
  return response.data.data
}

/**
 * Cancel training job
 */
export const cancelTraining = async (jobId: string): Promise<void> => {
  await apiClient.post(`/training/jobs/${jobId}/cancel`)
}

/**
 * Get training job logs
 */
export const getTrainingLogs = async (jobId: string): Promise<string[]> => {
  const response = await apiClient.get<ApiResponse<string[]>>(
    `/training/jobs/${jobId}/logs`
  )
  return response.data.data
}

/**
 * Get training job metrics
 */
export const getTrainingMetrics = async (
  jobId: string
): Promise<TrainingMetrics[]> => {
  const response = await apiClient.get<ApiResponse<TrainingMetrics[]>>(
    `/training/jobs/${jobId}/metrics`
  )
  return response.data.data
}
