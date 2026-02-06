import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { Spinner } from '../Spinner'

describe('Spinner', () => {
  it('renders spinner', () => {
    render(<Spinner />)
    expect(screen.getByTestId('spinner')).toBeInTheDocument()
  })
  
  it('renders with label', () => {
    render(<Spinner label="Loading..." />)
    expect(screen.getByText('Loading...')).toBeInTheDocument()
  })
  
  it('applies different sizes', () => {
    const { container, rerender } = render(<Spinner size="sm" />)
    let spinner = container.querySelector('.h-4')
    expect(spinner).toBeInTheDocument()
    
    rerender(<Spinner size="md" />)
    spinner = container.querySelector('.h-8')
    expect(spinner).toBeInTheDocument()
    
    rerender(<Spinner size="lg" />)
    spinner = container.querySelector('.h-12')
    expect(spinner).toBeInTheDocument()
    
    rerender(<Spinner size="xl" />)
    spinner = container.querySelector('.h-16')
    expect(spinner).toBeInTheDocument()
  })
  
  it('applies different colors', () => {
    const { container, rerender } = render(<Spinner color="blue" />)
    let spinner = container.querySelector('.text-blue-600')
    expect(spinner).toBeInTheDocument()
    
    rerender(<Spinner color="white" />)
    spinner = container.querySelector('.text-white')
    expect(spinner).toBeInTheDocument()
    
    rerender(<Spinner color="gray" />)
    spinner = container.querySelector('.text-gray-600')
    expect(spinner).toBeInTheDocument()
  })
  
  it('applies custom className', () => {
    const { container } = render(<Spinner className="custom-class" />)
    expect(container.firstChild).toHaveClass('custom-class')
  })
  
  it('has spinning animation', () => {
    const { container } = render(<Spinner />)
    const spinner = container.querySelector('.animate-spin')
    expect(spinner).toBeInTheDocument()
  })
})
