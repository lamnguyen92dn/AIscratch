import { useEffect, useState, useCallback, useRef } from 'react'
import { createAnalysisWebSocket, WebSocketClient } from '@/api/websocket'
import type { ProgressUpdate } from '@/types'

export interface AnalysisProgressState {
  progress: number
  stage: string
  currentFile?: string
  status: 'connecting' | 'connected' | 'disconnected' | 'error'
  isComplete: boolean
  error?: string
}

export interface UseAnalysisProgressOptions {
  onProgress?: (update: ProgressUpdate) => void
  onComplete?: (data: any) => void
  onError?: (error: string) => void
  autoConnect?: boolean
}

/**
 * Hook for managing WebSocket connection for analysis progress tracking
 */
export const useAnalysisProgress = (
  analysisId: string | null,
  options: UseAnalysisProgressOptions = {}
) => {
  const {
    onProgress,
    onComplete,
    onError,
    autoConnect = true,
  } = options

  const [state, setState] = useState<AnalysisProgressState>({
    progress: 0,
    stage: 'initializing',
    status: 'disconnected',
    isComplete: false,
  })

  const wsRef = useRef<WebSocketClient | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()

  /**
   * Handle progress update
   */
  const handleProgress = useCallback(
    (data: ProgressUpdate) => {
      setState(prev => ({
        ...prev,
        progress: data.progress,
        stage: data.stage,
        currentFile: data.current_file,
        status: 'connected',
      }))

      onProgress?.(data)
    },
    [onProgress]
  )

  /**
   * Handle completion
   */
  const handleComplete = useCallback(
    (data: any) => {
      setState(prev => ({
        ...prev,
        progress: 100,
        status: 'disconnected',
        isComplete: true,
      }))

      onComplete?.(data)

      // Disconnect WebSocket
      if (wsRef.current) {
        wsRef.current.disconnect()
        wsRef.current = null
      }
    },
    [onComplete]
  )

  /**
   * Handle error
   */
  const handleError = useCallback(
    (data: any) => {
      const errorMessage = data.message || 'An error occurred'
      
      setState(prev => ({
        ...prev,
        status: 'error',
        error: errorMessage,
      }))

      onError?.(errorMessage)
    },
    [onError]
  )

  /**
   * Handle status update
   */
  const handleStatus = useCallback((data: any) => {
    setState(prev => ({
      ...prev,
      status: 'connected',
    }))
  }, [])

  /**
   * Connect to WebSocket
   */
  const connect = useCallback(async () => {
    if (!analysisId || wsRef.current?.isConnected()) {
      return
    }

    try {
      setState(prev => ({ ...prev, status: 'connecting' }))

      const ws = createAnalysisWebSocket(analysisId)

      // Register event handlers
      ws.on('progress', handleProgress)
      ws.on('complete', handleComplete)
      ws.on('error', handleError)
      ws.on('status', handleStatus)

      // Connect
      await ws.connect()

      wsRef.current = ws

      setState(prev => ({ ...prev, status: 'connected' }))
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
      setState(prev => ({
        ...prev,
        status: 'error',
        error: 'Failed to connect to server',
      }))

      // Retry connection after delay
      reconnectTimeoutRef.current = setTimeout(() => {
        connect()
      }, 3000)
    }
  }, [analysisId, handleProgress, handleComplete, handleError, handleStatus])

  /**
   * Disconnect from WebSocket
   */
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }

    if (wsRef.current) {
      wsRef.current.disconnect()
      wsRef.current = null
    }

    setState(prev => ({ ...prev, status: 'disconnected' }))
  }, [])

  /**
   * Send ping to keep connection alive
   */
  const sendPing = useCallback(() => {
    if (wsRef.current?.isConnected()) {
      wsRef.current.send('ping')
    }
  }, [])

  // Auto-connect on mount if enabled
  useEffect(() => {
    if (autoConnect && analysisId) {
      connect()
    }

    return () => {
      disconnect()
    }
  }, [analysisId, autoConnect, connect, disconnect])

  // Send periodic pings to keep connection alive
  useEffect(() => {
    if (state.status === 'connected') {
      const pingInterval = setInterval(sendPing, 25000)
      return () => clearInterval(pingInterval)
    }
  }, [state.status, sendPing])

  return {
    ...state,
    connect,
    disconnect,
    isConnected: state.status === 'connected',
  }
}

