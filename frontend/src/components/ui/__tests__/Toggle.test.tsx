import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { Toggle } from '../Toggle'

describe('Toggle', () => {
  it('renders toggle switch', () => {
    render(<Toggle />)
    expect(screen.getByRole('switch')).toBeInTheDocument()
  })
  
  it('renders with label', () => {
    render(<Toggle label="Enable feature" />)
    expect(screen.getByText('Enable feature')).toBeInTheDocument()
  })
  
  it('handles checked state', () => {
    const { rerender } = render(<Toggle checked={false} />)
    expect(screen.getByRole('switch')).toHaveAttribute('aria-checked', 'false')
    
    rerender(<Toggle checked={true} />)
    expect(screen.getByRole('switch')).toHaveAttribute('aria-checked', 'true')
  })
  
  it('calls onChange when clicked', () => {
    const handleChange = vi.fn()
    render(<Toggle checked={false} onChange={handleChange} />)
    
    fireEvent.click(screen.getByRole('switch'))
    expect(handleChange).toHaveBeenCalledWith(true)
  })
  
  it('toggles from checked to unchecked', () => {
    const handleChange = vi.fn()
    render(<Toggle checked={true} onChange={handleChange} />)
    
    fireEvent.click(screen.getByRole('switch'))
    expect(handleChange).toHaveBeenCalledWith(false)
  })
  
  it('can be disabled', () => {
    const handleChange = vi.fn()
    render(<Toggle disabled onChange={handleChange} />)
    
    const toggle = screen.getByRole('switch')
    expect(toggle).toBeDisabled()
    
    fireEvent.click(toggle)
    expect(handleChange).not.toHaveBeenCalled()
  })
  
  it('applies different sizes', () => {
    const { container, rerender } = render(<Toggle size="sm" />)
    let toggle = container.querySelector('.w-8')
    expect(toggle).toBeInTheDocument()
    
    rerender(<Toggle size="md" />)
    toggle = container.querySelector('.w-11')
    expect(toggle).toBeInTheDocument()
    
    rerender(<Toggle size="lg" />)
    toggle = container.querySelector('.w-14')
    expect(toggle).toBeInTheDocument()
  })
  
  it('applies custom className', () => {
    const { container } = render(<Toggle className="custom-class" />)
    expect(container.firstChild).toHaveClass('custom-class')
  })
})
