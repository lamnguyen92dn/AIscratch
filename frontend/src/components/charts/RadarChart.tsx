import { useMemo } from 'react'

interface RadarChartProps {
  data: Array<{
    model_id: string
    version: string
    accuracy: number
    precision: number
    recall: number
    f1_score: number
  }>
  metrics: string[]
}

export const RadarChart = ({ data, metrics }: RadarChartProps) => {
  const colors = [
    '#3b82f6', // blue
    '#ef4444', // red
    '#10b981', // green
    '#f59e0b', // amber
  ]

  // Calculate chart dimensions
  const size = 400
  const center = size / 2
  const radius = size / 2 - 60
  const levels = 5

  // Normalize metric values to 0-1 range
  const normalizeValue = (value: number) => {
    return Math.max(0, Math.min(1, value))
  }

  // Calculate point position on radar
  const getPointPosition = (
    angle: number,
    value: number
  ): { x: number; y: number } => {
    const normalizedValue = normalizeValue(value)
    const x = center + radius * normalizedValue * Math.cos(angle - Math.PI / 2)
    const y = center + radius * normalizedValue * Math.sin(angle - Math.PI / 2)
    return { x, y }
  }

  // Generate polygon path for a model
  const generatePath = (modelData: any): string => {
    const points = metrics.map((metric, index) => {
      const angle = (2 * Math.PI * index) / metrics.length
      const value = modelData[metric] || 0
      const pos = getPointPosition(angle, value)
      return `${pos.x},${pos.y}`
    })
    return `M ${points.join(' L ')} Z`
  }

  // Generate axis lines and labels
  const axes = useMemo(() => {
    return metrics.map((metric, index) => {
      const angle = (2 * Math.PI * index) / metrics.length
      const endPos = getPointPosition(angle, 1)
      const labelPos = getPointPosition(angle, 1.15)

      return {
        metric,
        line: `M ${center},${center} L ${endPos.x},${endPos.y}`,
        labelX: labelPos.x,
        labelY: labelPos.y,
      }
    })
  }, [metrics])

  // Generate level circles
  const levelCircles = useMemo(() => {
    return Array.from({ length: levels }, (_, i) => {
      const levelRadius = (radius * (i + 1)) / levels
      const points = metrics.map((_, index) => {
        const angle = (2 * Math.PI * index) / metrics.length
        const x = center + levelRadius * Math.cos(angle - Math.PI / 2)
        const y = center + levelRadius * Math.sin(angle - Math.PI / 2)
        return `${x},${y}`
      })
      return `M ${points.join(' L ')} Z`
    })
  }, [metrics])

  return (
    <div className="flex flex-col items-center">
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        className="overflow-visible"
      >
        {/* Level circles */}
        {levelCircles.map((path, i) => (
          <path
            key={`level-${i}`}
            d={path}
            fill="none"
            stroke="#e5e7eb"
            strokeWidth="1"
          />
        ))}

        {/* Axes */}
        {axes.map((axis, i) => (
          <g key={`axis-${i}`}>
            <path d={axis.line} stroke="#d1d5db" strokeWidth="1" />
            <text
              x={axis.labelX}
              y={axis.labelY}
              textAnchor="middle"
              dominantBaseline="middle"
              className="text-xs font-medium fill-gray-700"
            >
              {axis.metric
                .split('_')
                .map((word) => word.charAt(0).toUpperCase() + word.slice(1))
                .join(' ')}
            </text>
          </g>
        ))}

        {/* Data polygons */}
        {data.map((modelData, i) => (
          <g key={modelData.model_id}>
            <path
              d={generatePath(modelData)}
              fill={colors[i % colors.length]}
              fillOpacity="0.1"
              stroke={colors[i % colors.length]}
              strokeWidth="2"
            />
            {/* Data points */}
            {metrics.map((metric, metricIndex) => {
              const angle = (2 * Math.PI * metricIndex) / metrics.length
              const rawValue = modelData[metric as keyof typeof modelData] || 0
              const value = typeof rawValue === 'number' ? rawValue : 0
              const pos = getPointPosition(angle, value)
              return (
                <circle
                  key={`${modelData.model_id}-${metric}`}
                  cx={pos.x}
                  cy={pos.y}
                  r="4"
                  fill={colors[i % colors.length]}
                />
              )
            })}
          </g>
        ))}
      </svg>

      {/* Legend */}
      <div className="flex flex-wrap justify-center gap-4 mt-6">
        {data.map((modelData, i) => (
          <div key={modelData.model_id} className="flex items-center gap-2">
            <div
              className="w-4 h-4 rounded"
              style={{ backgroundColor: colors[i % colors.length] }}
            />
            <span className="text-sm text-gray-700">
              Version {modelData.version}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
