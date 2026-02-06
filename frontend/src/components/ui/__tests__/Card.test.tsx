import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { Card, CardHeader, CardContent, CardFooter } from '../Card'

describe('Card', () => {
  it('renders children', () => {
    render(<Card>Card content</Card>)
    expect(screen.getByText('Card content')).toBeInTheDocument()
  })
  
  it('applies default padding', () => {
    const { container } = render(<Card>Content</Card>)
    const card = container.firstChild as HTMLElement
    expect(card).toHaveClass('p-6')
  })
  
  it('applies different padding sizes', () => {
    const { container, rerender } = render(<Card padding="none">Content</Card>)
    let card = container.firstChild as HTMLElement
    expect(card).not.toHaveClass('p-3', 'p-6', 'p-8')
    
    rerender(<Card padding="sm">Content</Card>)
    card = container.firstChild as HTMLElement
    expect(card).toHaveClass('p-3')
    
    rerender(<Card padding="lg">Content</Card>)
    card = container.firstChild as HTMLElement
    expect(card).toHaveClass('p-8')
  })
  
  it('applies different shadow sizes', () => {
    const { container, rerender } = render(<Card shadow="none">Content</Card>)
    let card = container.firstChild as HTMLElement
    expect(card).not.toHaveClass('shadow-sm', 'shadow-md', 'shadow-lg')
    
    rerender(<Card shadow="md">Content</Card>)
    card = container.firstChild as HTMLElement
    expect(card).toHaveClass('shadow-md')
    
    rerender(<Card shadow="lg">Content</Card>)
    card = container.firstChild as HTMLElement
    expect(card).toHaveClass('shadow-lg')
  })
  
  it('applies custom className', () => {
    const { container } = render(<Card className="custom-class">Content</Card>)
    expect(container.firstChild).toHaveClass('custom-class')
  })
})

describe('CardHeader', () => {
  it('renders children', () => {
    render(<CardHeader>Header content</CardHeader>)
    expect(screen.getByText('Header content')).toBeInTheDocument()
  })
  
  it('applies margin bottom', () => {
    const { container } = render(<CardHeader>Header</CardHeader>)
    expect(container.firstChild).toHaveClass('mb-4')
  })
})

describe('CardContent', () => {
  it('renders children', () => {
    render(<CardContent>Content</CardContent>)
    expect(screen.getByText('Content')).toBeInTheDocument()
  })
})

describe('CardFooter', () => {
  it('renders children', () => {
    render(<CardFooter>Footer content</CardFooter>)
    expect(screen.getByText('Footer content')).toBeInTheDocument()
  })
  
  it('applies border top', () => {
    const { container } = render(<CardFooter>Footer</CardFooter>)
    expect(container.firstChild).toHaveClass('border-t')
  })
})

describe('Card composition', () => {
  it('renders complete card with all sections', () => {
    render(
      <Card>
        <CardHeader>Header</CardHeader>
        <CardContent>Content</CardContent>
        <CardFooter>Footer</CardFooter>
      </Card>
    )
    
    expect(screen.getByText('Header')).toBeInTheDocument()
    expect(screen.getByText('Content')).toBeInTheDocument()
    expect(screen.getByText('Footer')).toBeInTheDocument()
  })
})
