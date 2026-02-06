import { useMemo, useState } from 'react'

interface BarChartProps {
  data: Array<Record<string, any>>
  xKey: string
  yKey: string
  height?: number
  color?: string
  showValues?: boolean
  showGrid?: boolean
  horizontal?: boolean
}

export const BarChart = ({
  data,
  xKey,
  yKey,
  height = 300,
  color = '#3b82f6',
  showValues = true,
  showGrid = true,
  horizontal = false,
}: BarChartProps) => {
  const [hoveredBar, setHoveredBar] = useState<number | null>(null)

  // Calculate chart dimensions
  const width = 600
  const padding = { top: 20, right: 20, bottom: 60, left: 80 }
  const chartWidth = width - padding.left - padding.right
  const chartHeight = height - padding.top - padding.bottom

  // Calculate scales and bars
  const { bars, yTicks } = useMemo(() => {
    if (data.length === 0) {
      return { bars: [], yMax: 0, yTicks: [] }
    }

    // Find max value for scaling
    const values = data.map((d) => d[yKey])
    const yMax = Math.max(...values, 0)
    const yMin = 0

    // Calculate bar dimensions
    const barWidth = horizontal
      ? chartHeight / data.length - 10
      : chartWidth / data.length - 10
    const barSpacing = horizontal
      ? chartHeight / data.length
      : chartWidth / data.length

    const bars = data.map((d, i) => {
      const value = d[yKey]
      const label = d[xKey]

      if (horizontal) {
        const barHeight = barWidth
        const barLength = ((value - yMin) / (yMax - yMin)) * chartWidth
        const x = 0
        const y = i * barSpacing + 5

        return {
          x,
          y,
          width: barLength,
          height: barHeight,
          value,
          label,
          index: i,
        }
      } else {
        const barHeight = ((value - yMin) / (yMax - yMin)) * chartHeight
        const x = i * barSpacing + 5
        const y = chartHeight - barHeight

        return {
          x,
          y,
          width: barWidth,
          height: barHeight,
          value,
          label,
          index: i,
        }
      }
    })

    // Generate Y axis ticks
    const tickCount = 5
    const yTicks = Array.from({ length: tickCount }, (_, i) => {
      const value = yMin + ((yMax - yMin) * i) / (tickCount - 1)
      const position = horizontal
        ? ((value - yMin) / (yMax - yMin)) * chartWidth
        : chartHeight - ((value - yMin) / (yMax - yMin)) * chartHeight
      return { value, position }
    })

    return { bars, yTicks }
  }, [data, xKey, yKey, chartWidth, chartHeight, horizontal])

  return (
    <div className="relative">
      <svg
        width={width}
        height={height}
        className="overflow-visible"
        onMouseLeave={() => setHoveredBar(null)}
      >
        <g transform={`translate(${padding.left},${padding.top})`}>
          {/* Grid lines */}
          {showGrid && (
            <>
              {yTicks.map((tick, i) => (
                <g key={`tick-${i}`}>
                  {horizontal ? (
                    <>
                      <line
                        x1={tick.position}
                        y1={0}
                        x2={tick.position}
                        y2={chartHeight}
                        stroke="#e5e7eb"
                        strokeWidth="1"
                      />
                      <text
                        x={tick.position}
                        y={chartHeight + 20}
                        textAnchor="middle"
                        className="text-xs fill-gray-600"
                      >
                        {tick.value.toFixed(0)}
                      </text>
                    </>
                  ) : (
                    <>
                      <line
                        x1={0}
                        y1={tick.position}
                        x2={chartWidth}
                        y2={tick.position}
                        stroke="#e5e7eb"
                        strokeWidth="1"
                      />
                      <text
                        x={-10}
                        y={tick.position}
                        textAnchor="end"
                        dominantBaseline="middle"
                        className="text-xs fill-gray-600"
                      >
                        {tick.value.toFixed(0)}
                      </text>
                    </>
                  )}
                </g>
              ))}
            </>
          )}

          {/* Axes */}
          {horizontal ? (
            <>
              <line
                x1={0}
                y1={0}
                x2={0}
                y2={chartHeight}
                stroke="#9ca3af"
                strokeWidth="2"
              />
              <line
                x1={0}
                y1={chartHeight}
                x2={chartWidth}
                y2={chartHeight}
                stroke="#9ca3af"
                strokeWidth="2"
              />
            </>
          ) : (
            <>
              <line
                x1={0}
                y1={chartHeight}
                x2={chartWidth}
                y2={chartHeight}
                stroke="#9ca3af"
                strokeWidth="2"
              />
              <line
                x1={0}
                y1={0}
                x2={0}
                y2={chartHeight}
                stroke="#9ca3af"
                strokeWidth="2"
              />
            </>
          )}

          {/* Bars */}
          {bars.map((bar) => (
            <g key={bar.index}>
              <rect
                x={bar.x}
                y={bar.y}
                width={bar.width}
                height={bar.height}
                fill={hoveredBar === bar.index ? '#2563eb' : color}
                className="transition-colors cursor-pointer"
                onMouseEnter={() => setHoveredBar(bar.index)}
              />

              {/* Value labels */}
              {showValues && (
                <text
                  x={
                    horizontal
                      ? bar.x + bar.width + 5
                      : bar.x + bar.width / 2
                  }
                  y={
                    horizontal
                      ? bar.y + bar.height / 2
                      : bar.y - 5
                  }
                  textAnchor={horizontal ? 'start' : 'middle'}
                  dominantBaseline={horizontal ? 'middle' : 'auto'}
                  className="text-xs font-medium fill-gray-700"
                >
                  {bar.value.toLocaleString()}
                </text>
              )}

              {/* X-axis labels */}
              {horizontal ? (
                <text
                  x={-10}
                  y={bar.y + bar.height / 2}
                  textAnchor="end"
                  dominantBaseline="middle"
                  className="text-xs fill-gray-700"
                >
                  {bar.label}
                </text>
              ) : (
                <text
                  x={bar.x + bar.width / 2}
                  y={chartHeight + 15}
                  textAnchor="end"
                  dominantBaseline="middle"
                  transform={`rotate(-45, ${bar.x + bar.width / 2}, ${
                    chartHeight + 15
                  })`}
                  className="text-xs fill-gray-700"
                >
                  {bar.label}
                </text>
              )}
            </g>
          ))}
        </g>
      </svg>

      {/* Tooltip */}
      {hoveredBar !== null && bars[hoveredBar] && (
        <div className="absolute top-0 left-0 bg-gray-900 text-white text-xs rounded px-3 py-2 pointer-events-none z-10 shadow-lg">
          <div className="font-semibold">{bars[hoveredBar].label}</div>
          <div>{yKey}: {bars[hoveredBar].value.toLocaleString()}</div>
        </div>
      )}
    </div>
  )
}
