import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { BarChart } from '../BarChart'

describe('BarChart', () => {
  const mockData = [
    { type: 'Syntax Error', count: 25 },
    { type: 'Type Error', count: 15 },
    { type: 'Security', count: 10 },
    { type: 'Performance', count: 8 },
  ]

  it('renders chart with data', () => {
    render(<BarChart data={mockData} xKey="type" yKey="count" />)

    // Check if SVG is rendered
    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()
  })

  it('renders bars for each data point', () => {
    render(<BarChart data={mockData} xKey="type" yKey="count" />)

    const svg = document.querySelector('svg')
    const bars = svg?.querySelectorAll('rect')
    expect(bars!.length).toBe(4)
  })

  it('renders labels for each bar', () => {
    render(<BarChart data={mockData} xKey="type" yKey="count" />)

    expect(screen.getByText('Syntax Error')).toBeInTheDocument()
    expect(screen.getByText('Type Error')).toBeInTheDocument()
    expect(screen.getByText('Security')).toBeInTheDocument()
    expect(screen.getByText('Performance')).toBeInTheDocument()
  })

  it('shows values on bars when showValues is true', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" showValues={true} />
    )

    const svg = document.querySelector('svg')
    const valueTexts = Array.from(svg?.querySelectorAll('text.font-medium') || [])
    
    // Check that value labels are rendered
    expect(valueTexts.length).toBe(4)
    expect(valueTexts.some(t => t.textContent === '25')).toBe(true)
    expect(valueTexts.some(t => t.textContent === '15')).toBe(true)
    expect(valueTexts.some(t => t.textContent === '10')).toBe(true)
    expect(valueTexts.some(t => t.textContent === '8')).toBe(true)
  })

  it('hides values when showValues is false', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" showValues={false} />
    )

    const svg = document.querySelector('svg')
    const valueTexts = Array.from(svg?.querySelectorAll('text.font-medium') || [])
    // Should not have any value labels with font-medium class
    expect(valueTexts.length).toBe(0)
  })

  it('renders grid lines when showGrid is true', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" showGrid={true} />
    )

    const svg = document.querySelector('svg')
    const gridLines = svg?.querySelectorAll('line[stroke="#e5e7eb"]')
    expect(gridLines!.length).toBeGreaterThan(0)
  })

  it('does not render grid lines when showGrid is false', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" showGrid={false} />
    )

    const svg = document.querySelector('svg')
    const gridLines = svg?.querySelectorAll('line[stroke="#e5e7eb"]')
    expect(gridLines!.length).toBe(0)
  })

  it('applies custom color to bars', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" color="#10b981" />
    )

    const svg = document.querySelector('svg')
    const firstBar = svg?.querySelector('rect')
    expect(firstBar?.getAttribute('fill')).toBe('#10b981')
  })

  it('changes bar color on hover', () => {
    render(<BarChart data={mockData} xKey="type" yKey="count" />)

    const svg = document.querySelector('svg')
    const firstBar = svg?.querySelector('rect')

    // Hover over first bar
    fireEvent.mouseEnter(firstBar!)

    // Color should change to darker blue
    expect(firstBar?.getAttribute('fill')).toBe('#2563eb')
  })

  it('handles empty data gracefully', () => {
    render(<BarChart data={[]} xKey="type" yKey="count" />)

    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()

    // Should not have any bars
    const bars = svg?.querySelectorAll('rect')
    expect(bars!.length).toBe(0)
  })

  it('applies custom height', () => {
    render(
      <BarChart data={mockData} xKey="type" yKey="count" height={400} />
    )

    const svg = document.querySelector('svg')
    expect(svg?.getAttribute('height')).toBe('400')
  })

  it('renders horizontal bars when horizontal is true', () => {
    render(
      <BarChart
        data={mockData}
        xKey="type"
        yKey="count"
        horizontal={true}
      />
    )

    const svg = document.querySelector('svg')
    const bars = svg?.querySelectorAll('rect')
    expect(bars!.length).toBe(4)

    // In horizontal mode, bars should have different dimensions
    const firstBar = bars![0]
    const width = parseFloat(firstBar.getAttribute('width') || '0')
    const height = parseFloat(firstBar.getAttribute('height') || '0')

    // Width should be proportional to value, height should be fixed
    expect(width).toBeGreaterThan(0)
    expect(height).toBeGreaterThan(0)
  })

  it('updates when data changes', () => {
    const { rerender } = render(
      <BarChart data={mockData} xKey="type" yKey="count" />
    )

    const svg = document.querySelector('svg')
    let bars = svg?.querySelectorAll('rect')
    expect(bars!.length).toBe(4)

    // Update with more data
    const newData = [...mockData, { type: 'Code Smell', count: 12 }]

    rerender(<BarChart data={newData} xKey="type" yKey="count" />)

    bars = svg?.querySelectorAll('rect')
    expect(bars!.length).toBe(5)
  })
})
