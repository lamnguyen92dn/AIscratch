import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Dashboard } from '../Dashboard'
import * as statisticsApi from '@/api/statistics'

vi.mock('@/api/statistics')

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate
  }
})

describe('Dashboard', () => {
  const mockStats = {
    total_projects: 42,
    total_errors: 150,
    avg_accuracy: 95.5,
    avg_fpr: 18.2,
    recent_analyses: [
      {
        id: 'analysis-1',
        project_name: 'Test Project',
        timestamp: new Date().toISOString(),
        duration: 45,
        total_errors: 10,
        critical: 2,
        high: 3,
        status: 'completed' as const
      }
    ],
    error_trends: [
      { date: '2024-01-15', count: 10 },
      { date: '2024-01-16', count: 15 }
    ],
    language_distribution: [
      { language: 'Python', count: 25 },
      { language: 'JavaScript', count: 17 }
    ]
  }

  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders dashboard title and description', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    expect(screen.getByText('Dashboard')).toBeInTheDocument()
    expect(
      screen.getByText(/Overview of your code analysis activity/i)
    ).toBeInTheDocument()
  })

  it('loads and displays dashboard statistics', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('42')).toBeInTheDocument()
      expect(screen.getByText('150')).toBeInTheDocument()
      expect(screen.getByText('95.5%')).toBeInTheDocument()
      expect(screen.getByText('18.2%')).toBeInTheDocument()
    })
  })

  it('displays stat card titles', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Total Projects')).toBeInTheDocument()
      expect(screen.getByText('Errors Found')).toBeInTheDocument()
      expect(screen.getByText('Avg Accuracy')).toBeInTheDocument()
      expect(screen.getByText('False Positive Rate')).toBeInTheDocument()
    })
  })

  it('renders quick actions section', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Quick Actions')).toBeInTheDocument()
      expect(screen.getByText('Upload Project')).toBeInTheDocument()
      expect(screen.getByText('Browse Projects')).toBeInTheDocument()
      expect(screen.getByText('Settings')).toBeInTheDocument()
    })
  })

  it('renders recent analysis section', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(
      () => {
        expect(screen.getByText('Recent Analysis')).toBeInTheDocument()
        expect(screen.getByText('Test Project')).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('renders error trend chart', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Error Trends')).toBeInTheDocument()
    })
  })

  it('renders language distribution chart', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(screen.getByText('Language Distribution')).toBeInTheDocument()
    })
  })

  it('handles refresh button click', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockResolvedValue(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(
      () => {
        expect(screen.getByText('42')).toBeInTheDocument()
      },
      { timeout: 3000 }
    )

    const refreshButton = screen.getByText('Refresh')
    fireEvent.click(refreshButton)

    await waitFor(
      () => {
        expect(statisticsApi.getDashboardStats).toHaveBeenCalledTimes(2)
      },
      { timeout: 3000 }
    )
  })

  it('displays error message when API call fails', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockRejectedValue(
      new Error('API Error')
    )

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(() => {
      expect(
        screen.getByText(/Failed to load dashboard data/i)
      ).toBeInTheDocument()
    })
  })

  it('allows retry after error', async () => {
    vi.mocked(statisticsApi.getDashboardStats)
      .mockRejectedValueOnce(new Error('API Error'))
      .mockResolvedValueOnce(mockStats)

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    await waitFor(
      () => {
        expect(
          screen.getByText(/Failed to load dashboard data/i)
        ).toBeInTheDocument()
      },
      { timeout: 3000 }
    )

    const retryButton = screen.getByText('Retry')
    fireEvent.click(retryButton)

    await waitFor(
      () => {
        expect(screen.getByText('42')).toBeInTheDocument()
      },
      { timeout: 3000 }
    )
  })

  it('shows loading state initially', () => {
    vi.mocked(statisticsApi.getDashboardStats).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    // Check for multiple loading indicators
    const loadingTexts = screen.getAllByText('...')
    expect(loadingTexts.length).toBeGreaterThan(0)
  })

  it('disables refresh button while loading', async () => {
    vi.mocked(statisticsApi.getDashboardStats).mockImplementation(
      () => new Promise(() => {}) // Never resolves
    )

    render(
      <BrowserRouter>
        <Dashboard />
      </BrowserRouter>
    )

    const refreshButton = screen.getByText('Refresh')
    expect(refreshButton).toBeDisabled()
  })
})
