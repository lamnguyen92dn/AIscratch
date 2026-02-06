import React from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'
import type { TrainingConfig } from '@/types'

interface TrainingConfigurationProps {
  config: TrainingConfig
}

export const TrainingConfiguration: React.FC<TrainingConfigurationProps> = ({ config }) => {
  return (
    <div className="space-y-6">
      {/* Dataset Configuration */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Dataset Configuration</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Dataset Size</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {config.dataset_size.toLocaleString()} samples
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Validation Split</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {(config.validation_split * 100).toFixed(0)}%
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Training Samples</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {Math.floor(config.dataset_size * (1 - config.validation_split)).toLocaleString()}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Validation Samples</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {Math.floor(config.dataset_size * config.validation_split).toLocaleString()}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Training Parameters */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Training Parameters</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Epochs</dt>
              <dd className="mt-1 text-sm text-gray-900">{config.epochs}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Batch Size</dt>
              <dd className="mt-1 text-sm text-gray-900">{config.batch_size}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Learning Rate</dt>
              <dd className="mt-1 text-sm text-gray-900 font-mono">
                {config.learning_rate.toExponential(2)}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Steps per Epoch</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {Math.ceil(
                  (config.dataset_size * (1 - config.validation_split)) / config.batch_size
                ).toLocaleString()}
              </dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Optimization Settings */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Optimization Settings</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Optimizer</dt>
              <dd className="mt-1 text-sm text-gray-900">AdamW</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Learning Rate Schedule</dt>
              <dd className="mt-1 text-sm text-gray-900">Cosine Annealing with Warmup</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Weight Decay</dt>
              <dd className="mt-1 text-sm text-gray-900">0.01</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Gradient Clipping</dt>
              <dd className="mt-1 text-sm text-gray-900">1.0</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Model Architecture */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Model Architecture</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Architecture</dt>
              <dd className="mt-1 text-sm text-gray-900">Hybrid GNN + Transformer</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Embedding Dimension</dt>
              <dd className="mt-1 text-sm text-gray-900">256</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Hidden Dimension</dt>
              <dd className="mt-1 text-sm text-gray-900">512</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Transformer Layers</dt>
              <dd className="mt-1 text-sm text-gray-900">6</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">GNN Layers</dt>
              <dd className="mt-1 text-sm text-gray-900">4</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Attention Heads</dt>
              <dd className="mt-1 text-sm text-gray-900">8</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Hardware Configuration */}
      <Card>
        <CardHeader>
          <h3 className="text-lg font-semibold text-gray-900">Hardware Configuration</h3>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm font-medium text-gray-600">Device</dt>
              <dd className="mt-1 text-sm text-gray-900">GPU (CUDA)</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Mixed Precision</dt>
              <dd className="mt-1 text-sm text-gray-900">Enabled (FP16)</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Gradient Checkpointing</dt>
              <dd className="mt-1 text-sm text-gray-900">Enabled</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-600">Max VRAM Usage</dt>
              <dd className="mt-1 text-sm text-gray-900">&lt; 8GB</dd>
            </div>
          </dl>
        </CardContent>
      </Card>
    </div>
  )
}
