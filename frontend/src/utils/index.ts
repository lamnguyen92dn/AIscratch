import { format, formatDistanceToNow } from 'date-fns'
import { ErrorSeverity } from '@/types'

/**
 * Format date to readable string
 */
export const formatDate = (date: string | Date | null): string => {
  if (!date) return 'Invalid date'
  try {
    return format(new Date(date), 'MMM dd, yyyy')
  } catch {
    return 'Invalid date'
  }
}

/**
 * Format date with time
 */
export const formatDateTime = (date: string | Date | null): string => {
  if (!date) return 'Invalid date'
  try {
    return format(new Date(date), 'MMM dd, yyyy HH:mm:ss')
  } catch {
    return 'Invalid date'
  }
}

/**
 * Format relative time (e.g., "2 hours ago")
 */
export const formatRelativeTime = (date: string | Date): string => {
  try {
    return formatDistanceToNow(new Date(date), { addSuffix: true })
  } catch {
    return 'Invalid date'
  }
}

/**
 * Format duration in seconds to readable string
 */
export const formatDuration = (seconds: number): string => {
  if (seconds < 60) {
    return `${seconds}s`
  }
  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = seconds % 60
  if (minutes < 60) {
    return `${minutes}m ${remainingSeconds}s`
  }
  const hours = Math.floor(minutes / 60)
  const remainingMinutes = minutes % 60
  return `${hours}h ${remainingMinutes}m`
}

/**
 * Format file size
 */
export const formatFileSize = (mb: number): string => {
  if (mb < 1) {
    return `${(mb * 1024).toFixed(2)} KB`
  }
  if (mb < 1024) {
    return `${mb.toFixed(2)} MB`
  }
  return `${(mb / 1024).toFixed(2)} GB`
}

/**
 * Get severity color class
 */
export const getSeverityColor = (severity: ErrorSeverity): string => {
  const colors = {
    critical: 'text-red-600 bg-red-100',
    high: 'text-orange-600 bg-orange-100',
    medium: 'text-yellow-600 bg-yellow-100',
    low: 'text-blue-600 bg-blue-100',
  }
  return colors[severity] || colors.low
}

/**
 * Get status color class
 */
export const getStatusColor = (
  status: string
): string => {
  const colors: Record<string, string> = {
    completed: 'text-green-600 bg-green-100',
    running: 'text-blue-600 bg-blue-100',
    analyzing: 'text-blue-600 bg-blue-100',
    queued: 'text-gray-600 bg-gray-100',
    failed: 'text-red-600 bg-red-100',
    cancelled: 'text-gray-600 bg-gray-100',
    uploaded: 'text-purple-600 bg-purple-100',
  }
  return colors[status] || colors.queued
}

/**
 * Calculate error density (errors per 1000 lines)
 */
export const calculateErrorDensity = (
  totalErrors: number,
  totalLines: number
): number => {
  if (totalLines === 0) return 0
  return (totalErrors / totalLines) * 1000
}

/**
 * Calculate trend from array of values
 */
export const calculateTrend = (value: number, previousValue?: number): 'up' | 'down' | 'stable' => {
  if (previousValue === undefined) return 'stable'
  if (value > previousValue) return 'up'
  if (value < previousValue) return 'down'
  return 'stable'
}

/**
 * Truncate text with ellipsis
 */
export const truncateText = (text: string, maxLength: number): string => {
  if (text.length <= maxLength) return text
  return `${text.substring(0, maxLength)}...`
}

/**
 * Debounce function
 */
export const debounce = <T extends (...args: any[]) => any>(
  func: T,
  wait: number
): ((...args: Parameters<T>) => void) => {
  let timeout: ReturnType<typeof setTimeout> | null = null
  return (...args: Parameters<T>) => {
    if (timeout) clearTimeout(timeout)
    timeout = setTimeout(() => func(...args), wait)
  }
}

/**
 * Download file from blob
 */
export const downloadFile = (blob: Blob, filename: string): void => {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}

/**
 * Copy text to clipboard
 */
export const copyToClipboard = async (text: string): Promise<boolean> => {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    return false
  }
}
