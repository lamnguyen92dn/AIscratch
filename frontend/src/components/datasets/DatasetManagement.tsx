import React, { useState, useEffect } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { DataSourcesTable } from './DataSourcesTable'
import { getDatasetStats, getDataSources, collectData } from '@/api/datasets'
import type { DatasetStats, DataSource } from '@/types'
import toast from 'react-hot-toast'

export const DatasetManagement: React.FC = () => {
  const [stats, setStats] = useState<DatasetStats | null>(null)
  const [sources, setSources] = useState<DataSource[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isCollecting, setIsCollecting] = useState(false)

  useEffect(() => {
    loadDatasetInfo()
  }, [])

  const loadDatasetInfo = async () => {
    try {
      setIsLoading(true)
      const [statsData, sourcesData] = await Promise.all([
        getDatasetStats(),
        getDataSources()
      ])
      setStats(statsData)
      setSources(sourcesData)
    } catch (error) {
      console.error('Failed to load dataset info:', error)
      toast.error('Failed to load dataset information')
    } finally {
      setIsLoading(false)
    }
  }

  const handleCollectData = async () => {
    try {
      setIsCollecting(true)
      await collectData()
      toast.success('Data collection started successfully')
      // Reload data after a short delay
      setTimeout(loadDatasetInfo, 2000)
    } catch (error) {
      console.error('Failed to start data collection:', error)
      toast.error('Failed to start data collection')
    } finally {
      setIsCollecting(false)
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Dataset Overview */}
      <Card>
        <CardHeader>
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-semibold text-gray-900">
              Dataset Overview
            </h2>
            <Button
              onClick={handleCollectData}
              disabled={isCollecting}
              variant="primary"
              className="flex items-center gap-2"
            >
              {isCollecting ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                  Collecting...
                </>
              ) : (
                <>
                  <svg
                    className="w-5 h-5"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                    />
                  </svg>
                  Collect New Data
                </>
              )}
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {stats && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-blue-50 rounded-lg p-4">
                <div className="text-sm text-blue-600 font-medium mb-1">
                  Total Samples
                </div>
                <div className="text-2xl font-bold text-blue-900">
                  {stats.total_samples.toLocaleString()}
                </div>
              </div>
              <div className="bg-green-50 rounded-lg p-4">
                <div className="text-sm text-green-600 font-medium mb-1">
                  Quality Score
                </div>
                <div className="text-2xl font-bold text-green-900">
                  {(stats.quality_score * 100).toFixed(1)}%
                </div>
              </div>
              <div className="bg-purple-50 rounded-lg p-4">
                <div className="text-sm text-purple-600 font-medium mb-1">
                  Last Updated
                </div>
                <div className="text-lg font-semibold text-purple-900">
                  {formatDate(stats.last_updated)}
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Samples by Error Type */}
      {stats && Object.keys(stats.samples_by_type).length > 0 && (
        <Card>
          <CardHeader>
            <h2 className="text-xl font-semibold text-gray-900">
              Samples by Error Type
            </h2>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {Object.entries(stats.samples_by_type)
                .sort(([, a], [, b]) => b - a)
                .map(([type, count]) => {
                  const percentage = (count / stats.total_samples) * 100
                  return (
                    <div key={type}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="font-medium text-gray-700 capitalize">
                          {type.replace(/_/g, ' ')}
                        </span>
                        <span className="text-gray-600">
                          {count.toLocaleString()} ({percentage.toFixed(1)}%)
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2">
                        <div
                          className="bg-blue-600 h-2 rounded-full transition-all duration-300"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Samples by Source */}
      {stats && Object.keys(stats.samples_by_source).length > 0 && (
        <Card>
          <CardHeader>
            <h2 className="text-xl font-semibold text-gray-900">
              Samples by Source
            </h2>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {Object.entries(stats.samples_by_source).map(([source, count]) => {
                const percentage = (count / stats.total_samples) * 100
                return (
                  <div
                    key={source}
                    className="bg-gray-50 rounded-lg p-4 border border-gray-200"
                  >
                    <div className="text-sm text-gray-600 mb-1 capitalize">
                      {source.replace(/_/g, ' ')}
                    </div>
                    <div className="text-2xl font-bold text-gray-900 mb-1">
                      {count.toLocaleString()}
                    </div>
                    <div className="text-xs text-gray-500">
                      {percentage.toFixed(1)}% of total
                    </div>
                  </div>
                )
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Data Sources Table */}
      <Card>
        <CardHeader>
          <h2 className="text-xl font-semibold text-gray-900">Data Sources</h2>
        </CardHeader>
        <CardContent>
          <DataSourcesTable sources={sources} />
        </CardContent>
      </Card>
    </div>
  )
}
