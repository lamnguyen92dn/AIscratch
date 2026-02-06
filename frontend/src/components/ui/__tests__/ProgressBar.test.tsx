import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { ProgressBar } from '../ProgressBar'

describe('ProgressBar', () => {
  it('renders with progress value', () => {
    render(<ProgressBar progress={50} />)
    expect(screen.getByText('50%')).toBeInTheDocument()
  })
  
  it('renders with label', () => {
    render(<ProgressBar progress={75} label="Loading" />)
    expect(screen.getByText('Loading')).toBeInTheDocument()
  })
  
  it('hides percentage when showPercentage is false', () => {
    render(<ProgressBar progress={50} showPercentage={false} />)
    expect(screen.queryByText('50%')).not.toBeInTheDocument()
  })
  
  it('clamps progress to 0-100 range', () => {
    const { rerender } = render(<ProgressBar progress={-10} />)
    expect(screen.getByText('0%')).toBeInTheDocument()
    
    rerender(<ProgressBar progress={150} />)
    expect(screen.getByText('100%')).toBeInTheDocument()
  })
  
  it('applies different sizes', () => {
    const { container, rerender } = render(<ProgressBar progress={50} size="sm" />)
    let progressBar = container.querySelector('.h-1')
    expect(progressBar).toBeInTheDocument()
    
    rerender(<ProgressBar progress={50} size="md" />)
    progressBar = container.querySelector('.h-2')
    expect(progressBar).toBeInTheDocument()
    
    rerender(<ProgressBar progress={50} size="lg" />)
    progressBar = container.querySelector('.h-3')
    expect(progressBar).toBeInTheDocument()
  })
  
  it('applies different colors', () => {
    const { container, rerender } = render(<ProgressBar progress={50} color="blue" />)
    let progressBar = container.querySelector('.bg-blue-600')
    expect(progressBar).toBeInTheDocument()
    
    rerender(<ProgressBar progress={50} color="green" />)
    progressBar = container.querySelector('.bg-green-600')
    expect(progressBar).toBeInTheDocument()
    
    rerender(<ProgressBar progress={50} color="red" />)
    progressBar = container.querySelector('.bg-red-600')
    expect(progressBar).toBeInTheDocument()
  })
  
  it('has correct ARIA attributes', () => {
    render(<ProgressBar progress={60} />)
    const progressBar = screen.getByRole('progressbar')
    expect(progressBar).toHaveAttribute('aria-valuenow', '60')
    expect(progressBar).toHaveAttribute('aria-valuemin', '0')
    expect(progressBar).toHaveAttribute('aria-valuemax', '100')
  })
  
  it('applies animated class when animated is true', () => {
    const { container } = render(<ProgressBar progress={50} animated />)
    const progressBar = container.querySelector('.animate-pulse')
    expect(progressBar).toBeInTheDocument()
  })
})
