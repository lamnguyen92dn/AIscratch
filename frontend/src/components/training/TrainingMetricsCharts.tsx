import React from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts'
import type { TrainingMetrics } from '@/types'

interface TrainingMetricsChartsProps {
  metrics: TrainingMetrics[]
}

export const TrainingMetricsCharts: React.FC<TrainingMetricsChartsProps> = ({ metrics }) => {
  if (metrics.length === 0) {
    return (
      <Card>
        <CardContent className="text-center py-12">
          <p className="text-gray-600">No metrics data available yet</p>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="space-y-6">
      {/* Loss Curves */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Loss Curves</h3>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="epoch"
                label={{ value: 'Epoch', position: 'insideBottom', offset: -5 }}
              />
              <YAxis label={{ value: 'Loss', angle: -90, position: 'insideLeft' }} />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="train_loss"
                stroke="#3b82f6"
                name="Train Loss"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
              <Line
                type="monotone"
                dataKey="val_loss"
                stroke="#ef4444"
                name="Val Loss"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Accuracy Curves */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Accuracy Curves</h3>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="epoch"
                label={{ value: 'Epoch', position: 'insideBottom', offset: -5 }}
              />
              <YAxis
                label={{ value: 'Accuracy', angle: -90, position: 'insideLeft' }}
                domain={[0, 1]}
                tickFormatter={(value) => `${(value * 100).toFixed(0)}%`}
              />
              <Tooltip
                formatter={(value: number) => `${(value * 100).toFixed(2)}%`}
              />
              <Legend />
              <Line
                type="monotone"
                dataKey="train_accuracy"
                stroke="#3b82f6"
                name="Train Accuracy"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
              <Line
                type="monotone"
                dataKey="val_accuracy"
                stroke="#ef4444"
                name="Val Accuracy"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Learning Rate Schedule */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Learning Rate Schedule</h3>
        </CardHeader>
        <CardContent>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis
                dataKey="epoch"
                label={{ value: 'Epoch', position: 'insideBottom', offset: -5 }}
              />
              <YAxis
                label={{ value: 'Learning Rate', angle: -90, position: 'insideLeft' }}
                tickFormatter={(value) => value.toExponential(2)}
              />
              <Tooltip formatter={(value: number) => value.toExponential(4)} />
              <Legend />
              <Line
                type="monotone"
                dataKey="learning_rate"
                stroke="#10b981"
                name="Learning Rate"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Metrics Summary */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Latest Metrics</h3>
        </CardHeader>
        <CardContent>
          {metrics.length > 0 && (
            <dl className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <dt className="text-sm font-medium text-gray-600">Train Loss</dt>
                <dd className="mt-1 text-lg font-semibold text-gray-900">
                  {metrics[metrics.length - 1].train_loss.toFixed(4)}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-600">Train Accuracy</dt>
                <dd className="mt-1 text-lg font-semibold text-gray-900">
                  {(metrics[metrics.length - 1].train_accuracy * 100).toFixed(2)}%
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-600">Val Loss</dt>
                <dd className="mt-1 text-lg font-semibold text-gray-900">
                  {metrics[metrics.length - 1].val_loss.toFixed(4)}
                </dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-600">Val Accuracy</dt>
                <dd className="mt-1 text-lg font-semibold text-gray-900">
                  {(metrics[metrics.length - 1].val_accuracy * 100).toFixed(2)}%
                </dd>
              </div>
            </dl>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
