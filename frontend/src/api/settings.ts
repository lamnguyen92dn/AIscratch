import apiClient from './client'
import type { Settings, ApiResponse } from '@/types'

/**
 * Get current settings
 */
export const getSettings = async (): Promise<Settings> => {
  const response = await apiClient.get<ApiResponse<Settings>>('/settings')
  return response.data.data
}

/**
 * Update settings
 */
export const updateSettings = async (
  settings: Partial<Settings>
): Promise<Settings> => {
  const response = await apiClient.put<ApiResponse<Settings>>(
    '/settings',
    settings
  )
  return response.data.data
}
