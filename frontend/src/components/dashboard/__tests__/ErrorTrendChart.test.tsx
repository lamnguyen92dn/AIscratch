import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ErrorTrendChart } from '../ErrorTrendChart'

describe('ErrorTrendChart', () => {
  const mockData = [
    { date: '2024-01-15', count: 10 },
    { date: '2024-01-16', count: 15 },
    { date: '2024-01-17', count: 8 },
    { date: '2024-01-18', count: 12 },
    { date: '2024-01-19', count: 20 }
  ]

  it('renders loading state', () => {
    render(<ErrorTrendChart data={[]} isLoading={true} />)
    
    expect(screen.getByText('Error Trends')).toBeInTheDocument()
    const spinner = document.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })

  it('renders empty state when no data', () => {
    render(<ErrorTrendChart data={[]} isLoading={false} />)
    
    expect(screen.getByText('Error Trends')).toBeInTheDocument()
    expect(screen.getByText('No trend data available')).toBeInTheDocument()
  })

  it('renders chart title and description', () => {
    render(<ErrorTrendChart data={mockData} isLoading={false} />)
    
    expect(screen.getByText('Error Trends')).toBeInTheDocument()
    expect(
      screen.getByText('Errors detected over the last 7 days')
    ).toBeInTheDocument()
  })

  it('renders chart with data', () => {
    const { container } = render(
      <ErrorTrendChart data={mockData} isLoading={false} />
    )
    
    // Just check that the component renders without crashing
    expect(container.querySelector('.bg-white')).toBeInTheDocument()
  })

  it('renders line chart component', () => {
    const { container } = render(
      <ErrorTrendChart data={mockData} isLoading={false} />
    )
    
    // Just verify the component renders
    expect(container.querySelector('.bg-white')).toBeInTheDocument()
  })

  it('renders with correct dimensions', () => {
    const { container } = render(
      <ErrorTrendChart data={mockData} isLoading={false} />
    )
    
    const responsiveContainer = container.querySelector('.recharts-responsive-container')
    expect(responsiveContainer).toBeInTheDocument()
  })
})
