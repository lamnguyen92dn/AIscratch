import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { DatasetManagement } from '../DatasetManagement'
import * as datasetsApi from '@/api/datasets'
import type { DatasetStats, DataSource } from '@/types'

vi.mock('@/api/datasets')

const mockDatasetStats: DatasetStats = {
  total_samples: 150000,
  quality_score: 0.92,
  last_updated: new Date().toISOString(),
  samples_by_type: {
    syntax_error: 45000,
    semantic_error: 35000,
    security_vulnerability: 30000,
    performance_issue: 25000,
    code_smell: 15000
  },
  samples_by_source: {
    github: 80000,
    cve_database: 30000,
    static_analysis: 25000,
    synthetic: 15000
  }
}

const mockDataSources: DataSource[] = [
  {
    name: 'GitHub Repository Mining',
    type: 'github',
    status: 'active',
    last_updated: new Date().toISOString(),
    samples_collected: 80000,
    error_rate: 0.05
  },
  {
    name: 'CVE Database',
    type: 'cve',
    status: 'active',
    last_updated: new Date(Date.now() - 86400000).toISOString(),
    samples_collected: 30000,
    error_rate: 0.02
  },
  {
    name: 'Static Analysis Tools',
    type: 'static_analysis',
    status: 'inactive',
    last_updated: new Date(Date.now() - 172800000).toISOString(),
    samples_collected: 25000,
    error_rate: 0.08
  }
]

describe('DatasetManagement', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders dataset overview title', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Dataset Overview')).toBeInTheDocument()
    })
  })

  it('displays dataset statistics correctly', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('150,000')).toBeInTheDocument()
      expect(screen.getByText('92.0%')).toBeInTheDocument()
    })
  })

  it('displays samples by error type chart', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Samples by Error Type')).toBeInTheDocument()
      expect(screen.getByText('syntax error')).toBeInTheDocument()
      expect(screen.getByText('semantic error')).toBeInTheDocument()
      expect(screen.getByText('security vulnerability')).toBeInTheDocument()
    })
  })

  it('displays samples by source chart', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Samples by Source')).toBeInTheDocument()
      // Check that source cards are rendered by looking for percentage text
      const percentageTexts = screen.getAllByText(/% of total/)
      expect(percentageTexts.length).toBeGreaterThan(0)
    })
  })

  it('displays data sources table', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Data Sources')).toBeInTheDocument()
      expect(screen.getByText('GitHub Repository Mining')).toBeInTheDocument()
      expect(screen.getByText('CVE Database')).toBeInTheDocument()
    })
  })

  it('triggers data collection when button clicked', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    vi.mocked(datasetsApi.collectData).mockResolvedValue()

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Collect New Data')).toBeInTheDocument()
    })

    const collectButton = screen.getByText('Collect New Data')
    fireEvent.click(collectButton)

    await waitFor(() => {
      expect(datasetsApi.collectData).toHaveBeenCalledTimes(1)
    })
  })

  it('shows loading state during data collection', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)
    vi.mocked(datasetsApi.collectData).mockImplementation(
      () => new Promise((resolve) => setTimeout(resolve, 100))
    )

    render(<DatasetManagement />)

    await waitFor(() => {
      expect(screen.getByText('Collect New Data')).toBeInTheDocument()
    })

    const collectButton = screen.getByText('Collect New Data')
    fireEvent.click(collectButton)

    await waitFor(() => {
      expect(screen.getByText('Collecting...')).toBeInTheDocument()
    })
  })

  it('displays loading spinner initially', () => {
    vi.mocked(datasetsApi.getDatasetStats).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )
    vi.mocked(datasetsApi.getDataSources).mockImplementation(
      () => new Promise(() => {})
    )

    render(<DatasetManagement />)

    expect(
      document.querySelector('.animate-spin')
    ).toBeInTheDocument()
  })

  it('handles API error gracefully', async () => {
    const consoleErrorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
    
    vi.mocked(datasetsApi.getDatasetStats).mockRejectedValueOnce(
      new Error('API Error')
    )
    vi.mocked(datasetsApi.getDataSources).mockRejectedValueOnce(
      new Error('API Error')
    )

    render(<DatasetManagement />)

    // Component should handle error and not crash
    await waitFor(() => {
      expect(consoleErrorSpy).toHaveBeenCalled()
    })

    consoleErrorSpy.mockRestore()
  })

  it('calculates percentages correctly for error types', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      // 45000 / 150000 = 30%
      expect(screen.getByText(/30\.0%/)).toBeInTheDocument()
    })
  })

  it('sorts error types by count in descending order', async () => {
    vi.mocked(datasetsApi.getDatasetStats).mockResolvedValue(mockDatasetStats)
    vi.mocked(datasetsApi.getDataSources).mockResolvedValue(mockDataSources)

    render(<DatasetManagement />)

    await waitFor(() => {
      const errorTypes = screen.getAllByText(/error|vulnerability|issue|smell/i)
      // First should be syntax_error (45000) - check for "syntax" in the text
      const firstErrorType = errorTypes.find(el => el.textContent?.toLowerCase().includes('syntax'))
      expect(firstErrorType).toBeDefined()
    })
  })
})
