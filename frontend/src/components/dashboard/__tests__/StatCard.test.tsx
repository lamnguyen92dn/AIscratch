import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { StatCard } from '../StatCard'

describe('StatCard', () => {
  it('renders title and value correctly', () => {
    render(<StatCard title="Total Projects" value={42} />)
    
    expect(screen.getByText('Total Projects')).toBeInTheDocument()
    expect(screen.getByText('42')).toBeInTheDocument()
  })

  it('renders string values correctly', () => {
    render(<StatCard title="Accuracy" value="95.5%" />)
    
    expect(screen.getByText('Accuracy')).toBeInTheDocument()
    expect(screen.getByText('95.5%')).toBeInTheDocument()
  })

  it('renders icon when provided', () => {
    const icon = <svg data-testid="test-icon" />
    render(<StatCard title="Test" value={10} icon={icon} />)
    
    expect(screen.getByTestId('test-icon')).toBeInTheDocument()
  })

  it('renders positive trend correctly', () => {
    render(
      <StatCard
        title="Errors"
        value={100}
        trend={{ value: 15, isPositive: true }}
      />
    )
    
    expect(screen.getByText(/↑/)).toBeInTheDocument()
    expect(screen.getByText(/15%/)).toBeInTheDocument()
    expect(screen.getByText(/vs last period/)).toBeInTheDocument()
  })

  it('renders negative trend correctly', () => {
    render(
      <StatCard
        title="Errors"
        value={100}
        trend={{ value: -10, isPositive: false }}
      />
    )
    
    expect(screen.getByText(/↓/)).toBeInTheDocument()
    expect(screen.getByText(/10%/)).toBeInTheDocument()
  })

  it('does not render trend when not provided', () => {
    render(<StatCard title="Test" value={10} />)
    
    expect(screen.queryByText(/vs last period/)).not.toBeInTheDocument()
  })

  it('applies custom className', () => {
    const { container } = render(
      <StatCard title="Test" value={10} className="custom-class" />
    )
    
    expect(container.querySelector('.custom-class')).toBeInTheDocument()
  })
})
