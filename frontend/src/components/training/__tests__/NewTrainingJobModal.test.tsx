import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { NewTrainingJobModal } from '../NewTrainingJobModal'
import * as trainingApi from '@/api/training'

vi.mock('@/api/training')

describe('NewTrainingJobModal', () => {
  const mockOnClose = vi.fn()
  const mockOnSuccess = vi.fn()

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('does not render when isOpen is false', () => {
    render(
      <NewTrainingJobModal
        isOpen={false}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    expect(screen.queryByText('Start New Training Job')).not.toBeInTheDocument()
  })

  it('renders modal when isOpen is true', () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    expect(screen.getByText('Start New Training Job')).toBeInTheDocument()
  })

  it('displays all form fields', () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    expect(screen.getByLabelText(/Job Name/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Dataset Size/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Validation Split/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Epochs/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Batch Size/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Learning Rate/i)).toBeInTheDocument()
  })

  it('validates required fields', async () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText('Job name is required')).toBeInTheDocument()
    })

    expect(trainingApi.startTraining).not.toHaveBeenCalled()
  })

  it('validates dataset size minimum', async () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const nameInput = screen.getByLabelText(/Job Name/i)
    const datasetInput = screen.getByLabelText(/Dataset Size/i)

    fireEvent.change(nameInput, { target: { value: 'Test Job' } })
    fireEvent.change(datasetInput, { target: { value: '500' } })

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    // Should not call API with invalid data
    expect(trainingApi.startTraining).not.toHaveBeenCalled()
  })

  it('validates batch size range', async () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const nameInput = screen.getByLabelText(/Job Name/i)
    const batchInput = screen.getByLabelText(/Batch Size/i)

    fireEvent.change(nameInput, { target: { value: 'Test Job' } })
    fireEvent.change(batchInput, { target: { value: '500' } })

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    // Should not call API with invalid data
    expect(trainingApi.startTraining).not.toHaveBeenCalled()
  })

  it('submits form with valid data', async () => {
    vi.mocked(trainingApi.startTraining).mockResolvedValue({
      id: 'job-1',
      name: 'Test Job',
      status: 'queued',
      started_at: new Date().toISOString(),
      total_epochs: 50,
      current_epoch: 0,
      progress: 0,
      config: {
        dataset_size: 100000,
        batch_size: 32,
        learning_rate: 0.001,
        epochs: 50,
        validation_split: 0.2
      }
    })

    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const nameInput = screen.getByLabelText(/Job Name/i)
    fireEvent.change(nameInput, { target: { value: 'Test Job' } })

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(trainingApi.startTraining).toHaveBeenCalledWith({
        name: 'Test Job',
        config: {
          dataset_size: 100000,
          batch_size: 32,
          learning_rate: 0.001,
          epochs: 50,
          validation_split: 0.2
        }
      })
      expect(mockOnSuccess).toHaveBeenCalled()
    })
  })

  it('closes modal when cancel button clicked', () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const cancelButton = screen.getByText('Cancel')
    fireEvent.click(cancelButton)

    expect(mockOnClose).toHaveBeenCalled()
  })

  it('closes modal when background overlay clicked', () => {
    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const overlay = screen.getByText('Start New Training Job').closest('div')?.previousSibling
    if (overlay) {
      fireEvent.click(overlay)
      expect(mockOnClose).toHaveBeenCalled()
    }
  })

  it('disables submit button while submitting', async () => {
    vi.mocked(trainingApi.startTraining).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const nameInput = screen.getByLabelText(/Job Name/i)
    fireEvent.change(nameInput, { target: { value: 'Test Job' } })

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(screen.getByText('Starting...')).toBeInTheDocument()
    })
  })

  it('handles API error gracefully', async () => {
    vi.mocked(trainingApi.startTraining).mockRejectedValue(
      new Error('API Error')
    )

    render(
      <NewTrainingJobModal
        isOpen={true}
        onClose={mockOnClose}
        onSuccess={mockOnSuccess}
      />
    )

    const nameInput = screen.getByLabelText(/Job Name/i)
    fireEvent.change(nameInput, { target: { value: 'Test Job' } })

    const submitButton = screen.getByText('Start Training')
    fireEvent.click(submitButton)

    await waitFor(() => {
      expect(mockOnSuccess).not.toHaveBeenCalled()
    })
  })
})
