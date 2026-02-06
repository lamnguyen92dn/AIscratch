import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { BrowserRouter } from 'react-router-dom'
import { ProjectManagement } from '../ProjectManagement'
import * as projectsApi from '@/api/projects'
import type { Project, PaginatedResponse } from '@/types'

// Mock the API
vi.mock('@/api/projects')

// Helper to create mock projects
const createMockProject = (overrides?: Partial<Project>): Project => ({
  id: `proj_${Math.random().toString(36).substr(2, 9)}`,
  name: `Test Project ${Math.random().toString(36).substr(2, 5)}`,
  language: 'python',
  status: 'completed',
  size_mb: Math.random() * 100,
  files_count: Math.floor(Math.random() * 100) + 1,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
  ...overrides,
})

// Helper to render component with router
const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('ProjectManagement - Property 22: Filter and Search Functionality', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  /**
   * Feature: ai-code-analyzer, Property 22: Filter and Search Functionality
   * 
   * For any error list in the UI, users should be able to filter by various 
   * criteria and search for specific error types or locations
   * 
   * Validates: Requirements 10.4
   */

  it('should filter projects by search query (client-side)', async () => {
    // Arrange: Create projects with different names
    const projects: Project[] = [
      createMockProject({ name: 'Authentication Service', language: 'python' }),
      createMockProject({ name: 'Payment Gateway', language: 'javascript' }),
      createMockProject({ name: 'User Dashboard', language: 'typescript' }),
      createMockProject({ name: 'Auth API', language: 'python' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    // Wait for projects to load
    await waitFor(() => {
      expect(screen.getByText('Authentication Service')).toBeInTheDocument()
    })

    // Property: Search should filter projects by name (case-insensitive)
    const searchInput = screen.getByPlaceholderText('Search projects...')
    await userEvent.type(searchInput, 'auth')

    // Assert: Only projects with "auth" in name should be visible
    await waitFor(() => {
      expect(screen.getByText('Authentication Service')).toBeInTheDocument()
      expect(screen.getByText('Auth API')).toBeInTheDocument()
      expect(screen.queryByText('Payment Gateway')).not.toBeInTheDocument()
      expect(screen.queryByText('User Dashboard')).not.toBeInTheDocument()
    })
  })

  it('should filter projects by language', async () => {
    // Arrange: Create projects with different languages
    const projects: Project[] = [
      createMockProject({ name: 'Python Project 1', language: 'python' }),
      createMockProject({ name: 'Python Project 2', language: 'python' }),
      createMockProject({ name: 'JS Project', language: 'javascript' }),
      createMockProject({ name: 'TS Project', language: 'typescript' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Python Project 1')).toBeInTheDocument()
    })

    // Property: Language filter should trigger API call with language parameter
    const languageSelect = screen.getAllByRole('combobox')[0] // First select is language
    await userEvent.selectOptions(languageSelect, 'python')

    // Assert: API should be called with language filter
    await waitFor(() => {
      expect(projectsApi.getProjects).toHaveBeenCalledWith(
        expect.objectContaining({
          language: 'python',
          skip: 0,
        })
      )
    })
  })

  it('should filter projects by status', async () => {
    // Arrange: Create projects with different statuses
    const projects: Project[] = [
      createMockProject({ name: 'Completed 1', status: 'completed' }),
      createMockProject({ name: 'Completed 2', status: 'completed' }),
      createMockProject({ name: 'Analyzing', status: 'analyzing' }),
      createMockProject({ name: 'Failed', status: 'failed' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Completed 1')).toBeInTheDocument()
    })

    // Property: Status filter should trigger API call with status parameter
    const statusSelect = screen.getAllByRole('combobox')[1] // Second select is status
    await userEvent.selectOptions(statusSelect, 'completed')

    // Assert: API should be called with status filter
    await waitFor(() => {
      expect(projectsApi.getProjects).toHaveBeenCalledWith(
        expect.objectContaining({
          status: 'completed',
          skip: 0,
        })
      )
    })
  })

  it('should combine search and filters', async () => {
    // Arrange: Create diverse projects
    const allProjects: Project[] = [
      createMockProject({ 
        name: 'Python Auth Service', 
        language: 'python', 
        status: 'completed' 
      }),
      createMockProject({ 
        name: 'Python Payment API', 
        language: 'python', 
        status: 'analyzing' 
      }),
      createMockProject({ 
        name: 'JS Auth Service', 
        language: 'javascript', 
        status: 'completed' 
      }),
    ]

    // Initial response with all projects
    const initialResponse: PaginatedResponse<Project> = {
      data: allProjects,
      pagination: {
        total: allProjects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    // Response after applying language filter (server-side)
    const pythonProjects = allProjects.filter(p => p.language === 'python')
    const filteredResponse: PaginatedResponse<Project> = {
      data: pythonProjects,
      pagination: {
        total: pythonProjects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects)
      .mockResolvedValueOnce(initialResponse)
      .mockResolvedValueOnce(filteredResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Python Auth Service')).toBeInTheDocument()
    })

    // Property: Multiple filters should work together
    // Apply language filter (server-side)
    const languageSelect = screen.getAllByRole('combobox')[0]
    await userEvent.selectOptions(languageSelect, 'python')

    // Wait for API call with language filter
    await waitFor(() => {
      expect(projectsApi.getProjects).toHaveBeenCalledWith(
        expect.objectContaining({
          language: 'python',
          skip: 0,
        })
      )
    })

    // Wait for filtered projects to load
    await waitFor(() => {
      expect(screen.getByText('Python Auth Service')).toBeInTheDocument()
      expect(screen.getByText('Python Payment API')).toBeInTheDocument()
    })

    // Apply search (client-side on already filtered results)
    const searchInput = screen.getByPlaceholderText('Search projects...')
    await userEvent.type(searchInput, 'auth')

    // Assert: Only Python projects with "auth" in name should be visible
    await waitFor(() => {
      expect(screen.getByText('Python Auth Service')).toBeInTheDocument()
      expect(screen.queryByText('Python Payment API')).not.toBeInTheDocument()
      expect(screen.queryByText('JS Auth Service')).not.toBeInTheDocument()
    })
  })

  it('should display active filters and allow clearing them', async () => {
    // Arrange
    const projects: Project[] = [
      createMockProject({ name: 'Test Project', language: 'python' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Test Project')).toBeInTheDocument()
    })

    // Apply filters
    const searchInput = screen.getByPlaceholderText('Search projects...')
    await userEvent.type(searchInput, 'test')

    const languageSelect = screen.getAllByRole('combobox')[0]
    await userEvent.selectOptions(languageSelect, 'python')

    // Property: Active filters should be displayed
    await waitFor(() => {
      expect(screen.getByText(/Search: test/i)).toBeInTheDocument()
      expect(screen.getByText(/Language: python/i)).toBeInTheDocument()
    })

    // Property: Clear all button should reset all filters
    const clearButton = screen.getByText('Clear all')
    await userEvent.click(clearButton)

    await waitFor(() => {
      expect(screen.queryByText(/Search: test/i)).not.toBeInTheDocument()
      expect(screen.queryByText(/Language: python/i)).not.toBeInTheDocument()
    })

    // Verify search input is cleared
    expect(searchInput).toHaveValue('')
  })

  it('should reset pagination when filters change', async () => {
    // Arrange
    const projects: Project[] = Array.from({ length: 15 }, (_, i) =>
      createMockProject({ name: `Project ${i}`, language: 'python' })
    )

    const mockResponse: PaginatedResponse<Project> = {
      data: projects.slice(0, 12),
      pagination: {
        total: 15,
        skip: 0,
        limit: 12,
        has_more: true,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Project 0')).toBeInTheDocument()
    })

    // Go to next page
    const nextButton = screen.getByText('Next')
    await userEvent.click(nextButton)

    // Property: Changing filter should reset skip to 0
    const languageSelect = screen.getAllByRole('combobox')[0]
    await userEvent.selectOptions(languageSelect, 'javascript')

    await waitFor(() => {
      expect(projectsApi.getProjects).toHaveBeenCalledWith(
        expect.objectContaining({
          skip: 0, // Should reset to 0
          language: 'javascript',
        })
      )
    })
  })

  it('should handle empty search results gracefully', async () => {
    // Arrange
    const projects: Project[] = [
      createMockProject({ name: 'Python Project', language: 'python' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Python Project')).toBeInTheDocument()
    })

    // Property: Search with no matches should show empty state
    const searchInput = screen.getByPlaceholderText('Search projects...')
    await userEvent.type(searchInput, 'nonexistent')

    await waitFor(() => {
      expect(screen.queryByText('Python Project')).not.toBeInTheDocument()
      expect(screen.getByText('No projects')).toBeInTheDocument()
    })
  })

  it('should preserve search query when changing other filters', async () => {
    // Arrange
    const projects: Project[] = [
      createMockProject({ name: 'Auth Service', language: 'python' }),
    ]

    const mockResponse: PaginatedResponse<Project> = {
      data: projects,
      pagination: {
        total: projects.length,
        skip: 0,
        limit: 12,
        has_more: false,
      },
    }

    vi.mocked(projectsApi.getProjects).mockResolvedValue(mockResponse)

    // Act: Render component
    renderWithRouter(<ProjectManagement />)

    await waitFor(() => {
      expect(screen.getByText('Auth Service')).toBeInTheDocument()
    })

    // Apply search
    const searchInput = screen.getByPlaceholderText('Search projects...')
    await userEvent.type(searchInput, 'auth')

    // Property: Search value should be preserved when changing language filter
    const languageSelect = screen.getAllByRole('combobox')[0]
    await userEvent.selectOptions(languageSelect, 'python')

    // Assert: Search input should still have the value
    expect(searchInput).toHaveValue('auth')
  })
})
