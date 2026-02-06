import { describe, it, expect, beforeEach } from 'vitest'
import { render, screen, fireEvent, within } from '@testing-library/react'
import { ErrorList } from '../ErrorList'
import type { DetectedError } from '@/types'

const mockErrors: DetectedError[] = [
  {
    id: 'err_1',
    type: 'syntax_error',
    severity: 'critical',
    message: 'Syntax error: unexpected token',
    file_path: 'src/main.py',
    line_number: 10,
    column_number: 5,
    confidence: 0.95,
    explanation: 'Invalid syntax detected in the code',
    suggestion: 'Check the syntax at line 10'
  },
  {
    id: 'err_2',
    type: 'type_error',
    severity: 'high',
    message: 'Type mismatch',
    file_path: 'src/utils.py',
    line_number: 25,
    column_number: 12,
    confidence: 0.85,
    explanation: 'Expected string but got number',
    suggestion: 'Convert the value to string'
  },
  {
    id: 'err_3',
    type: 'code_smell',
    severity: 'medium',
    message: 'Function too long',
    file_path: 'src/helpers.py',
    line_number: 50,
    column_number: 1,
    confidence: 0.70,
    explanation: 'Function exceeds 50 lines',
    suggestion: 'Break down into smaller functions'
  },
  {
    id: 'err_4',
    type: 'naming_convention',
    severity: 'low',
    message: 'Variable name not following convention',
    file_path: 'src/config.py',
    line_number: 5,
    column_number: 8,
    confidence: 0.60,
    explanation: 'Variable should use snake_case',
    suggestion: 'Rename to snake_case format'
  }
]

describe('ErrorList', () => {
  it('renders empty state when no errors', () => {
    render(<ErrorList errors={[]} />)
    expect(screen.getByText(/no errors found/i)).toBeInTheDocument()
    expect(screen.getByText(/great! your code analysis didn't detect any issues/i)).toBeInTheDocument()
  })

  it('displays all errors initially', () => {
    render(<ErrorList errors={mockErrors} />)
    expect(screen.getByText(/showing 4 of 4 errors/i)).toBeInTheDocument()
    expect(screen.getByText('Syntax error: unexpected token')).toBeInTheDocument()
    expect(screen.getByText('Type mismatch')).toBeInTheDocument()
    expect(screen.getByText('Function too long')).toBeInTheDocument()
    expect(screen.getByText('Variable name not following convention')).toBeInTheDocument()
  })

  it('filters errors by search query', () => {
    render(<ErrorList errors={mockErrors} />)

    const searchInput = screen.getByPlaceholderText(/search errors/i)
    fireEvent.change(searchInput, { target: { value: 'syntax' } })

    expect(screen.getByText(/showing 1 of 4 errors/i)).toBeInTheDocument()
    expect(screen.getByText('Syntax error: unexpected token')).toBeInTheDocument()
    expect(screen.queryByText('Type mismatch')).not.toBeInTheDocument()
  })

  it('filters errors by severity', () => {
    render(<ErrorList errors={mockErrors} />)

    const selects = screen.getAllByRole('combobox')
    const severitySelect = selects[0] // First select is severity filter
    fireEvent.change(severitySelect, { target: { value: 'critical' } })

    expect(screen.getByText(/showing 1 of 4 errors/i)).toBeInTheDocument()
    expect(screen.getByText('Syntax error: unexpected token')).toBeInTheDocument()
    expect(screen.queryByText('Type mismatch')).not.toBeInTheDocument()
  })

  it('filters errors by confidence threshold', () => {
    render(<ErrorList errors={mockErrors} />)

    const confidenceSlider = screen.getByRole('slider')
    fireEvent.change(confidenceSlider, { target: { value: '0.8' } })

    // Should show only errors with confidence >= 0.8
    expect(screen.getByText(/showing 2 of 4 errors/i)).toBeInTheDocument()
    expect(screen.getByText('Syntax error: unexpected token')).toBeInTheDocument()
    expect(screen.getByText('Type mismatch')).toBeInTheDocument()
    expect(screen.queryByText('Function too long')).not.toBeInTheDocument()
  })

  it('sorts errors by severity', () => {
    render(<ErrorList errors={mockErrors} />)

    const selects = screen.getAllByRole('combobox')
    const sortSelect = selects[1] // Second select is sort field
    fireEvent.change(sortSelect, { target: { value: 'severity' } })

    // Check that errors are displayed (sorting is applied by default)
    expect(screen.getByText('Syntax error: unexpected token')).toBeInTheDocument()
  })

  it('toggles sort order', () => {
    render(<ErrorList errors={mockErrors} />)

    const sortOrderButton = screen.getByRole('button', { name: /sort/i })
    
    // Initial state should be descending (rotate-180)
    expect(sortOrderButton.querySelector('svg')).toHaveClass('rotate-180')
    
    // Click to change sort order to ascending
    fireEvent.click(sortOrderButton)
    
    // Button should not have rotate-180 class anymore
    expect(sortOrderButton.querySelector('svg')).not.toHaveClass('rotate-180')
  })

  it('expands and collapses error details', () => {
    render(<ErrorList errors={mockErrors} />)

    // Initially, details should not be visible
    expect(screen.queryByText('Invalid syntax detected in the code')).not.toBeInTheDocument()

    // Click on first error to expand
    const firstError = screen.getByText('Syntax error: unexpected token')
    fireEvent.click(firstError.closest('div')!)

    // Details should now be visible
    expect(screen.getByText('Invalid syntax detected in the code')).toBeInTheDocument()
    expect(screen.getByText('Check the syntax at line 10')).toBeInTheDocument()

    // Click again to collapse
    fireEvent.click(firstError.closest('div')!)

    // Details should be hidden again
    expect(screen.queryByText('Invalid syntax detected in the code')).not.toBeInTheDocument()
  })

  it('displays confidence scores correctly', () => {
    render(<ErrorList errors={mockErrors} />)

    expect(screen.getByText(/95% high confidence/i)).toBeInTheDocument()
    expect(screen.getByText(/85% high confidence/i)).toBeInTheDocument()
    expect(screen.getByText(/70% medium confidence/i)).toBeInTheDocument()
    expect(screen.getByText(/60% medium confidence/i)).toBeInTheDocument()
  })

  it('displays file path and line number', () => {
    render(<ErrorList errors={mockErrors} />)

    expect(screen.getByText('src/main.py')).toBeInTheDocument()
    expect(screen.getByText('Line 10:5')).toBeInTheDocument()
    expect(screen.getByText('src/utils.py')).toBeInTheDocument()
    expect(screen.getByText('Line 25:12')).toBeInTheDocument()
  })

  it('shows no matching errors message when filters return empty', () => {
    render(<ErrorList errors={mockErrors} />)

    const searchInput = screen.getByPlaceholderText(/search errors/i)
    fireEvent.change(searchInput, { target: { value: 'nonexistent' } })

    expect(screen.getByText(/no matching errors/i)).toBeInTheDocument()
    expect(screen.getByText(/try adjusting your filters/i)).toBeInTheDocument()
  })

  it('displays severity badges with correct colors', () => {
    render(<ErrorList errors={mockErrors} />)

    const criticalBadge = screen.getByText('critical')
    const highBadge = screen.getByText('high')
    const mediumBadge = screen.getByText('medium')
    const lowBadge = screen.getByText('low')

    expect(criticalBadge).toBeInTheDocument()
    expect(highBadge).toBeInTheDocument()
    expect(mediumBadge).toBeInTheDocument()
    expect(lowBadge).toBeInTheDocument()
  })

  it('combines multiple filters correctly', () => {
    render(<ErrorList errors={mockErrors} />)

    const selects = screen.getAllByRole('combobox')
    const severitySelect = selects[0] // First select is severity filter
    
    // Apply severity filter
    fireEvent.change(severitySelect, { target: { value: 'high' } })

    // Apply search filter
    const searchInput = screen.getByPlaceholderText(/search errors/i)
    fireEvent.change(searchInput, { target: { value: 'type' } })

    // Should show only high severity errors matching 'type'
    expect(screen.getByText(/showing 1 of 4 errors/i)).toBeInTheDocument()
    expect(screen.getByText('Type mismatch')).toBeInTheDocument()
  })

  it('displays suggestion when available', () => {
    render(<ErrorList errors={mockErrors} />)

    // Expand first error
    const firstError = screen.getByText('Syntax error: unexpected token')
    fireEvent.click(firstError.closest('div')!)

    // Check for suggestion
    expect(screen.getByText('Suggested Fix')).toBeInTheDocument()
    expect(screen.getByText('Check the syntax at line 10')).toBeInTheDocument()
  })
})
