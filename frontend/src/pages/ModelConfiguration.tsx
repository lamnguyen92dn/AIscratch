import { useState, useEffect } from 'react'
import { Card } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { Badge } from '@/components/ui/Badge'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Slider } from '@/components/ui/Slider'
import { ModelComparison } from '@/components/models'
import {
  getCurrentModel,
  getModelVersions,
  updateModel,
  rollbackModel,
} from '@/api/models'
// import { getTrainingJobs } from '@/api/training'
import type { ModelInfo } from '@/types'

interface TabProps {
  activeTab: string
  onTabChange: (tab: string) => void
}

const Tabs = ({ activeTab, onTabChange }: TabProps) => {
  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'training', label: 'Training' },
    { id: 'dataset', label: 'Dataset' },
    { id: 'comparison', label: 'Comparison' },
    { id: 'history', label: 'History' },
  ]

  return (
    <div className="border-b border-gray-200 mb-6">
      <nav className="-mb-px flex space-x-8">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => onTabChange(tab.id)}
            className={`
              py-4 px-1 border-b-2 font-medium text-sm
              ${
                activeTab === tab.id
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }
            `}
          >
            {tab.label}
          </button>
        ))}
      </nav>
    </div>
  )
}

interface OverviewTabProps {
  currentModel: ModelInfo | null
  onUpdate: () => void
  onRollback: () => void
}

const OverviewTab = ({
  currentModel,
  onUpdate,
  onRollback,
}: OverviewTabProps) => {
  if (!currentModel) {
    return (
      <div className="flex justify-center py-12">
        <Spinner />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">
                Current Model
              </h2>
              <p className="text-sm text-gray-600 mt-1">
                Version {currentModel.version}
              </p>
            </div>
            <Badge severity="low">Active</Badge>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h3 className="text-sm font-medium text-gray-500 mb-2">
                Performance Metrics
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-700">Accuracy</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {(currentModel.accuracy * 100).toFixed(2)}%
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-700">
                    False Positive Rate
                  </span>
                  <span className="text-sm font-semibold text-gray-900">
                    {(currentModel.false_positive_rate * 100).toFixed(2)}%
                  </span>
                </div>
              </div>
            </div>

            <div>
              <h3 className="text-sm font-medium text-gray-500 mb-2">
                Resource Usage
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-700">VRAM Usage</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {currentModel.vram_usage_gb.toFixed(2)} GB
                  </span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-sm text-gray-700">Inference Time</span>
                  <span className="text-sm font-semibold text-gray-900">
                    {currentModel.inference_time_ms.toFixed(0)} ms
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="flex gap-3">
              <Button variant="primary" onClick={onUpdate}>
                Update Model
              </Button>
              <Button variant="secondary" onClick={onRollback}>
                Rollback
              </Button>
            </div>
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Model Information
          </h2>
          <div className="space-y-3">
            <div className="flex justify-between items-center py-2 border-b border-gray-100">
              <span className="text-sm text-gray-600">Model ID</span>
              <span className="text-sm font-mono text-gray-900">
                {currentModel.id}
              </span>
            </div>
            <div className="flex justify-between items-center py-2 border-b border-gray-100">
              <span className="text-sm text-gray-600">Created At</span>
              <span className="text-sm text-gray-900">
                {new Date(currentModel.created_at).toLocaleString()}
              </span>
            </div>
          </div>
        </div>
      </Card>
    </div>
  )
}

interface TrainingTabProps {
  onStartTraining: () => void
}

const TrainingTab = ({ onStartTraining }: TrainingTabProps) => {
  const [config, setConfig] = useState({
    dataset_size: 100000,
    batch_size: 32,
    learning_rate: 0.001,
    epochs: 50,
    validation_split: 0.15,
  })

  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-6">
            Training Configuration
          </h2>

          <div className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Dataset Size
              </label>
              <Input
                type="number"
                value={config.dataset_size}
                onChange={(e) =>
                  setConfig({ ...config, dataset_size: parseInt(e.target.value) })
                }
                min={1000}
                max={1000000}
              />
              <p className="text-xs text-gray-500 mt-1">
                Number of training samples (minimum 1,000)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Batch Size
              </label>
              <Select
                value={config.batch_size.toString()}
                onChange={(value) =>
                  setConfig({ ...config, batch_size: parseInt(value) })
                }
                options={[
                  { value: '16', label: '16' },
                  { value: '32', label: '32' },
                  { value: '64', label: '64' },
                  { value: '128', label: '128' },
                ]}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Learning Rate: {config.learning_rate}
              </label>
              <Slider
                value={config.learning_rate}
                onChange={(value) =>
                  setConfig({ ...config, learning_rate: value })
                }
                min={0.0001}
                max={0.01}
                step={0.0001}
              />
              <p className="text-xs text-gray-500 mt-1">
                Initial learning rate (0.0001 - 0.01)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Epochs
              </label>
              <Input
                type="number"
                value={config.epochs}
                onChange={(e) =>
                  setConfig({ ...config, epochs: parseInt(e.target.value) })
                }
                min={1}
                max={200}
              />
              <p className="text-xs text-gray-500 mt-1">
                Number of training epochs (1-200)
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Validation Split: {(config.validation_split * 100).toFixed(0)}%
              </label>
              <Slider
                value={config.validation_split}
                onChange={(value) =>
                  setConfig({ ...config, validation_split: value })
                }
                min={0.1}
                max={0.3}
                step={0.05}
              />
              <p className="text-xs text-gray-500 mt-1">
                Percentage of data for validation (10-30%)
              </p>
            </div>
          </div>

          <div className="mt-6 pt-6 border-t border-gray-200">
            <Button variant="primary" onClick={onStartTraining}>
              Start Training
            </Button>
          </div>
        </div>
      </Card>

      <Card>
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Training Tips
          </h2>
          <ul className="space-y-2 text-sm text-gray-600">
            <li className="flex items-start">
              <span className="text-blue-500 mr-2">•</span>
              <span>
                Start with a smaller dataset to validate configuration
              </span>
            </li>
            <li className="flex items-start">
              <span className="text-blue-500 mr-2">•</span>
              <span>Monitor validation loss to detect overfitting</span>
            </li>
            <li className="flex items-start">
              <span className="text-blue-500 mr-2">•</span>
              <span>Use early stopping to prevent unnecessary training</span>
            </li>
            <li className="flex items-start">
              <span className="text-blue-500 mr-2">•</span>
              <span>Training typically takes 2-4 hours for 100K samples</span>
            </li>
          </ul>
        </div>
      </Card>
    </div>
  )
}

const DatasetTab = () => {
  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-4">
            Dataset Overview
          </h2>
          <p className="text-gray-600">
            Dataset management features will be available in the Training
            Dashboard.
          </p>
          <div className="mt-4">
            <Button
              variant="secondary"
              onClick={() => (window.location.href = '/training')}
            >
              Go to Training Dashboard
            </Button>
          </div>
        </div>
      </Card>
    </div>
  )
}

const ComparisonTab = () => {
  return (
    <div className="space-y-6">
      <ModelComparison />
    </div>
  )
}

interface HistoryTabProps {
  versions: ModelInfo[]
  onSelectVersion: (version: ModelInfo) => void
}

const HistoryTab = ({ versions, onSelectVersion }: HistoryTabProps) => {
  return (
    <div className="space-y-6">
      <Card>
        <div className="p-6">
          <h2 className="text-xl font-semibold text-gray-900 mb-6">
            Version History
          </h2>

          {versions.length === 0 ? (
            <p className="text-gray-600 text-center py-8">
              No version history available
            </p>
          ) : (
            <div className="space-y-3">
              {versions.map((version) => (
                <div
                  key={version.id}
                  className="border border-gray-200 rounded-lg p-4 hover:border-blue-300 transition-colors cursor-pointer"
                  onClick={() => onSelectVersion(version)}
                >
                  <div className="flex justify-between items-start mb-3">
                    <div>
                      <h3 className="font-semibold text-gray-900">
                        Version {version.version}
                      </h3>
                      <p className="text-xs text-gray-500 mt-1">
                        {new Date(version.created_at).toLocaleString()}
                      </p>
                    </div>
                    <Badge severity="low">v{version.version}</Badge>
                  </div>

                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                    <div>
                      <span className="text-gray-500">Accuracy</span>
                      <p className="font-semibold text-gray-900">
                        {(version.accuracy * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <span className="text-gray-500">FPR</span>
                      <p className="font-semibold text-gray-900">
                        {(version.false_positive_rate * 100).toFixed(2)}%
                      </p>
                    </div>
                    <div>
                      <span className="text-gray-500">VRAM</span>
                      <p className="font-semibold text-gray-900">
                        {version.vram_usage_gb.toFixed(2)} GB
                      </p>
                    </div>
                    <div>
                      <span className="text-gray-500">Inference</span>
                      <p className="font-semibold text-gray-900">
                        {version.inference_time_ms.toFixed(0)} ms
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>
    </div>
  )
}

export const ModelConfiguration = () => {
  const [activeTab, setActiveTab] = useState('overview')
  const [currentModel, setCurrentModel] = useState<ModelInfo | null>(null)
  const [versions, setVersions] = useState<ModelInfo[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      setIsLoading(true)
      setError(null)
      const [model, versionList] = await Promise.all([
        getCurrentModel(),
        getModelVersions(),
      ])
      setCurrentModel(model)
      setVersions(versionList)
    } catch (err) {
      setError('Failed to load model information')
      console.error('Error loading model data:', err)
    } finally {
      setIsLoading(false)
    }
  }

  const handleUpdate = async () => {
    if (!currentModel) return

    try {
      const updated = await updateModel(currentModel.id)
      setCurrentModel(updated)
      alert('Model updated successfully')
    } catch (err) {
      alert('Failed to update model')
      console.error('Error updating model:', err)
    }
  }

  const handleRollback = async () => {
    if (!currentModel || versions.length < 2) {
      alert('No previous version available for rollback')
      return
    }

    const previousVersion = versions[1]
    try {
      const rolled = await rollbackModel(previousVersion.id)
      setCurrentModel(rolled)
      alert('Model rolled back successfully')
      loadData()
    } catch (err) {
      alert('Failed to rollback model')
      console.error('Error rolling back model:', err)
    }
  }

  const handleStartTraining = () => {
    // Navigate to training dashboard
    window.location.href = '/training'
  }

  const handleSelectVersion = async (version: ModelInfo) => {
    if (
      confirm(
        `Switch to version ${version.version}? This will replace the current model.`
      )
    ) {
      try {
        const updated = await updateModel(version.id)
        setCurrentModel(updated)
        alert('Model version switched successfully')
        loadData()
      } catch (err) {
        alert('Failed to switch model version')
        console.error('Error switching version:', err)
      }
    }
  }

  if (isLoading) {
    return (
      <div className="flex justify-center items-center min-h-screen">
        <Spinner />
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-8">
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800">{error}</p>
          <Button variant="secondary" onClick={loadData} className="mt-4">
            Retry
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div className="max-w-6xl mx-auto px-4 py-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">
          Model Configuration
        </h1>
        <p className="text-gray-600 mt-2">
          Manage AI model settings, training, and version history
        </p>
      </div>

      <Tabs activeTab={activeTab} onTabChange={setActiveTab} />

      {activeTab === 'overview' && (
        <OverviewTab
          currentModel={currentModel}
          onUpdate={handleUpdate}
          onRollback={handleRollback}
        />
      )}

      {activeTab === 'training' && (
        <TrainingTab onStartTraining={handleStartTraining} />
      )}

      {activeTab === 'dataset' && <DatasetTab />}

      {activeTab === 'comparison' && <ComparisonTab />}

      {activeTab === 'history' && (
        <HistoryTab
          versions={versions}
          onSelectVersion={handleSelectVersion}
        />
      )}
    </div>
  )
}

export default ModelConfiguration
