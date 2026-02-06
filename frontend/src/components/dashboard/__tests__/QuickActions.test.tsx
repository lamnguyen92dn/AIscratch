import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { QuickActions } from '../QuickActions'

const mockNavigate = vi.fn()

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate
  }
})

describe('QuickActions', () => {
  beforeEach(() => {
    mockNavigate.mockClear()
  })

  it('renders all action buttons', () => {
    render(
      <BrowserRouter>
        <QuickActions />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Upload Project')).toBeInTheDocument()
    expect(screen.getByText('Browse Projects')).toBeInTheDocument()
    expect(screen.getByText('Settings')).toBeInTheDocument()
  })

  it('navigates to projects page when Upload Project is clicked', () => {
    render(
      <BrowserRouter>
        <QuickActions />
      </BrowserRouter>
    )
    
    const uploadButton = screen.getByText('Upload Project')
    fireEvent.click(uploadButton)
    
    expect(mockNavigate).toHaveBeenCalledWith('/projects')
  })

  it('navigates to projects page when Browse Projects is clicked', () => {
    render(
      <BrowserRouter>
        <QuickActions />
      </BrowserRouter>
    )
    
    const browseButton = screen.getByText('Browse Projects')
    fireEvent.click(browseButton)
    
    expect(mockNavigate).toHaveBeenCalledWith('/projects')
  })

  it('navigates to settings page when Settings is clicked', () => {
    render(
      <BrowserRouter>
        <QuickActions />
      </BrowserRouter>
    )
    
    const settingsButton = screen.getByText('Settings')
    fireEvent.click(settingsButton)
    
    expect(mockNavigate).toHaveBeenCalledWith('/settings')
  })

  it('renders Quick Actions title', () => {
    render(
      <BrowserRouter>
        <QuickActions />
      </BrowserRouter>
    )
    
    expect(screen.getByText('Quick Actions')).toBeInTheDocument()
  })
})
