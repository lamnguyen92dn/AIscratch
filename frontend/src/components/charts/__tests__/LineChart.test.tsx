import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { LineChart } from '../LineChart'

describe('LineChart', () => {
  const mockData = [
    { epoch: 1, train_loss: 0.5, val_loss: 0.6 },
    { epoch: 2, train_loss: 0.4, val_loss: 0.5 },
    { epoch: 3, train_loss: 0.3, val_loss: 0.4 },
    { epoch: 4, train_loss: 0.2, val_loss: 0.3 },
  ]

  const mockLines = [
    { key: 'train_loss', label: 'Train Loss', color: '#3b82f6' },
    { key: 'val_loss', label: 'Val Loss', color: '#ef4444' },
  ]

  it('renders chart with data', () => {
    render(<LineChart data={mockData} lines={mockLines} xAxis="epoch" />)

    // Check if SVG is rendered
    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()
  })

  it('renders legend with line labels', () => {
    render(<LineChart data={mockData} lines={mockLines} xAxis="epoch" />)

    expect(screen.getByText('Train Loss')).toBeInTheDocument()
    expect(screen.getByText('Val Loss')).toBeInTheDocument()
  })

  it('renders grid lines when showGrid is true', () => {
    render(
      <LineChart
        data={mockData}
        lines={mockLines}
        xAxis="epoch"
        showGrid={true}
      />
    )

    const svg = document.querySelector('svg')
    const gridLines = svg?.querySelectorAll('line[stroke="#e5e7eb"]')
    expect(gridLines!.length).toBeGreaterThan(0)
  })

  it('does not render grid lines when showGrid is false', () => {
    render(
      <LineChart
        data={mockData}
        lines={mockLines}
        xAxis="epoch"
        showGrid={false}
      />
    )

    const svg = document.querySelector('svg')
    const gridLines = svg?.querySelectorAll('line[stroke="#e5e7eb"]')
    expect(gridLines!.length).toBe(0)
  })

  it('renders data points for each line', () => {
    render(<LineChart data={mockData} lines={mockLines} xAxis="epoch" />)

    const svg = document.querySelector('svg')
    const circles = svg?.querySelectorAll('circle')
    // Should have 4 points per line (2 lines * 4 data points = 8 circles)
    expect(circles!.length).toBe(8)
  })

  it('shows tooltip on hover when showTooltip is true', () => {
    render(
      <LineChart
        data={mockData}
        lines={mockLines}
        xAxis="epoch"
        showTooltip={true}
      />
    )

    const svg = document.querySelector('svg')
    const firstCircle = svg?.querySelector('circle')

    // Hover over first data point
    fireEvent.mouseEnter(firstCircle!)

    // Tooltip should appear
    const tooltip = document.querySelector('.bg-gray-900')
    expect(tooltip).toBeInTheDocument()
  })

  it('hides tooltip when mouse leaves', () => {
    const { container } = render(
      <LineChart
        data={mockData}
        lines={mockLines}
        xAxis="epoch"
        showTooltip={true}
      />
    )

    const svg = container.querySelector('svg')
    const firstCircle = svg?.querySelector('circle')

    // Hover over first data point
    fireEvent.mouseEnter(firstCircle!)

    // Tooltip should appear
    let tooltip = container.querySelector('.bg-gray-900')
    expect(tooltip).toBeInTheDocument()

    // Mouse leave
    fireEvent.mouseLeave(svg!)

    // Tooltip should disappear
    tooltip = container.querySelector('.bg-gray-900')
    expect(tooltip).not.toBeInTheDocument()
  })

  it('handles empty data gracefully', () => {
    render(<LineChart data={[]} lines={mockLines} xAxis="epoch" />)

    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()

    // Should not have any data points
    const circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(0)
  })

  it('applies custom height', () => {
    render(
      <LineChart
        data={mockData}
        lines={mockLines}
        xAxis="epoch"
        height={400}
      />
    )

    const svg = document.querySelector('svg')
    expect(svg?.getAttribute('height')).toBe('400')
  })

  it('updates when data changes', () => {
    const { rerender } = render(
      <LineChart data={mockData} lines={mockLines} xAxis="epoch" />
    )

    const svg = document.querySelector('svg')
    let circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(8)

    // Update with more data
    const newData = [
      ...mockData,
      { epoch: 5, train_loss: 0.1, val_loss: 0.2 },
    ]

    rerender(<LineChart data={newData} lines={mockLines} xAxis="epoch" />)

    circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(10) // 2 lines * 5 data points
  })
})
