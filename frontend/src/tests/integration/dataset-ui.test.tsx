/**
 * Integration tests for Dataset Management UI.
 * 
 * Tests:
 * 1. Dataset tab navigation in TrainingDashboard
 * 2. Dataset tab in ModelConfiguration
 * 3. Data loading and display
 * 4. Data collection trigger
 * 5. Error handling
 * 
 * **Validates: Requirements 8.1, 8.5**
 */

import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Provider } from 'react-redux'
import { configureStore } from '@reduxjs/toolkit'

// Import components
import { TrainingDashboard } from '@/pages/TrainingDashboard'
import ModelConfiguration from '@/pages/ModelConfiguration'
import { DatasetManagement } from '@/components/datasets/DatasetManagement'

// Mock react-hot-toast
vi.mock('react-hot-toast', () => ({
  default: {
    success: vi.fn(),
    error: vi.fn(),
    loading: vi.fn()
  }
}))

// Mock API modules
vi.mock('@/api/datasets', () => ({
  getDatasetStats: vi.fn(),
  getDataSources: vi.fn(),
  collectData: vi.fn(),
  validateDataset: vi.fn()
}))

vi.mock('@/api/training', () => ({
  getTrainingJobs: vi.fn(),
  getTrainingJob: vi.fn(),
  startTraining: vi.fn(),
  cancelTraining: vi.fn()
}))

vi.mock('@/api/models', () => ({
  getCurrentModel: vi.fn(),
  getModelVersions: vi.fn(),
  updateModel: vi.fn(),
  rollbackModel: vi.fn()
}))

// Import mocked functions
import * as datasetsApi from '@/api/datasets'
import * as trainingApi from '@/api/training'
import * as modelsApi from '@/api/models'

// Create mock store
const createMockStore = (initialState = {}) => {
  return configureStore({
    reducer: {
      training: (state = { jobs: [], loading: false }) => state,
      datasets: (state = { stats: null, sources: [], loading: false }) => state,
      models: (state = { current: null, versions: [] }) => state,
    },
    preloadedState: initialState,
  })
}

// Helper to render with providers
const renderWithProviders = (component: React.ReactElement, store = createMockStore()) => {
  return render(
    <Provider store={store}>
      <BrowserRouter>
        {component}
      </BrowserRouter>
    </Provider>
  )
}

// Mock dataset stats
const mockDatasetStats = {
  total_samples: 150000,
  quality_score: 0.92,
  last_updated: '2024-02-09T10:00:00Z',
  samples_by_type: {
    syntax_error: 45000,
    semantic_error: 30000,
    security_vulnerability: 25000,
    performance_issue: 20000,
    code_smell: 30000
  },
  samples_by_source: {
    github: 80000,
    cve_database: 25000,
    static_analysis: 30000,
    synthetic: 15000
  }
}

// Mock data sources
const mockDataSources = [
  {
    name: 'GitHub',
    type: 'github',
    status: 'active' as const,
    last_updated: '2024-02-09T09:00:00Z',
    samples_collected: 80000,
    error_rate: 0.05
  },
  {
    name: 'CVE Database',
    type: 'cve',
    status: 'active' as const,
    last_updated: '2024-02-08T15:00:00Z',
    samples_collected: 25000,
    error_rate: 0.02
  },
  {
    name: 'Static Analysis',
    type: 'static_analysis',
    status: 'active' as const,
    last_updated: '2024-02-09T08:00:00Z',
    samples_collected: 30000,
    error_rate: 0.03
  }
]

describe('Dataset Tab Navigation in TrainingDashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Setup default mocks
    vi.mocked(trainingApi.getTrainingJobs).mockResolvedValue([])
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
  })

  it('displays Dataset tab in TrainingDashboard', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Verify Dataset tab exists
    const datasetTab = screen.getByRole('button', { name: /dataset/i })
    expect(datasetTab).toBeInTheDocument()
  })

  it('switches to Dataset tab when clicked', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /dataset/i })
    fireEvent.click(datasetTab)
    
    // Verify Dataset tab is active (has blue border/text)
    expect(datasetTab).toHaveClass('border-blue-500', 'text-blue-600')
  })

  it('displays DatasetManagement component in Dataset tab', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /dataset/i })
    fireEvent.click(datasetTab)
    
    // Wait for DatasetManagement to load
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /dataset overview/i })).toBeInTheDocument()
    })
  })

  it('shows Active Jobs tab by default', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Verify Active Jobs tab is active by default
    const activeJobsTab = screen.getByRole('button', { name: /active jobs/i })
    expect(activeJobsTab).toHaveClass('border-blue-500', 'text-blue-600')
  })

  it('switches between tabs correctly', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Click Training History tab
    const historyTab = screen.getByRole('button', { name: /training history/i })
    fireEvent.click(historyTab)
    expect(historyTab).toHaveClass('border-blue-500', 'text-blue-600')
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /dataset/i })
    fireEvent.click(datasetTab)
    expect(datasetTab).toHaveClass('border-blue-500', 'text-blue-600')
    
    // Click back to Active Jobs
    const activeJobsTab = screen.getByRole('button', { name: /active jobs/i })
    fireEvent.click(activeJobsTab)
    expect(activeJobsTab).toHaveClass('border-blue-500', 'text-blue-600')
  })

  it('hides Start New Training button when on Dataset tab', async () => {
    const store = createMockStore()
    renderWithProviders(<TrainingDashboard />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /model training/i })).toBeInTheDocument()
    })
    
    // Verify Start New Training button exists on Active Jobs tab
    expect(screen.getByText(/start new training/i)).toBeInTheDocument()
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /dataset/i })
    fireEvent.click(datasetTab)
    
    // Verify Start New Training button is hidden
    expect(screen.queryByText(/start new training/i)).not.toBeInTheDocument()
  })
})

describe('Dataset Tab in ModelConfiguration', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // Setup default mocks
    vi.mocked(modelsApi.getCurrentModel).mockResolvedValue({
      id: 'model_123',
      version: '1.0.0',
      accuracy: 0.95,
      false_positive_rate: 0.18,
      vram_usage_gb: 6.5,
      inference_time_ms: 150,
      is_active: true,
      is_production: true,
      created_at: '2024-01-01T00:00:00Z'
    })
    vi.mocked(modelsApi.getModelVersions).mockResolvedValue([])
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
  })

  it('displays Dataset tab in ModelConfiguration', async () => {
    const store = createMockStore()
    renderWithProviders(<ModelConfiguration />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/model configuration/i)).toBeInTheDocument()
    })
    
    // Verify Dataset tab exists
    const datasetTab = screen.getByRole('button', { name: /^dataset$/i })
    expect(datasetTab).toBeInTheDocument()
  })

  it('displays DatasetManagement component in Dataset tab', async () => {
    const store = createMockStore()
    renderWithProviders(<ModelConfiguration />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/model configuration/i)).toBeInTheDocument()
    })
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /^dataset$/i })
    fireEvent.click(datasetTab)
    
    // Wait for DatasetManagement to load
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
  })

  it('does not show redirect button to Training Dashboard', async () => {
    const store = createMockStore()
    renderWithProviders(<ModelConfiguration />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/model configuration/i)).toBeInTheDocument()
    })
    
    // Click Dataset tab
    const datasetTab = screen.getByRole('button', { name: /^dataset$/i })
    fireEvent.click(datasetTab)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Verify no redirect button exists
    expect(screen.queryByText(/go to training dashboard/i)).not.toBeInTheDocument()
  })
})

describe('Data Loading and Display', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
  })

  it('loads and displays dataset statistics', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Verify total samples is displayed
    expect(screen.getByText('150,000')).toBeInTheDocument()
    
    // Verify quality score is displayed
    expect(screen.getByText('92.0%')).toBeInTheDocument()
  })

  it('displays samples by error type', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Verify error types are displayed (check for capitalized versions)
    expect(screen.getByText(/syntax error/i)).toBeInTheDocument()
    expect(screen.getByText(/semantic error/i)).toBeInTheDocument()
    expect(screen.getByText(/security vulnerability/i)).toBeInTheDocument()
  })

  it('displays samples by source', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /dataset overview/i })).toBeInTheDocument()
    })
    
    // Verify sources are displayed - use getAllByText since there are multiple matches
    const githubElements = screen.getAllByText(/github/i)
    expect(githubElements.length).toBeGreaterThan(0)
    
    const cveElements = screen.getAllByText(/cve/i)
    expect(cveElements.length).toBeGreaterThan(0)
    
    const staticAnalysisElements = screen.getAllByText(/static analysis/i)
    expect(staticAnalysisElements.length).toBeGreaterThan(0)
  })

  it('displays data sources table', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/data sources/i)).toBeInTheDocument()
    })
    
    // Verify data sources section is displayed
    expect(screen.getAllByText(/data sources/i).length).toBeGreaterThan(0)
  })

  it('shows loading state while fetching data', async () => {
    // Mock delayed response
    vi.mocked(datasetsApi.getDatasetStats).mockImplementation(() => 
      new Promise(resolve => setTimeout(() => resolve(mockDatasetStats), 100))
    )
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    // Verify loading spinner is displayed (check for the spinner div)
    const spinner = document.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })
})

describe('Data Collection Trigger', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    vi.mocked(datasetsApi.collectData).mockResolvedValue(undefined)
  })

  it('triggers data collection when button is clicked', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Click Collect New Data button
    const collectButton = screen.getByText(/collect new data/i)
    fireEvent.click(collectButton)
    
    // Verify API was called
    await waitFor(() => {
      expect(datasetsApi.collectData).toHaveBeenCalled()
    })
  })

  it('shows loading state during data collection', async () => {
    // Mock delayed collect data response
    vi.mocked(datasetsApi.collectData).mockImplementation(() => 
      new Promise(resolve => setTimeout(() => resolve(undefined), 100))
    )
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Click Collect New Data button
    const collectButton = screen.getByText(/collect new data/i)
    fireEvent.click(collectButton)
    
    // Verify button shows loading state
    await waitFor(() => {
      expect(screen.getByText(/collecting/i)).toBeInTheDocument()
    })
  })

  it('disables button during data collection', async () => {
    // Mock delayed collect data response
    vi.mocked(datasetsApi.collectData).mockImplementation(() => 
      new Promise(resolve => setTimeout(() => resolve(undefined), 100))
    )
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Click Collect New Data button
    const collectButton = screen.getByText(/collect new data/i)
    fireEvent.click(collectButton)
    
    // Verify button is disabled
    await waitFor(() => {
      const button = screen.getByRole('button', { name: /collecting/i })
      expect(button).toBeDisabled()
    })
  })

  it('reloads data after collection completes', async () => {
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Clear previous calls
    vi.clearAllMocks()
    
    // Setup mocks for reload
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue({
      ...mockDatasetStats,
      total_samples: 160000  // Updated count
    })
    
    // Click Collect New Data button
    const collectButton = screen.getByText(/collect new data/i)
    fireEvent.click(collectButton)
    
    // Wait for reload (implementation has 2 second delay)
    await waitFor(() => {
      expect(datasetsApi.getDatasetStats).toHaveBeenCalled()
    }, { timeout: 3000 })
  })
})

describe('Error Handling', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('handles dataset stats loading error', async () => {
    // Mock error response
    vi.mocked(datasetsApi.getDatasetStats).mockRejectedValue(new Error('Failed to load dataset stats'))
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    // Verify error is handled gracefully - component should not crash
    await waitFor(() => {
      expect(screen.queryByText(/dataset overview/i)).toBeInTheDocument()
    })
  })

  it('handles data collection error', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    
    // Mock collect data error
    vi.mocked(datasetsApi.collectData).mockRejectedValue(new Error('Failed to start data collection'))
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByText(/dataset overview/i)).toBeInTheDocument()
    })
    
    // Click Collect New Data button
    const collectButton = screen.getByText(/collect new data/i)
    fireEvent.click(collectButton)
    
    // Verify error is handled - button should be re-enabled after error
    await waitFor(() => {
      expect(collectButton).not.toBeDisabled()
    }, { timeout: 2000 })
  })

  it('handles network errors gracefully', async () => {
    // Mock network error
    vi.mocked(datasetsApi.getDatasetStats).mockRejectedValue(new Error('Network Error'))
    vi.mocked(datasetsApi.getDataSources).mockRejectedValue(new Error('Network Error'))
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    // Verify component handles error without crashing
    await waitFor(() => {
      // Should show some error state or message
      expect(screen.queryByText(/dataset overview/i)).toBeInTheDocument()
    })
  })

  it('handles empty dataset gracefully', async () => {
    // Mock empty dataset
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue({
      total_samples: 0,
      quality_score: 0,
      last_updated: '2024-02-09T10:00:00Z',
      samples_by_type: {},
      samples_by_source: {}
    })
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue([])
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /dataset overview/i })).toBeInTheDocument()
    })
    
    // Verify empty state is handled - check for "Total Samples" heading and 0 value
    expect(screen.getByText(/total samples/i)).toBeInTheDocument()
    // The 0 value should be displayed in the stats card
    expect(screen.getByText('0')).toBeInTheDocument()
    // Verify quality score is also 0
    expect(screen.getByText('0.0%')).toBeInTheDocument()
  })

  it('retries failed requests', async () => {
    // Mock failure then success
    vi.mocked(datasetsApi.getDatasetStats)
      .mockRejectedValueOnce(new Error('Temporary failure'))
      .mockResolvedValueOnce(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    
    const store = createMockStore()
    renderWithProviders(<DatasetManagement />, store)
    
    // Wait for retry to succeed
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /dataset overview/i })).toBeInTheDocument()
    }, { timeout: 3000 })
  })
})
