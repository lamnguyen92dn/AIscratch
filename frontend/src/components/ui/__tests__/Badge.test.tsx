import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { Badge } from '../Badge'

describe('Badge', () => {
  it('renders children', () => {
    render(<Badge>Badge text</Badge>)
    expect(screen.getByText('Badge text')).toBeInTheDocument()
  })
  
  it('applies info severity by default', () => {
    const { container } = render(<Badge>Info</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-blue-100', 'text-blue-800')
  })
  
  it('applies critical severity', () => {
    const { container } = render(<Badge severity="critical">Critical</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-red-100', 'text-red-800')
  })
  
  it('applies high severity', () => {
    const { container } = render(<Badge severity="high">High</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-orange-100', 'text-orange-800')
  })
  
  it('applies medium severity', () => {
    const { container } = render(<Badge severity="medium">Medium</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-yellow-100', 'text-yellow-800')
  })
  
  it('applies low severity', () => {
    const { container } = render(<Badge severity="low">Low</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-blue-100', 'text-blue-800')
  })
  
  it('applies success severity', () => {
    const { container } = render(<Badge severity="success">Success</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('bg-green-100', 'text-green-800')
  })
  
  it('applies outline variant', () => {
    const { container } = render(<Badge variant="outline" severity="critical">Outline</Badge>)
    const badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('border', 'border-red-500', 'text-red-700')
  })
  
  it('applies different sizes', () => {
    const { container, rerender } = render(<Badge size="sm">Small</Badge>)
    let badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('px-2', 'py-0.5', 'text-xs')
    
    rerender(<Badge size="md">Medium</Badge>)
    badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('px-2.5', 'py-1', 'text-sm')
    
    rerender(<Badge size="lg">Large</Badge>)
    badge = container.firstChild as HTMLElement
    expect(badge).toHaveClass('px-3', 'py-1.5', 'text-base')
  })
  
  it('applies custom className', () => {
    const { container } = render(<Badge className="custom-class">Custom</Badge>)
    expect(container.firstChild).toHaveClass('custom-class')
  })
})
