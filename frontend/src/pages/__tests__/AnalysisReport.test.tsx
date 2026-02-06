import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter, MemoryRouter, Route, Routes } from 'react-router-dom'
import { AnalysisReport } from '../AnalysisReport'
import * as reportsApi from '@/api/reports'
import type { AnalysisReport as AnalysisReportType } from '@/types'

// Mock the API
vi.mock('@/api/reports')

// Mock child components
vi.mock('@/components/reports/ErrorList', () => ({
  ErrorList: ({ errors }: any) => <div data-testid="error-list">Errors: {errors.length}</div>
}))

vi.mock('@/components/reports/QualityMetrics', () => ({
  QualityMetrics: () => <div data-testid="quality-metrics">Quality Metrics</div>
}))

vi.mock('@/components/reports/FileAnalysis', () => ({
  FileAnalysis: () => <div data-testid="file-analysis">File Analysis</div>
}))

vi.mock('@/components/reports/AnalysisTimeline', () => ({
  AnalysisTimeline: () => <div data-testid="analysis-timeline">Timeline</div>
}))

const mockReport: AnalysisReportType = {
  project_id: 'proj_123',
  analysis_id: 'analysis_456',
  status: 'completed',
  timestamp: '2024-01-15T10:30:00Z',
  duration: 42,
  summary: {
    total_files: 25,
    total_lines: 5420,
    total_errors: 15,
    critical: 2,
    high: 5,
    medium: 6,
    low: 2
  },
  errors: [
    {
      id: 'err_1',
      type: 'syntax_error',
      severity: 'critical',
      message: 'Syntax error detected',
      file_path: 'src/main.py',
      line_number: 10,
      column_number: 5,
      confidence: 0.95,
      explanation: 'Invalid syntax',
      suggestion: 'Fix the syntax'
    }
  ],
  metrics: {
    error_density: 2.77,
    code_quality_score: 85,
    maintainability_index: 78,
    cyclomatic_complexity: 12.5
  }
}

describe('AnalysisReport', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders loading state initially', () => {
    vi.mocked(reportsApi.getReport).mockImplementation(() => new Promise(() => {}))

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    expect(screen.getByText(/loading analysis report/i)).toBeInTheDocument()
  })

  it('renders report data successfully', async () => {
    vi.mocked(reportsApi.getReport).mockResolvedValue(mockReport)

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Analysis Report')).toBeInTheDocument()
    })

    // Check summary cards - use getAllByText for duplicate values
    const criticalAndLowCounts = screen.getAllByText('2')
    expect(criticalAndLowCounts).toHaveLength(2) // Critical and Low both have 2
    expect(screen.getByText('5')).toBeInTheDocument() // High count
    expect(screen.getByText('6')).toBeInTheDocument() // Medium count

    // Check metadata
    expect(screen.getByText(/Files: 25/)).toBeInTheDocument()
    expect(screen.getByText(/Duration: 42s/)).toBeInTheDocument()
  })

  it('displays error message when report fails to load', async () => {
    vi.mocked(reportsApi.getReport).mockRejectedValue(new Error('Failed to load'))

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText(/failed to load analysis report/i)).toBeInTheDocument()
    })
  })

  it('switches between tabs correctly', async () => {
    vi.mocked(reportsApi.getReport).mockResolvedValue(mockReport)

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Analysis Report')).toBeInTheDocument()
    })

    // Default tab should be errors
    expect(screen.getByTestId('error-list')).toBeInTheDocument()

    // Click on metrics tab
    const metricsTab = screen.getByRole('button', { name: /quality metrics/i })
    fireEvent.click(metricsTab)
    expect(screen.getByTestId('quality-metrics')).toBeInTheDocument()

    // Click on files tab
    const filesTab = screen.getByRole('button', { name: /file analysis/i })
    fireEvent.click(filesTab)
    expect(screen.getByTestId('file-analysis')).toBeInTheDocument()

    // Click on timeline tab
    const timelineTab = screen.getByRole('button', { name: /timeline/i })
    fireEvent.click(timelineTab)
    expect(screen.getByTestId('analysis-timeline')).toBeInTheDocument()
  })

  it('handles export button clicks', async () => {
    vi.mocked(reportsApi.getReport).mockResolvedValue(mockReport)
    vi.mocked(reportsApi.exportReport).mockResolvedValue(undefined)

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Analysis Report')).toBeInTheDocument()
    })

    // Click JSON export button
    const jsonButton = screen.getByRole('button', { name: /json/i })
    fireEvent.click(jsonButton)

    await waitFor(() => {
      expect(reportsApi.exportReport).toHaveBeenCalledWith('123', 'json')
    })
  })

  it('displays correct status badge', async () => {
    vi.mocked(reportsApi.getReport).mockResolvedValue(mockReport)

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('completed')).toBeInTheDocument()
    })
  })

  it('formats duration correctly', async () => {
    const reportWithLongDuration = {
      ...mockReport,
      duration: 125 // 2m 5s
    }
    vi.mocked(reportsApi.getReport).mockResolvedValue(reportWithLongDuration)

    render(
      <MemoryRouter initialEntries={['/analysis/123']}>
        <Routes>
          <Route path="/analysis/:id" element={<AnalysisReport />} />
        </Routes>
      </MemoryRouter>
    )

    await waitFor(() => {
      expect(screen.getByText(/Duration: 2m 5s/)).toBeInTheDocument()
    })
  })
})
