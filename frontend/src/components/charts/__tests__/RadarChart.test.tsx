import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { RadarChart } from '../RadarChart'

describe('RadarChart', () => {
  const mockData = [
    {
      model_id: 'model_1',
      version: '1.0.0',
      accuracy: 0.95,
      precision: 0.92,
      recall: 0.88,
      f1_score: 0.90,
    },
    {
      model_id: 'model_2',
      version: '2.0.0',
      accuracy: 0.97,
      precision: 0.94,
      recall: 0.91,
      f1_score: 0.92,
    },
  ]

  const mockMetrics = ['accuracy', 'precision', 'recall', 'f1_score']

  it('renders chart with data', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    // Check if SVG is rendered
    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()
  })

  it('renders legend with model versions', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    expect(screen.getByText('Version 1.0.0')).toBeInTheDocument()
    expect(screen.getByText('Version 2.0.0')).toBeInTheDocument()
  })

  it('renders metric labels', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    expect(screen.getByText('Accuracy')).toBeInTheDocument()
    expect(screen.getByText('Precision')).toBeInTheDocument()
    expect(screen.getByText('Recall')).toBeInTheDocument()
    expect(screen.getByText('F1 Score')).toBeInTheDocument()
  })

  it('renders axes for each metric', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    const axes = svg?.querySelectorAll('path[stroke="#d1d5db"]')
    expect(axes!.length).toBe(mockMetrics.length)
  })

  it('renders level circles', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    const levelCircles = svg?.querySelectorAll('path[stroke="#e5e7eb"]')
    expect(levelCircles!.length).toBe(5) // 5 levels by default
  })

  it('renders data polygons for each model', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    // Each model should have a polygon path
    const polygons = svg?.querySelectorAll('path[fill-opacity="0.1"]')
    expect(polygons!.length).toBe(mockData.length)
  })

  it('renders data points for each metric and model', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    const circles = svg?.querySelectorAll('circle')
    // Should have points for each metric * number of models
    expect(circles!.length).toBe(mockMetrics.length * mockData.length)
  })

  it('handles single model data', () => {
    const singleModelData = [mockData[0]]
    render(<RadarChart data={singleModelData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()

    const polygons = svg?.querySelectorAll('path[fill-opacity="0.1"]')
    expect(polygons!.length).toBe(1)
  })

  it('handles empty data gracefully', () => {
    render(<RadarChart data={[]} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()

    // Should still render axes and levels
    const axes = svg?.querySelectorAll('path[stroke="#d1d5db"]')
    expect(axes!.length).toBe(mockMetrics.length)
  })

  it('normalizes values to 0-1 range', () => {
    const dataWithOutOfRange = [
      {
        model_id: 'model_3',
        version: '3.0.0',
        accuracy: 1.5, // Out of range
        precision: -0.1, // Out of range
        recall: 0.5,
        f1_score: 0.6,
      },
    ]

    render(<RadarChart data={dataWithOutOfRange} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    expect(svg).toBeInTheDocument()

    // Should render without errors
    const circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(mockMetrics.length)
  })

  it('applies different colors to different models', () => {
    render(<RadarChart data={mockData} metrics={mockMetrics} />)

    const svg = document.querySelector('svg')
    const polygons = svg?.querySelectorAll('path[fill-opacity="0.1"]')

    // Each polygon should have a different color
    const colors = Array.from(polygons || []).map((p) =>
      p.getAttribute('stroke')
    )
    expect(colors[0]).not.toBe(colors[1])
  })

  it('updates when data changes', () => {
    const { rerender } = render(
      <RadarChart data={mockData} metrics={mockMetrics} />
    )

    const svg = document.querySelector('svg')
    let circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(8) // 4 metrics * 2 models

    // Update with more models
    const newData = [
      ...mockData,
      {
        model_id: 'model_3',
        version: '3.0.0',
        accuracy: 0.98,
        precision: 0.95,
        recall: 0.93,
        f1_score: 0.94,
      },
    ]

    rerender(<RadarChart data={newData} metrics={mockMetrics} />)

    circles = svg?.querySelectorAll('circle')
    expect(circles!.length).toBe(12) // 4 metrics * 3 models
  })
})
