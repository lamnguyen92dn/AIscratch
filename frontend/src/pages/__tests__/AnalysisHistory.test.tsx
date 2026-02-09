import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { AnalysisHistory } from '../AnalysisHistory'
import * as analysisApi from '@/api/analysis'
import * as projectsApi from '@/api/projects'

vi.mock('@/api/analysis')
vi.mock('@/api/projects')

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

describe('AnalysisHistory', () => {
  const mockProjects = [
    {
      id: 'proj-1',
      name: 'Test Project 1',
      language: 'python',
      status: 'completed' as const,
      size_mb: 10,
      files_count: 50,
      created_at: '2024-01-15T10:00:00Z',
      updated_at: '2024-01-15T10:30:00Z',
    },
    {
      id: 'proj-2',
      name: 'Test Project 2',
      language: 'javascript',
      status: 'completed' as const,
      size_mb: 5,
      files_count: 30,
      created_at: '2024-01-16T10:00:00Z',
      updated_at: '2024-01-16T10:30:00Z',
    },
  ]

  const mockHistory = {
    data: [
      {
        id: 'analysis-1',
        project_id: 'proj-1',
        project_name: 'Test Project 1',
        status: 'completed' as const,
        started_at: '2024-01-15T10:00:00Z',
        completed_at: '2024-01-15T10:05:00Z',
        duration_seconds: 300,
        total_errors_found: 15,
        critical_count: 2,
        high_count: 5,
        medium_count: 6,
        low_count: 2,
        accuracy_estimate: 0.95,
        false_positive_estimate: 0.18,
      },
      {
        id: 'analysis-2',
        project_id: 'proj-2',
        project_name: 'Test Project 2',
        status: 'completed' as const,
        started_at: '2024-01-16T10:00:00Z',
        completed_at: '2024-01-16T10:03:00Z',
        duration_seconds: 180,
        total_errors_found: 8,
        critical_count: 1,
        high_count: 2,
        medium_count: 3,
        low_count: 2,
        accuracy_estimate: 0.92,
        false_positive_estimate: 0.20,
      },
      {
        id: 'analysis-3',
        project_id: 'proj-1',
        project_name: 'Test Project 1',
        status: 'running' as const,
        started_at: '2024-01-17T10:00:00Z',
      },
    ],
    pagination: {
      total: 3,
      skip: 0,
      limit: 20,
      has_more: false,
    },
  }

  beforeEach(() => {
    vi.clearAllMocks()
    vi.mocked(projectsApi.getProjects).mockResolvedValue({
      data: mockProjects,
      pagination: {
        total: 2,
        skip: 0,
        limit: 100,
        has_more: false,
      },
    })
    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(mockHistory)
  })

  it('renders page title and description', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    expect(screen.getByText('Analysis History')).toBeInTheDocument()
    expect(screen.getByText('View all past code analysis results')).toBeInTheDocument()
  })

  it('loads and displays analysis history', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const project1Names = screen.getAllByText('Test Project 1')
      expect(project1Names.length).toBeGreaterThan(0)
      expect(screen.getByText('Test Project 2')).toBeInTheDocument()
    })
  })

  it('displays status badges correctly', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const completedBadges = screen.getAllByText('completed')
      expect(completedBadges.length).toBe(2)
      expect(screen.getByText('running')).toBeInTheDocument()
    })
  })

  it('displays error counts for completed analyses', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('15')).toBeInTheDocument() // Total errors for analysis-1
      expect(screen.getByText('8')).toBeInTheDocument() // Total errors for analysis-2
    })
  })

  it('displays duration for completed analyses', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText(/5m 0s/)).toBeInTheDocument() // 300 seconds
      expect(screen.getByText(/3m 0s/)).toBeInTheDocument() // 180 seconds
    })
  })

  it('shows View Report button only for completed analyses', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const viewButtons = screen.getAllByText('View Report')
      expect(viewButtons.length).toBe(2) // Only for completed analyses
    })
  })

  it('navigates to report when View Report is clicked', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const viewButtons = screen.getAllByText('View Report')
      fireEvent.click(viewButtons[0])
    })

    expect(mockNavigate).toHaveBeenCalledWith('/analysis/analysis-1')
  })

  it('navigates to report when clicking on completed analysis row', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Click on the first completed analysis (not the running one)
    const completedRows = screen.getAllByText('completed')
    const firstCompletedRow = completedRows[0].closest('div[class*="cursor-pointer"]')
    if (firstCompletedRow) {
      fireEvent.click(firstCompletedRow)
    }

    expect(mockNavigate).toHaveBeenCalledWith('/analysis/analysis-1')
  })

  it('toggles filters panel when Filters button is clicked', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    const filtersButton = screen.getByText('Filters')
    
    // Filters should not be visible initially
    expect(screen.queryByText('All Statuses')).not.toBeInTheDocument()

    // Click to show filters
    fireEvent.click(filtersButton)
    expect(screen.getByText('All Statuses')).toBeInTheDocument()

    // Click to hide filters
    fireEvent.click(filtersButton)
    await waitFor(() => {
      expect(screen.queryByText('All Statuses')).not.toBeInTheDocument()
    })
  })

  it('filters by status', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Open filters
    const filtersButton = screen.getByText('Filters')
    fireEvent.click(filtersButton)

    // Select status filter
    const statusSelect = screen.getByLabelText('Status')
    fireEvent.change(statusSelect, { target: { value: 'completed' } })

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(
        0,
        20,
        expect.objectContaining({ status: 'completed' })
      )
    })
  })

  it('filters by project', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Open filters
    const filtersButton = screen.getByText('Filters')
    fireEvent.click(filtersButton)

    // Select project filter
    const projectSelect = screen.getByLabelText('Project')
    fireEvent.change(projectSelect, { target: { value: 'proj-1' } })

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(
        0,
        20,
        expect.objectContaining({ project_id: 'proj-1' })
      )
    })
  })

  it('filters by date range', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Open filters
    const filtersButton = screen.getByText('Filters')
    fireEvent.click(filtersButton)

    // Set date filters
    const fromDateInput = screen.getByLabelText('From Date')
    const toDateInput = screen.getByLabelText('To Date')
    
    fireEvent.change(fromDateInput, { target: { value: '2024-01-15' } })
    fireEvent.change(toDateInput, { target: { value: '2024-01-16' } })

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(
        0,
        20,
        expect.objectContaining({
          date_from: '2024-01-15',
          date_to: '2024-01-16',
        })
      )
    })
  })

  it('clears filters when Clear Filters is clicked', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Open filters and set a filter
    const filtersButton = screen.getByText('Filters')
    fireEvent.click(filtersButton)

    const statusSelect = screen.getByLabelText('Status')
    fireEvent.change(statusSelect, { target: { value: 'completed' } })

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(
        0,
        20,
        expect.objectContaining({ status: 'completed' })
      )
    })

    // Clear filters
    const clearButton = screen.getByText('Clear Filters')
    fireEvent.click(clearButton)

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(0, 20, {})
    })
  })

  it('displays pagination controls', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 0,
        limit: 20,
        has_more: true,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Page 1 of 3')).toBeInTheDocument()
      expect(screen.getByText('Previous')).toBeInTheDocument()
      expect(screen.getByText('Next')).toBeInTheDocument()
    })
  })

  it('navigates to next page when Next button is clicked', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 0,
        limit: 20,
        has_more: true,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Page 1 of 3')).toBeInTheDocument()
    })

    const nextButton = screen.getByText('Next')
    fireEvent.click(nextButton)

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(20, 20, {})
    })
  })

  it('navigates to previous page when Previous button is clicked', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 20,
        limit: 20,
        has_more: true,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    const previousButton = screen.getByText('Previous')
    fireEvent.click(previousButton)

    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(0, 20, {})
    })
  })

  it('disables Previous button on first page', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 0,
        limit: 20,
        has_more: true,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    const previousButton = screen.getByText('Previous')
    expect(previousButton).toBeDisabled()
  })

  it('disables Next button on last page', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 40,
        limit: 20,
        has_more: false,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    const nextButton = screen.getByText('Next')
    expect(nextButton).toBeDisabled()
  })

  it('displays results count', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Showing 1 - 3 of 3 results')).toBeInTheDocument()
    })
  })

  it('displays empty state when no history', async () => {
    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue({
      data: [],
      pagination: {
        total: 0,
        skip: 0,
        limit: 20,
        has_more: false,
      },
    })

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('No analysis history')).toBeInTheDocument()
      expect(
        screen.getByText('Start analyzing projects to see history here.')
      ).toBeInTheDocument()
    })
  })

  it('displays loading state', () => {
    vi.mocked(analysisApi.getAnalysisHistory).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    expect(screen.getByText('Loading history...')).toBeInTheDocument()
  })

  it('displays error message when API call fails', async () => {
    vi.mocked(analysisApi.getAnalysisHistory).mockRejectedValue(
      new Error('API Error')
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(
        screen.getByText('Failed to load analysis history. Please try again.')
      ).toBeInTheDocument()
    })
  })

  it('allows retry after error', async () => {
    vi.mocked(analysisApi.getAnalysisHistory)
      .mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockHistory)

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(
        screen.getByText('Failed to load analysis history. Please try again.')
      ).toBeInTheDocument()
    })

    const retryButton = screen.getByText('Retry')
    fireEvent.click(retryButton)

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })
  })

  it('displays severity counts for completed analyses', async () => {
    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      // Check for critical count
      const criticalLabels = screen.getAllByText('Critical:')
      expect(criticalLabels.length).toBeGreaterThan(0)
      
      // Check for high count
      const highLabels = screen.getAllByText('High:')
      expect(highLabels.length).toBeGreaterThan(0)
    })
  })

  it('resets to page 1 when filters change', async () => {
    const mockHistoryWithPagination = {
      ...mockHistory,
      pagination: {
        total: 50,
        skip: 20,
        limit: 20,
        has_more: true,
      },
    }

    vi.mocked(analysisApi.getAnalysisHistory).mockResolvedValue(
      mockHistoryWithPagination
    )

    render(
      <BrowserRouter>
        <AnalysisHistory />
      </BrowserRouter>
    )

    await waitFor(() => {
      const projectNames = screen.getAllByText('Test Project 1')
      expect(projectNames.length).toBeGreaterThan(0)
    })

    // Open filters and change status
    const filtersButton = screen.getByText('Filters')
    fireEvent.click(filtersButton)

    const statusSelect = screen.getByLabelText('Status')
    fireEvent.change(statusSelect, { target: { value: 'completed' } })

    // Should call with skip=0 (page 1)
    await waitFor(() => {
      expect(analysisApi.getAnalysisHistory).toHaveBeenCalledWith(
        0,
        20,
        expect.objectContaining({ status: 'completed' })
      )
    })
  })
})
