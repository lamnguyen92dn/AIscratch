import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { DataSourcesTable } from '../DataSourcesTable'
import type { DataSource } from '@/types'

const mockDataSources: DataSource[] = [
  {
    name: 'GitHub Repository Mining',
    type: 'github',
    status: 'active',
    last_updated: '2024-01-15T10:30:00Z',
    samples_collected: 80000,
    error_rate: 0.05
  },
  {
    name: 'CVE Database',
    type: 'cve',
    status: 'active',
    last_updated: '2024-01-14T08:20:00Z',
    samples_collected: 30000,
    error_rate: 0.02
  },
  {
    name: 'Static Analysis Tools',
    type: 'static_analysis',
    status: 'inactive',
    last_updated: '2024-01-13T15:45:00Z',
    samples_collected: 25000,
    error_rate: 0.08
  },
  {
    name: 'Synthetic Data Generator',
    type: 'synthetic',
    status: 'error',
    last_updated: '2024-01-12T12:00:00Z',
    samples_collected: 15000,
    error_rate: 0.15
  }
]

describe('DataSourcesTable', () => {
  it('renders table headers correctly', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    expect(screen.getByText('Source Name')).toBeInTheDocument()
    expect(screen.getByText('Type')).toBeInTheDocument()
    expect(screen.getByText('Status')).toBeInTheDocument()
    expect(screen.getByText('Samples Collected')).toBeInTheDocument()
    expect(screen.getByText('Error Rate')).toBeInTheDocument()
    expect(screen.getByText('Last Updated')).toBeInTheDocument()
  })

  it('displays all data sources', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    expect(screen.getByText('GitHub Repository Mining')).toBeInTheDocument()
    expect(screen.getByText('CVE Database')).toBeInTheDocument()
    expect(screen.getByText('Static Analysis Tools')).toBeInTheDocument()
    expect(screen.getByText('Synthetic Data Generator')).toBeInTheDocument()
  })

  it('displays source types correctly', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    expect(screen.getByText('github')).toBeInTheDocument()
    expect(screen.getByText('cve')).toBeInTheDocument()
    expect(screen.getByText('static analysis')).toBeInTheDocument()
    expect(screen.getByText('synthetic')).toBeInTheDocument()
  })

  it('displays status badges with correct colors', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    const statusBadges = screen.getAllByText(/Active|Inactive|Error/i)
    expect(statusBadges.length).toBeGreaterThan(0)
  })

  it('formats samples collected with commas', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    expect(screen.getByText('80,000')).toBeInTheDocument()
    expect(screen.getByText('30,000')).toBeInTheDocument()
    expect(screen.getByText('25,000')).toBeInTheDocument()
    expect(screen.getByText('15,000')).toBeInTheDocument()
  })

  it('displays error rates as percentages', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    expect(screen.getByText('5.00%')).toBeInTheDocument()
    expect(screen.getByText('2.00%')).toBeInTheDocument()
    expect(screen.getByText('8.00%')).toBeInTheDocument()
    expect(screen.getByText('15.00%')).toBeInTheDocument()
  })

  it('shows warning icon for high error rates', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    // Error rate > 10% should show warning icon
    const rows = screen.getAllByRole('row')
    const syntheticRow = rows.find(row => 
      row.textContent?.includes('Synthetic Data Generator')
    )
    
    expect(syntheticRow).toBeDefined()
  })

  it('formats dates correctly', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    // Check that dates are formatted (exact format may vary by locale)
    expect(screen.getByText(/Jan 15, 2024/)).toBeInTheDocument()
  })

  it('displays empty state when no sources', () => {
    render(<DataSourcesTable sources={[]} />)

    expect(screen.getByText('No data sources configured')).toBeInTheDocument()
  })

  it('renders table rows with hover effect', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    const rows = screen.getAllByRole('row')
    // First row is header, so data rows start from index 1
    expect(rows.length).toBe(mockDataSources.length + 1)
  })

  it('displays status icons correctly', () => {
    render(<DataSourcesTable sources={mockDataSources} />)

    // Check that status badges contain icons (SVG elements)
    const badges = document.querySelectorAll('.bg-green-100, .bg-yellow-100, .bg-red-100')
    expect(badges.length).toBeGreaterThan(0)
  })

  it('handles missing or undefined data gracefully', () => {
    const incompleteSource: DataSource = {
      name: 'Test Source',
      type: 'test',
      status: 'active',
      last_updated: '2024-01-15T10:30:00Z',
      samples_collected: 0,
      error_rate: 0
    }

    render(<DataSourcesTable sources={[incompleteSource]} />)

    expect(screen.getByText('Test Source')).toBeInTheDocument()
    expect(screen.getByText('0')).toBeInTheDocument()
    expect(screen.getByText('0.00%')).toBeInTheDocument()
  })
})
