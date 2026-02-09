import { renderHook, waitFor, act } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { useAnalysisProgress } from '../useAnalysisProgress'
import * as websocketModule from '@/api/websocket'

// Mock WebSocket
class MockWebSocket {
  private handlers: Map<string, Function[]> = new Map()
  public readyState: number = 0 // WebSocket.CONNECTING

  on(event: string, handler: Function) {
    if (!this.handlers.has(event)) {
      this.handlers.set(event, [])
    }
    this.handlers.get(event)!.push(handler)
  }

  off(event: string, handler: Function) {
    const handlers = this.handlers.get(event)
    if (handlers) {
      const index = handlers.indexOf(handler)
      if (index > -1) {
        handlers.splice(index, 1)
      }
    }
  }

  async connect() {
    this.readyState = 1 // WebSocket.OPEN
    return Promise.resolve()
  }

  disconnect() {
    this.readyState = 3 // WebSocket.CLOSED
    this.handlers.clear()
  }

  send(_data: any) {
    // Mock send
  }

  isConnected() {
    return this.readyState === 1 // WebSocket.OPEN
  }

  // Test helper to simulate incoming messages
  simulateMessage(type: string, data: any) {
    const handlers = this.handlers.get(type)
    if (handlers) {
      handlers.forEach(handler => handler(data))
    }
  }
}

describe('useAnalysisProgress', () => {
  let mockWs: MockWebSocket

  beforeEach(() => {
    mockWs = new MockWebSocket()
    vi.spyOn(websocketModule, 'createAnalysisWebSocket').mockReturnValue(
      mockWs as any
    )
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('should initialize with default state', () => {
    const { result } = renderHook(() =>
      useAnalysisProgress(null, { autoConnect: false })
    )

    expect(result.current.progress).toBe(0)
    expect(result.current.stage).toBe('initializing')
    expect(result.current.status).toBe('disconnected')
    expect(result.current.isComplete).toBe(false)
    expect(result.current.isConnected).toBe(false)
  })

  it('should auto-connect when analysisId is provided', async () => {
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: true })
    )

    await waitFor(() => {
      expect(result.current.status).toBe('connected')
      expect(result.current.isConnected).toBe(true)
    })
  })

  it('should not connect when autoConnect is false', () => {
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: false })
    )

    expect(result.current.status).toBe('disconnected')
    expect(result.current.isConnected).toBe(false)
  })

  it('should handle progress updates', async () => {
    const onProgress = vi.fn()
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', {
        autoConnect: true,
        onProgress,
      })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Simulate progress update
    act(() => {
      mockWs.simulateMessage('progress', {
        progress: 50,
        stage: 'analyzing',
        current_file: 'test.py',
      })
    })

    await waitFor(() => {
      expect(result.current.progress).toBe(50)
      expect(result.current.stage).toBe('analyzing')
      expect(result.current.currentFile).toBe('test.py')
      expect(onProgress).toHaveBeenCalledWith({
        progress: 50,
        stage: 'analyzing',
        current_file: 'test.py',
      })
    })
  })

  it('should handle completion', async () => {
    const onComplete = vi.fn()
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', {
        autoConnect: true,
        onComplete,
      })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Simulate completion
    act(() => {
      mockWs.simulateMessage('complete', {
        analysis_id: 'analysis-123',
        status: 'completed',
      })
    })

    await waitFor(() => {
      expect(result.current.progress).toBe(100)
      expect(result.current.isComplete).toBe(true)
      expect(result.current.status).toBe('disconnected')
      expect(onComplete).toHaveBeenCalled()
    })
  })

  it('should handle errors', async () => {
    const onError = vi.fn()
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', {
        autoConnect: true,
        onError,
      })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Simulate error
    act(() => {
      mockWs.simulateMessage('error', {
        message: 'Analysis failed',
      })
    })

    await waitFor(() => {
      expect(result.current.status).toBe('error')
      expect(result.current.error).toBe('Analysis failed')
      expect(onError).toHaveBeenCalledWith('Analysis failed')
    })
  })

  it('should handle status updates', async () => {
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: true })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Simulate status update
    act(() => {
      mockWs.simulateMessage('status', {
        analysis_id: 'analysis-123',
        status: 'running',
      })
    })

    await waitFor(() => {
      expect(result.current.status).toBe('connected')
    })
  })

  it('should allow manual connect and disconnect', async () => {
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: false })
    )

    expect(result.current.isConnected).toBe(false)

    // Manual connect
    await act(async () => {
      await result.current.connect()
    })

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Manual disconnect
    act(() => {
      result.current.disconnect()
    })

    await waitFor(() => {
      expect(result.current.isConnected).toBe(false)
      expect(result.current.status).toBe('disconnected')
    })
  })

  it('should cleanup on unmount', async () => {
    const { result, unmount } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: true })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    const disconnectSpy = vi.spyOn(mockWs, 'disconnect')

    unmount()

    expect(disconnectSpy).toHaveBeenCalled()
  })

  it('should not connect when analysisId is null', () => {
    const { result } = renderHook(() =>
      useAnalysisProgress(null, { autoConnect: true })
    )

    expect(result.current.isConnected).toBe(false)
    expect(websocketModule.createAnalysisWebSocket).not.toHaveBeenCalled()
  })

  it('should handle multiple progress updates', async () => {
    const { result } = renderHook(() =>
      useAnalysisProgress('analysis-123', { autoConnect: true })
    )

    await waitFor(() => {
      expect(result.current.isConnected).toBe(true)
    })

    // Simulate multiple progress updates
    const updates = [
      { progress: 10, stage: 'loading', current_file: 'file1.py' },
      { progress: 30, stage: 'parsing', current_file: 'file2.py' },
      { progress: 60, stage: 'analyzing', current_file: 'file3.py' },
      { progress: 90, stage: 'generating_report', current_file: null },
    ]

    for (const update of updates) {
      act(() => {
        mockWs.simulateMessage('progress', update)
      })

      await waitFor(() => {
        expect(result.current.progress).toBe(update.progress)
        expect(result.current.stage).toBe(update.stage)
      })
    }
  })
})

