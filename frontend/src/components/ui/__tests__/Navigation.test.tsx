import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { Navigation, NavigationLink, Breadcrumb } from '../Navigation'

describe('Navigation', () => {
  const mockItems = [
    { label: 'Home', href: '/', active: true },
    { label: 'Projects', href: '/projects' },
    { label: 'Settings', href: '/settings' }
  ]
  
  it('renders navigation items', () => {
    render(<Navigation items={mockItems} />)
    expect(screen.getByText('Home')).toBeInTheDocument()
    expect(screen.getByText('Projects')).toBeInTheDocument()
    expect(screen.getByText('Settings')).toBeInTheDocument()
  })
  
  it('renders horizontal navigation by default', () => {
    const { container } = render(<Navigation items={mockItems} />)
    const nav = container.querySelector('nav')
    expect(nav).toHaveClass('flex', 'items-center', 'space-x-1')
  })
  
  it('renders vertical navigation', () => {
    const { container } = render(<Navigation items={mockItems} orientation="vertical" />)
    const nav = container.querySelector('nav')
    expect(nav).toHaveClass('flex', 'flex-col', 'space-y-1')
  })
  
  it('highlights active item', () => {
    render(<Navigation items={mockItems} />)
    const homeLink = screen.getByText('Home').closest('a')
    expect(homeLink).toHaveClass('bg-blue-50', 'text-blue-700')
  })
})

describe('NavigationLink', () => {
  it('renders as link with href', () => {
    render(<NavigationLink label="Home" href="/" />)
    const link = screen.getByText('Home').closest('a')
    expect(link).toBeInTheDocument()
    expect(link).toHaveAttribute('href', '/')
  })
  
  it('renders as button without href', () => {
    render(<NavigationLink label="Action" />)
    const button = screen.getByText('Action').closest('button')
    expect(button).toBeInTheDocument()
  })
  
  it('handles click events', () => {
    const handleClick = vi.fn()
    render(<NavigationLink label="Click me" onClick={handleClick} />)
    
    fireEvent.click(screen.getByText('Click me'))
    expect(handleClick).toHaveBeenCalledTimes(1)
  })
  
  it('renders with icon', () => {
    const icon = <span data-testid="icon">🏠</span>
    render(<NavigationLink label="Home" icon={icon} />)
    expect(screen.getByTestId('icon')).toBeInTheDocument()
  })
  
  it('renders with badge', () => {
    const badge = <span data-testid="badge">5</span>
    render(<NavigationLink label="Notifications" badge={badge} />)
    expect(screen.getByTestId('badge')).toBeInTheDocument()
  })
  
  it('applies active styles', () => {
    render(<NavigationLink label="Active" active />)
    const link = screen.getByText('Active').closest('button')
    expect(link).toHaveClass('bg-blue-50', 'text-blue-700')
  })
})

describe('Breadcrumb', () => {
  const mockItems = [
    { label: 'Home', href: '/' },
    { label: 'Projects', href: '/projects' },
    { label: 'Current Project' }
  ]
  
  it('renders breadcrumb items', () => {
    render(<Breadcrumb items={mockItems} />)
    expect(screen.getByText('Home')).toBeInTheDocument()
    expect(screen.getByText('Projects')).toBeInTheDocument()
    expect(screen.getByText('Current Project')).toBeInTheDocument()
  })
  
  it('renders separators between items', () => {
    render(<Breadcrumb items={mockItems} />)
    const separators = screen.getAllByText('/')
    expect(separators).toHaveLength(2)
  })
  
  it('renders custom separator', () => {
    render(<Breadcrumb items={mockItems} separator=">" />)
    const separators = screen.getAllByText('>')
    expect(separators).toHaveLength(2)
  })
  
  it('renders clickable links for items with href', () => {
    render(<Breadcrumb items={mockItems} />)
    const homeLink = screen.getByText('Home')
    expect(homeLink.tagName).toBe('A')
    expect(homeLink).toHaveAttribute('href', '/')
  })
  
  it('renders last item as plain text', () => {
    render(<Breadcrumb items={mockItems} />)
    const lastItem = screen.getByText('Current Project')
    expect(lastItem.tagName).toBe('SPAN')
  })
  
  it('handles click events', () => {
    const handleClick = vi.fn()
    const items = [
      { label: 'Home', onClick: handleClick },
      { label: 'Current' }
    ]
    render(<Breadcrumb items={items} />)
    
    fireEvent.click(screen.getByText('Home'))
    expect(handleClick).toHaveBeenCalledTimes(1)
  })
})
