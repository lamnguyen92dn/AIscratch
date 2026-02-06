import type { WSMessage, ProgressUpdate, TrainingMetrics } from '@/types'

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/ws'

export type WSEventHandler = (data: any) => void

export class WebSocketClient {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000
  private handlers: Map<string, WSEventHandler[]> = new Map()
  private url: string

  constructor(endpoint: string) {
    this.url = `${WS_BASE_URL}${endpoint}`
  }

  /**
   * Connect to WebSocket
   */
  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.url)

        this.ws.onopen = () => {
          console.log('WebSocket connected:', this.url)
          this.reconnectAttempts = 0
          resolve()
        }

        this.ws.onmessage = event => {
          try {
            const message: WSMessage = JSON.parse(event.data)
            this.handleMessage(message)
          } catch (error) {
            console.error('Failed to parse WebSocket message:', error)
          }
        }

        this.ws.onerror = error => {
          console.error('WebSocket error:', error)
          reject(error)
        }

        this.ws.onclose = () => {
          console.log('WebSocket closed')
          this.attemptReconnect()
        }
      } catch (error) {
        reject(error)
      }
    })
  }

  /**
   * Disconnect from WebSocket
   */
  disconnect(): void {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.handlers.clear()
  }

  /**
   * Subscribe to event type
   */
  on(eventType: string, handler: WSEventHandler): void {
    if (!this.handlers.has(eventType)) {
      this.handlers.set(eventType, [])
    }
    this.handlers.get(eventType)!.push(handler)
  }

  /**
   * Unsubscribe from event type
   */
  off(eventType: string, handler: WSEventHandler): void {
    const handlers = this.handlers.get(eventType)
    if (handlers) {
      const index = handlers.indexOf(handler)
      if (index > -1) {
        handlers.splice(index, 1)
      }
    }
  }

  /**
   * Send message to server
   */
  send(data: any): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.error('WebSocket is not connected')
    }
  }

  /**
   * Handle incoming message
   */
  private handleMessage(message: WSMessage): void {
    const handlers = this.handlers.get(message.type)
    if (handlers) {
      handlers.forEach(handler => handler(message.data))
    }

    // Also trigger 'all' handlers
    const allHandlers = this.handlers.get('*')
    if (allHandlers) {
      allHandlers.forEach(handler => handler(message))
    }
  }

  /**
   * Attempt to reconnect
   */
  private attemptReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(
        `Attempting to reconnect (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`
      )

      setTimeout(() => {
        this.connect().catch(error => {
          console.error('Reconnection failed:', error)
        })
      }, this.reconnectDelay * this.reconnectAttempts)
    } else {
      console.error('Max reconnection attempts reached')
    }
  }

  /**
   * Check if connected
   */
  isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }
}

/**
 * Create WebSocket client for analysis progress
 */
export const createAnalysisWebSocket = (
  analysisId: string
): WebSocketClient => {
  return new WebSocketClient(`/analysis/${analysisId}`)
}

/**
 * Create WebSocket client for training progress
 */
export const createTrainingWebSocket = (jobId: string): WebSocketClient => {
  return new WebSocketClient(`/training/${jobId}`)
}

/**
 * Hook for analysis progress WebSocket
 */
export const useAnalysisWebSocket = (
  analysisId: string,
  onProgress: (progress: ProgressUpdate) => void,
  onComplete: (report: any) => void,
  onError: (error: string) => void
): WebSocketClient => {
  const ws = createAnalysisWebSocket(analysisId)

  ws.on('progress', onProgress)
  ws.on('complete', onComplete)
  ws.on('error', onError)

  return ws
}

/**
 * Hook for training progress WebSocket
 */
export const useTrainingWebSocket = (
  jobId: string,
  onProgress: (metrics: TrainingMetrics) => void,
  onComplete: (result: any) => void,
  onError: (error: string) => void
): WebSocketClient => {
  const ws = createTrainingWebSocket(jobId)

  ws.on('training_progress', onProgress)
  ws.on('complete', onComplete)
  ws.on('error', onError)

  return ws
}
