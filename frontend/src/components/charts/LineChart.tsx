import { useMemo, useState } from 'react'

interface LineConfig {
  key: string
  label: string
  color: string
}

interface LineChartProps {
  data: Array<Record<string, any>>
  lines: LineConfig[]
  xAxis: string
  height?: number
  showGrid?: boolean
  showTooltip?: boolean
}

export const LineChart = ({
  data,
  lines,
  xAxis,
  height = 300,
  showGrid = true,
  showTooltip = true,
}: LineChartProps) => {
  const [hoveredPoint, setHoveredPoint] = useState<{
    x: number
    y: number
    data: any
    lineIndex: number
  } | null>(null)

  // Calculate chart dimensions
  const width = 600
  const padding = { top: 20, right: 20, bottom: 40, left: 60 }
  const chartWidth = width - padding.left - padding.right
  const chartHeight = height - padding.top - padding.bottom

  // Calculate scales
  const { xScale, yScale, yMin, yMax } = useMemo(() => {
    if (data.length === 0) {
      return { xScale: () => 0, yScale: () => 0, yMin: 0, yMax: 1 }
    }

    // X scale (assuming numeric or sequential)
    const xValues = data.map((d) => d[xAxis])
    const xMin = Math.min(...xValues)
    const xMax = Math.max(...xValues)
    const xScale = (value: number) => {
      return ((value - xMin) / (xMax - xMin)) * chartWidth
    }

    // Y scale (find min/max across all lines)
    let yMin = Infinity
    let yMax = -Infinity
    lines.forEach((line) => {
      data.forEach((d) => {
        const value = d[line.key]
        if (typeof value === 'number') {
          yMin = Math.min(yMin, value)
          yMax = Math.max(yMax, value)
        }
      })
    })

    // Add padding to y scale
    const yPadding = (yMax - yMin) * 0.1
    yMin = yMin - yPadding
    yMax = yMax + yPadding

    const yScale = (value: number) => {
      return chartHeight - ((value - yMin) / (yMax - yMin)) * chartHeight
    }

    return { xScale, yScale, yMin, yMax }
  }, [data, lines, xAxis, chartWidth, chartHeight])

  // Generate line paths
  const linePaths = useMemo(() => {
    return lines.map((line) => {
      const points = data
        .map((d, i) => {
          const x = xScale(d[xAxis])
          const y = yScale(d[line.key])
          return { x, y, data: d, index: i }
        })
        .filter((p) => !isNaN(p.x) && !isNaN(p.y))

      const path = points
        .map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x},${p.y}`)
        .join(' ')

      return { path, points, line }
    })
  }, [data, lines, xScale, yScale, xAxis])

  // Generate grid lines
  const gridLines = useMemo(() => {
    const yTicks = 5
    const xTicks = Math.min(data.length, 10)

    const yLines = Array.from({ length: yTicks }, (_, i) => {
      const value = yMin + ((yMax - yMin) * i) / (yTicks - 1)
      const y = yScale(value)
      return { y, value }
    })

    const xLines = Array.from({ length: xTicks }, (_, i) => {
      const index = Math.floor((data.length - 1) * (i / (xTicks - 1)))
      const d = data[index]
      if (!d) return null
      const x = xScale(d[xAxis])
      return { x, value: d[xAxis] }
    }).filter(Boolean)

    return { yLines, xLines }
  }, [data, xAxis, yMin, yMax, yScale, xScale])

  return (
    <div className="relative">
      <svg
        width={width}
        height={height}
        className="overflow-visible"
        onMouseLeave={() => setHoveredPoint(null)}
      >
        <g transform={`translate(${padding.left},${padding.top})`}>
          {/* Grid lines */}
          {showGrid && (
            <>
              {/* Horizontal grid lines */}
              {gridLines.yLines.map((line, i) => (
                <g key={`y-grid-${i}`}>
                  <line
                    x1={0}
                    y1={line.y}
                    x2={chartWidth}
                    y2={line.y}
                    stroke="#e5e7eb"
                    strokeWidth="1"
                  />
                  <text
                    x={-10}
                    y={line.y}
                    textAnchor="end"
                    dominantBaseline="middle"
                    className="text-xs fill-gray-600"
                  >
                    {line.value.toFixed(2)}
                  </text>
                </g>
              ))}

              {/* Vertical grid lines */}
              {gridLines.xLines.map((line, i) => (
                <g key={`x-grid-${i}`}>
                  <line
                    x1={line!.x}
                    y1={0}
                    x2={line!.x}
                    y2={chartHeight}
                    stroke="#e5e7eb"
                    strokeWidth="1"
                    strokeDasharray="2,2"
                  />
                  <text
                    x={line!.x}
                    y={chartHeight + 20}
                    textAnchor="middle"
                    className="text-xs fill-gray-600"
                  >
                    {line!.value}
                  </text>
                </g>
              ))}
            </>
          )}

          {/* Axes */}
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

          {/* Lines */}
          {linePaths.map(({ path, points, line }, lineIndex) => (
            <g key={line.key}>
              <path
                d={path}
                fill="none"
                stroke={line.color}
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />

              {/* Data points */}
              {points.map((point, pointIndex) => (
                <circle
                  key={`${line.key}-${pointIndex}`}
                  cx={point.x}
                  cy={point.y}
                  r="4"
                  fill={line.color}
                  stroke="white"
                  strokeWidth="2"
                  className="cursor-pointer hover:r-6 transition-all"
                  onMouseEnter={() =>
                    showTooltip &&
                    setHoveredPoint({
                      x: point.x + padding.left,
                      y: point.y + padding.top,
                      data: point.data,
                      lineIndex,
                    })
                  }
                />
              ))}
            </g>
          ))}
        </g>
      </svg>

      {/* Tooltip */}
      {showTooltip && hoveredPoint && (
        <div
          className="absolute bg-gray-900 text-white text-xs rounded px-3 py-2 pointer-events-none z-10 shadow-lg"
          style={{
            left: hoveredPoint.x + 10,
            top: hoveredPoint.y - 10,
            transform: 'translateY(-100%)',
          }}
        >
          <div className="font-semibold mb-1">
            {xAxis}: {hoveredPoint.data[xAxis]}
          </div>
          {lines.map((line, i) => (
            <div key={line.key} className="flex items-center gap-2">
              <div
                className="w-2 h-2 rounded-full"
                style={{ backgroundColor: line.color }}
              />
              <span>
                {line.label}: {hoveredPoint.data[line.key]?.toFixed(4) ?? 'N/A'}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Legend */}
      <div className="flex flex-wrap justify-center gap-4 mt-4">
        {lines.map((line) => (
          <div key={line.key} className="flex items-center gap-2">
            <div
              className="w-4 h-4 rounded"
              style={{ backgroundColor: line.color }}
            />
            <span className="text-sm text-gray-700">{line.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
