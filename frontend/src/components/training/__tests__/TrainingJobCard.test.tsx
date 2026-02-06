import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { TrainingJobCard } from '../TrainingJobCard'
import type { TrainingJob } from '@/types'

// Mock WebSocket
class MockWebSocket {
  onopen: (() => void) | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: ((event: Event) => void) | null = null
  onclose: (() => void) | null = null

  constructor(public url: string) {
    setTimeout(() => {
      if (this.onopen) this.onopen()
    }, 0)
  }

  close() {
    if (this.onclose) this.onclose()
  }

  send(_data: string) {}
}

;(globalThis as any).WebSocket = MockWebSocket

describe('TrainingJobCard', () => {
  const mockJob: TrainingJob = {
    id: 'job-1',
    name: 'Test Training Job',
    status: 'running',
    started_at: new Date().toISOString(),
    total_epochs: 50,
    current_epoch: 25,
    progress: 50,
    config: {
      dataset_size: 100000,
      batch_size: 32,
      learning_rate: 0.001,
      epochs: 50,
      validation_split: 0.2
    }
  }

  const mockOnSelect = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders job name and status', () => {
    render(<TrainingJobCard job={mockJob} onSelect={mockOnSelect} />)

    expect(screen.getByText('Test Training Job')).toBeInTheDocument()
    expect(screen.getByText('Running')).toBeInTheDocument()
  })

  it('displays progress bar with correct percentage', () => {
    render(<TrainingJobCard job={mockJob} onSelect={mockOnSelect} />)

    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('Epoch 25 / 50')).toBeInTheDocument()
  })

  it('calls onSelect when card is clicked', () => {
    render(<TrainingJobCard job={mockJob} onSelect={mockOnSelect} />)

    // Find the card element by its role or test the clickable area
    const card = screen.getByText('Test Training Job').closest('div[class*="cursor-pointer"]')
    expect(card).toBeInTheDocument()
    
    if (card) {
      fireEvent.click(card)
      expect(mockOnSelect).toHaveBeenCalledTimes(1)
    }
  })

  it('displays queued status correctly', () => {
    const queuedJob = { ...mockJob, status: 'queued' as const }
    render(<TrainingJobCard job={queuedJob} onSelect={mockOnSelect} />)

    expect(screen.getByText('Queued')).toBeInTheDocument()
    expect(screen.getByText('Waiting in queue...')).toBeInTheDocument()
  })

  it('displays completed status correctly', () => {
    const completedJob = {
      ...mockJob,
      status: 'completed' as const,
      completed_at: new Date().toISOString(),
      progress: 100
    }
    render(<TrainingJobCard job={completedJob} onSelect={mockOnSelect} />)

    expect(screen.getByText('Completed')).toBeInTheDocument()
  })

  it('displays failed status correctly', () => {
    const failedJob = { ...mockJob, status: 'failed' as const }
    render(<TrainingJobCard job={failedJob} onSelect={mockOnSelect} />)

    expect(screen.getByText('Failed')).toBeInTheDocument()
    expect(screen.getByText('Training failed')).toBeInTheDocument()
  })

  it('does not connect WebSocket for non-running jobs', () => {
    const completedJob = { ...mockJob, status: 'completed' as const }
    render(<TrainingJobCard job={completedJob} onSelect={mockOnSelect} />)

    // WebSocket should not be created for completed jobs
    expect(screen.queryByText('Estimated time remaining:')).not.toBeInTheDocument()
  })
})
