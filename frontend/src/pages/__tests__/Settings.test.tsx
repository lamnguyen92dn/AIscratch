import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Settings } from '../Settings'
import * as settingsApi from '@/api/settings'
import type { Settings as SettingsType } from '@/types'

vi.mock('@/api/settings')

// Mock toast
vi.mock('react-hot-toast', () => ({
  default: {
    success: vi.fn(),
    error: vi.fn()
  }
}))

describe('Settings', () => {
  const mockSettings: SettingsType = {
    confidence_threshold: 0.7,
    max_analysis_time: 300,
    use_gpu: true,
    max_vram_usage: 8,
    offline_mode: false,
    encrypt_data: true,
    auto_delete: false
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders settings page title and description', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Settings')).toBeInTheDocument()
      expect(
        screen.getByText('Configure your AI Code Analyzer preferences')
      ).toBeInTheDocument()
    })
  })

  it('loads and displays current settings', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(settingsApi.getSettings).toHaveBeenCalledTimes(1)
    })
  })

  it('renders all settings sections', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('General Settings')).toBeInTheDocument()
      expect(screen.getByText('Analysis Settings')).toBeInTheDocument()
      expect(screen.getByText('Performance Settings')).toBeInTheDocument()
      expect(screen.getByText('Privacy & Security')).toBeInTheDocument()
    })
  })

  it('renders general settings options', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Auto-delete Projects')).toBeInTheDocument()
      expect(
        screen.getByText(
          'Automatically delete project data after analysis completes'
        )
      ).toBeInTheDocument()
    })
  })

  it('renders analysis settings options', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Confidence Threshold')).toBeInTheDocument()
      expect(screen.getByText('Max Analysis Time')).toBeInTheDocument()
    })
  })

  it('renders performance settings options', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Use GPU')).toBeInTheDocument()
      expect(screen.getByText('Max VRAM Usage')).toBeInTheDocument()
    })
  })

  it('renders privacy settings options', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Offline Mode')).toBeInTheDocument()
      expect(screen.getByText('Encrypt Data')).toBeInTheDocument()
    })
  })

  it('enables save button when settings are changed', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Save Changes')).toBeInTheDocument()
    })

    const saveButton = screen.getByText('Save Changes')
    expect(saveButton).toBeDisabled()

    // Change a setting by clicking a toggle
    const toggles = screen.getAllByRole('switch')
    fireEvent.click(toggles[0])

    await waitFor(() => {
      expect(saveButton).not.toBeDisabled()
    })
  })

  it('shows unsaved changes warning when settings are modified', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Save Changes')).toBeInTheDocument()
    })

    // Change a setting
    const toggles = screen.getAllByRole('switch')
    fireEvent.click(toggles[0])

    await waitFor(() => {
      expect(screen.getByText('Unsaved Changes')).toBeInTheDocument()
      expect(
        screen.getByText(
          'You have unsaved changes. Click "Save Changes" to apply them.'
        )
      ).toBeInTheDocument()
    })
  })

  it('saves settings when save button is clicked', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)
    vi.mocked(settingsApi.updateSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Save Changes')).toBeInTheDocument()
    })

    // Change a setting
    const toggles = screen.getAllByRole('switch')
    fireEvent.click(toggles[0])

    await waitFor(() => {
      const saveButton = screen.getByText('Save Changes')
      expect(saveButton).not.toBeDisabled()
    })

    const saveButton = screen.getByText('Save Changes')
    fireEvent.click(saveButton)

    await waitFor(() => {
      expect(settingsApi.updateSettings).toHaveBeenCalledTimes(1)
    })
  })

  it('validates confidence threshold range', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Confidence Threshold')).toBeInTheDocument()
    })

    // The slider should have min=0 and max=1
    const sliders = screen.getAllByRole('slider')
    const confidenceSlider = sliders[0]
    
    expect(confidenceSlider).toHaveAttribute('min', '0')
    expect(confidenceSlider).toHaveAttribute('max', '1')
  })

  it('validates max analysis time input', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Max Analysis Time')).toBeInTheDocument()
    })

    const inputs = screen.getAllByRole('spinbutton')
    const timeInput = inputs.find(
      (input) =>
        input.getAttribute('min') === '30' && input.getAttribute('max') === '3600'
    )

    expect(timeInput).toBeDefined()
    expect(timeInput).toHaveAttribute('min', '30')
    expect(timeInput).toHaveAttribute('max', '3600')
  })

  it('validates max VRAM usage input', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Max VRAM Usage')).toBeInTheDocument()
    })

    const inputs = screen.getAllByRole('spinbutton')
    const vramInput = inputs.find(
      (input) =>
        input.getAttribute('min') === '1' && input.getAttribute('max') === '8'
    )

    expect(vramInput).toBeDefined()
    expect(vramInput).toHaveAttribute('min', '1')
    expect(vramInput).toHaveAttribute('max', '8')
  })

  it('disables VRAM input when GPU is disabled', async () => {
    const settingsWithoutGPU = { ...mockSettings, use_gpu: false }
    vi.mocked(settingsApi.getSettings).mockResolvedValue(settingsWithoutGPU)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Max VRAM Usage')).toBeInTheDocument()
    })

    const inputs = screen.getAllByRole('spinbutton')
    const vramInput = inputs.find(
      (input) =>
        input.getAttribute('min') === '1' && input.getAttribute('max') === '8'
    )

    expect(vramInput).toBeDisabled()
  })

  it('cancels changes when cancel button is clicked', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Save Changes')).toBeInTheDocument()
    })

    // Change a setting
    const toggles = screen.getAllByRole('switch')
    fireEvent.click(toggles[0])

    await waitFor(() => {
      const cancelButton = screen.getByText('Cancel')
      expect(cancelButton).not.toBeDisabled()
    })

    const cancelButton = screen.getByText('Cancel')
    fireEvent.click(cancelButton)

    await waitFor(() => {
      expect(settingsApi.getSettings).toHaveBeenCalledTimes(2)
    })
  })

  it('shows confirmation dialog when resetting settings', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)
    
    // Mock window.confirm
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Reset to Defaults')).toBeInTheDocument()
    })

    const resetButton = screen.getByText('Reset to Defaults')
    fireEvent.click(resetButton)

    expect(confirmSpy).toHaveBeenCalledWith(
      'Are you sure you want to reset all settings to defaults?'
    )

    confirmSpy.mockRestore()
  })

  it('resets settings when confirmed', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)
    
    // Mock window.confirm to return true
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Reset to Defaults')).toBeInTheDocument()
    })

    const resetButton = screen.getByText('Reset to Defaults')
    fireEvent.click(resetButton)

    await waitFor(() => {
      expect(settingsApi.getSettings).toHaveBeenCalledTimes(2)
    })

    confirmSpy.mockRestore()
  })

  it('displays loading state while fetching settings', () => {
    vi.mocked(settingsApi.getSettings).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    // Check for the loading spinner
    const spinner = document.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })

  it('displays error state when settings fail to load', async () => {
    vi.mocked(settingsApi.getSettings).mockRejectedValue(
      new Error('API Error')
    )

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Failed to load settings')).toBeInTheDocument()
      expect(screen.getByText('Retry')).toBeInTheDocument()
    })
  })

  it('allows retry after loading error', async () => {
    vi.mocked(settingsApi.getSettings)
      .mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockSettings)

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Failed to load settings')).toBeInTheDocument()
    })

    const retryButton = screen.getByText('Retry')
    fireEvent.click(retryButton)

    await waitFor(() => {
      expect(screen.getByText('General Settings')).toBeInTheDocument()
    })
  })

  it('disables save button while saving', async () => {
    vi.mocked(settingsApi.getSettings).mockResolvedValue(mockSettings)
    vi.mocked(settingsApi.updateSettings).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <Settings />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Save Changes')).toBeInTheDocument()
    })

    // Change a setting
    const toggles = screen.getAllByRole('switch')
    fireEvent.click(toggles[0])

    await waitFor(() => {
      const saveButton = screen.getByText('Save Changes')
      expect(saveButton).not.toBeDisabled()
    })

    const saveButton = screen.getByText('Save Changes')
    fireEvent.click(saveButton)

    await waitFor(() => {
      expect(screen.getByText('Loading...')).toBeInTheDocument()
    })
  })
})
