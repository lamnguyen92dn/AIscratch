import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { ModelConfiguration } from '../ModelConfiguration'
import * as modelsApi from '@/api/models'
import type { ModelInfo } from '@/types'

vi.mock('@/api/models')

// Mock window.location
delete (window as any).location
window.location = { href: '' } as any

describe('ModelConfiguration', () => {
  const mockCurrentModel: ModelInfo = {
    id: 'model_123',
    version: '1.0.0',
    accuracy: 0.95,
    false_positive_rate: 0.18,
    vram_usage_gb: 6.5,
    inference_time_ms: 250,
    is_active: true,
    is_production: true,
    created_at: '2024-01-15T10:30:00Z',
  }

  const mockVersions: ModelInfo[] = [
    mockCurrentModel,
    {
      id: 'model_122',
      version: '0.9.0',
      accuracy: 0.92,
      false_positive_rate: 0.22,
      vram_usage_gb: 7.0,
      inference_time_ms: 280,
      is_active: false,
      is_production: false,
      created_at: '2024-01-10T10:30:00Z',
    },
    {
      id: 'model_121',
      version: '0.8.0',
      accuracy: 0.90,
      false_positive_rate: 0.25,
      vram_usage_gb: 7.5,
      inference_time_ms: 300,
      is_active: false,
      is_production: false,
      created_at: '2024-01-05T10:30:00Z',
    },
  ]

  beforeEach(() => {
    vi.clearAllMocks()
    window.location.href = ''
  })

  it('renders model configuration page title', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Model Configuration')).toBeInTheDocument()
      expect(
        screen.getByText('Manage AI model settings, training, and version history')
      ).toBeInTheDocument()
    })
  })

  it('loads current model and versions on mount', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(modelsApi.getCurrentModel).toHaveBeenCalledTimes(1)
      expect(modelsApi.getModelVersions).toHaveBeenCalledTimes(1)
    })
  })

  it('renders all tabs', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Overview')).toBeInTheDocument()
      expect(screen.getByText('Training')).toBeInTheDocument()
      expect(screen.getByText('Dataset')).toBeInTheDocument()
      expect(screen.getByText('Comparison')).toBeInTheDocument()
      expect(screen.getByText('History')).toBeInTheDocument()
    })
  })

  it('displays current model information in overview tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Current Model')).toBeInTheDocument()
      expect(screen.getByText('Version 1.0.0')).toBeInTheDocument()
      expect(screen.getByText('95.00%')).toBeInTheDocument() // Accuracy
      expect(screen.getByText('18.00%')).toBeInTheDocument() // FPR
      expect(screen.getByText('6.50 GB')).toBeInTheDocument() // VRAM
      expect(screen.getByText('250 ms')).toBeInTheDocument() // Inference time
    })
  })

  it('displays performance metrics in overview tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Performance Metrics')).toBeInTheDocument()
      expect(screen.getByText('Accuracy')).toBeInTheDocument()
      expect(screen.getByText('False Positive Rate')).toBeInTheDocument()
    })
  })

  it('displays resource usage in overview tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Resource Usage')).toBeInTheDocument()
      expect(screen.getByText('VRAM Usage')).toBeInTheDocument()
      expect(screen.getByText('Inference Time')).toBeInTheDocument()
    })
  })

  it('calls updateModel when update button is clicked', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.updateModel).mockResolvedValue(mockCurrentModel)

    // Mock window.alert
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Update Model')).toBeInTheDocument()
    })

    const updateButton = screen.getByText('Update Model')
    fireEvent.click(updateButton)

    await waitFor(() => {
      expect(modelsApi.updateModel).toHaveBeenCalledWith('model_123')
      expect(alertSpy).toHaveBeenCalledWith('Model updated successfully')
    })

    alertSpy.mockRestore()
  })

  it('calls rollbackModel when rollback button is clicked', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.rollbackModel).mockResolvedValue(mockVersions[1])

    // Mock window.alert
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Rollback')).toBeInTheDocument()
    })

    const rollbackButton = screen.getByText('Rollback')
    fireEvent.click(rollbackButton)

    await waitFor(() => {
      expect(modelsApi.rollbackModel).toHaveBeenCalledWith('model_122')
      expect(alertSpy).toHaveBeenCalledWith('Model rolled back successfully')
    })

    alertSpy.mockRestore()
  })

  it('shows alert when rollback is attempted with no previous version', async () => {
    const singleVersion = [mockCurrentModel]
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(singleVersion)

    // Mock window.alert
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Rollback')).toBeInTheDocument()
    })

    const rollbackButton = screen.getByText('Rollback')
    fireEvent.click(rollbackButton)

    await waitFor(() => {
      expect(alertSpy).toHaveBeenCalledWith(
        'No previous version available for rollback'
      )
    })

    alertSpy.mockRestore()
  })

  it('switches to training tab when clicked', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Training')).toBeInTheDocument()
    })

    const trainingTab = screen.getByText('Training')
    fireEvent.click(trainingTab)

    await waitFor(() => {
      expect(screen.getByText('Training Configuration')).toBeInTheDocument()
      expect(screen.getByText('Dataset Size')).toBeInTheDocument()
      expect(screen.getByText('Batch Size')).toBeInTheDocument()
      expect(screen.getByText('Epochs')).toBeInTheDocument()
    })
  })

  it('displays training configuration form in training tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Training')).toBeInTheDocument()
    })

    const trainingTab = screen.getByText('Training')
    fireEvent.click(trainingTab)

    await waitFor(() => {
      expect(screen.getByText(/Learning Rate:/)).toBeInTheDocument()
      expect(screen.getByText(/Validation Split:/)).toBeInTheDocument()
      expect(screen.getByText('Start Training')).toBeInTheDocument()
    })
  })

  it('navigates to training dashboard when start training is clicked', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Training')).toBeInTheDocument()
    })

    const trainingTab = screen.getByText('Training')
    fireEvent.click(trainingTab)

    await waitFor(() => {
      expect(screen.getByText('Start Training')).toBeInTheDocument()
    })

    const startButton = screen.getByText('Start Training')
    fireEvent.click(startButton)

    expect(window.location.href).toBe('/training')
  })

  it('displays training tips in training tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Training')).toBeInTheDocument()
    })

    const trainingTab = screen.getByText('Training')
    fireEvent.click(trainingTab)

    await waitFor(() => {
      expect(screen.getByText('Training Tips')).toBeInTheDocument()
      expect(
        screen.getByText(
          'Start with a smaller dataset to validate configuration'
        )
      ).toBeInTheDocument()
    })
  })

  it('switches to history tab and displays version list', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      expect(screen.getByText('Version History')).toBeInTheDocument()
      expect(screen.getByText('Version 1.0.0')).toBeInTheDocument()
      expect(screen.getByText('Version 0.9.0')).toBeInTheDocument()
      expect(screen.getByText('Version 0.8.0')).toBeInTheDocument()
    })
  })

  it('displays version metrics in history tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      // Check for metrics labels
      const accuracyLabels = screen.getAllByText('Accuracy')
      const fprLabels = screen.getAllByText('FPR')
      const vramLabels = screen.getAllByText('VRAM')
      const inferenceLabels = screen.getAllByText('Inference')

      expect(accuracyLabels.length).toBeGreaterThan(0)
      expect(fprLabels.length).toBeGreaterThan(0)
      expect(vramLabels.length).toBeGreaterThan(0)
      expect(inferenceLabels.length).toBeGreaterThan(0)
    })
  })

  it('prompts for confirmation when selecting a version', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.updateModel).mockResolvedValue(mockVersions[1])

    // Mock window.confirm
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      expect(screen.getByText('Version 0.9.0')).toBeInTheDocument()
    })

    // Click on a version card
    const versionCards = screen.getAllByText(/Version \d+\.\d+\.\d+/)
    fireEvent.click(versionCards[1].closest('div')!)

    await waitFor(() => {
      expect(confirmSpy).toHaveBeenCalledWith(
        'Switch to version 0.9.0? This will replace the current model.'
      )
      expect(modelsApi.updateModel).toHaveBeenCalledWith('model_122')
      expect(alertSpy).toHaveBeenCalledWith('Model version switched successfully')
    })

    confirmSpy.mockRestore()
    alertSpy.mockRestore()
  })

  it('does not switch version when confirmation is cancelled', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    // Mock window.confirm to return false
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      expect(screen.getByText('Version 0.9.0')).toBeInTheDocument()
    })

    // Click on a version card
    const versionCards = screen.getAllByText(/Version \d+\.\d+\.\d+/)
    fireEvent.click(versionCards[1].closest('div')!)

    await waitFor(() => {
      expect(confirmSpy).toHaveBeenCalled()
      expect(modelsApi.updateModel).not.toHaveBeenCalled()
    })

    confirmSpy.mockRestore()
  })

  it('displays loading state while fetching data', () => {
    vi.mocked(modelsApi.getCurrentModel).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )
    vi.mocked(modelsApi.getModelVersions).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    // Check for the loading spinner
    const spinner = document.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })

  it('displays error state when data fails to load', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockRejectedValue(
      new Error('API Error')
    )
    vi.mocked(modelsApi.getModelVersions).mockRejectedValue(
      new Error('API Error')
    )

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Failed to load model information')).toBeInTheDocument()
      expect(screen.getByText('Retry')).toBeInTheDocument()
    })
  })

  it('allows retry after loading error', async () => {
    vi.mocked(modelsApi.getCurrentModel)
      .mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions)
      .mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Failed to load model information')).toBeInTheDocument()
    })

    const retryButton = screen.getByText('Retry')
    fireEvent.click(retryButton)

    await waitFor(() => {
      expect(screen.getByText('Current Model')).toBeInTheDocument()
    })
  })

  it('navigates to training dashboard from dataset tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Dataset')).toBeInTheDocument()
    })

    const datasetTab = screen.getByText('Dataset')
    fireEvent.click(datasetTab)

    await waitFor(() => {
      expect(screen.getByText('Dataset Overview')).toBeInTheDocument()
      expect(screen.getByText('Go to Training Dashboard')).toBeInTheDocument()
    })

    const goButton = screen.getByText('Go to Training Dashboard')
    fireEvent.click(goButton)

    expect(window.location.href).toBe('/training')
  })

  it('navigates to training dashboard from comparison tab', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Comparison')).toBeInTheDocument()
    })

    const comparisonTab = screen.getByText('Comparison')
    fireEvent.click(comparisonTab)

    await waitFor(() => {
      expect(screen.getByText('Model Comparison')).toBeInTheDocument()
      expect(screen.getByText('Go to Training Dashboard')).toBeInTheDocument()
    })

    const goButton = screen.getByText('Go to Training Dashboard')
    fireEvent.click(goButton)

    expect(window.location.href).toBe('/training')
  })

  it('displays empty state when no version history is available', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue([])

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      expect(screen.getByText('No version history available')).toBeInTheDocument()
    })
  })

  it('handles update model error gracefully', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.updateModel).mockRejectedValue(new Error('Update failed'))

    // Mock window.alert
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Update Model')).toBeInTheDocument()
    })

    const updateButton = screen.getByText('Update Model')
    fireEvent.click(updateButton)

    await waitFor(() => {
      expect(alertSpy).toHaveBeenCalledWith('Failed to update model')
    })

    alertSpy.mockRestore()
  })

  it('handles rollback model error gracefully', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.rollbackModel).mockRejectedValue(
      new Error('Rollback failed')
    )

    // Mock window.alert
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Rollback')).toBeInTheDocument()
    })

    const rollbackButton = screen.getByText('Rollback')
    fireEvent.click(rollbackButton)

    await waitFor(() => {
      expect(alertSpy).toHaveBeenCalledWith('Failed to rollback model')
    })

    alertSpy.mockRestore()
  })

  it('handles version switch error gracefully', async () => {
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue(mockCurrentModel)
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue(mockVersions)
    vi.mocked(modelsApi.updateModel).mockRejectedValue(
      new Error('Switch failed')
    )

    // Mock window.confirm and alert
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)
    const alertSpy = vi.spyOn(window, 'alert').mockImplementation(() => {})

    render(
      <BrowserRouter>
        <ModelConfiguration />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('History')).toBeInTheDocument()
    })

    const historyTab = screen.getByText('History')
    fireEvent.click(historyTab)

    await waitFor(() => {
      expect(screen.getByText('Version 0.9.0')).toBeInTheDocument()
    })

    // Click on a version card
    const versionCards = screen.getAllByText(/Version \d+\.\d+\.\d+/)
    fireEvent.click(versionCards[1].closest('div')!)

    await waitFor(() => {
      expect(alertSpy).toHaveBeenCalledWith('Failed to switch model version')
    })

    confirmSpy.mockRestore()
    alertSpy.mockRestore()
  })
})
