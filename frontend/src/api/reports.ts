import apiClient from './client'
import { downloadFile } from '@/utils'

export type ExportFormat = 'pdf' | 'json' | 'html'

/**
 * Export report in specified format
 */
export const exportReport = async (
  reportId: string,
  format: ExportFormat
): Promise<void> => {
  const response = await apiClient.get(`/reports/${reportId}/export/${format}`, {
    responseType: 'blob',
  })

  const filename = `report-${reportId}.${format}`
  downloadFile(response.data, filename)
}

/**
 * Get report by ID
 */
export const getReport = async (reportId: string): Promise<any> => {
  const response = await apiClient.get(`/reports/${reportId}`)
  return response.data.data
}
