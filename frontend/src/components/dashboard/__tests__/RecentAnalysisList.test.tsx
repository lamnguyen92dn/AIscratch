import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { RecentAnalysisList } from '../RecentAnalysisList'

const mockNavigate = vi.fn()

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate
  }
})

describe('RecentAnalysisList', () => {
  beforeEach(() => {
    mockNavigate.mockClear()
  })

  const mockAnalyses = [
    {
      id: 'analysis-1',
      project_name: 'Test Project 1',
      timestamp: new Date(Date.now() - 3600000).toISOString(), // 1 hour ago
      duration: 45,
      total_errors: 10,
      critical: 2,
      high: 3,
      status: 'completed' as const
    },
    {
      id: 'analysis-2',
      project_name: 'Test Project 2',
      timestamp: new Date(Date.now() - 86400000).toISOString(), // 1 day ago
      duration: 30,
      total_errors: 5,
      critical: 0,
      high: 1,
      status: 'completed' as const
    }
  ]

  it('renders loading state', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={[]} isLoading={true} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Recent Analysis')).toBeInTheDocument()
    // Check for spinner
    const spinner = document.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })

  it('renders empty state when no analyses', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={[]} isLoading={false} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Recent Analysis')).toBeInTheDocument()
    expect(
      screen.getByText(/No recent analyses found/i)
    ).toBeInTheDocument()
  })

  it('renders list of analyses', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={mockAnalyses} isLoading={false} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Test Project 1')).toBeInTheDocument()
    expect(screen.getByText('Test Project 2')).toBeInTheDocument()
    expect(screen.getByText('10 errors')).toBeInTheDocument()
    expect(screen.getByText('5 errors')).toBeInTheDocument()
  })

  it('displays critical and high error counts', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={mockAnalyses} isLoading={false} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('2 critical')).toBeInTheDocument()
    expect(screen.getByText('3 high')).toBeInTheDocument()
  })

  it('displays duration for each analysis', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={mockAnalyses} isLoading={false} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('45s')).toBeInTheDocument()
    expect(screen.getByText('30s')).toBeInTheDocument()
  })

  it('navigates to analysis report when clicked', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={mockAnalyses} isLoading={false} />
      </BrowserRouter>
    )
    
    const firstAnalysis = screen.getByText('Test Project 1').closest('div')
    if (firstAnalysis) {
      fireEvent.click(firstAnalysis)
      expect(mockNavigate).toHaveBeenCalledWith('/analysis/analysis-1')
    }
  })

  it('displays failed status correctly', () => {
    const failedAnalysis = [
      {
        ...mockAnalyses[0],
        status: 'failed' as const
      }
    ]
    
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={failedAnalysis} isLoading={false} />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Failed')).toBeInTheDocument()
  })

  it('formats relative time correctly', () => {
    render(
      <BrowserRouter>
        <RecentAnalysisList analyses={mockAnalyses} isLoading={false} />
      </BrowserRouter>
    )
    
    // Should show "1 hours ago" or similar
    expect(screen.getByText(/hours ago/i)).toBeInTheDocument()
    expect(screen.getByText(/days ago/i)).toBeInTheDocument()
  })
})
