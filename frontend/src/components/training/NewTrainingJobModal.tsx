import React, { useState } from 'react'
import { Button } from '@/components/ui/Button'
import { Spinner } from '@/components/ui/Spinner'
import { startTraining } from '@/api/training'
import type { TrainingConfig } from '@/types'
import toast from 'react-hot-toast'

interface NewTrainingJobModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
}

interface FormData {
  name: string
  dataset_size: number
  batch_size: number
  learning_rate: number
  epochs: number
  validation_split: number
}

const defaultFormData: FormData = {
  name: '',
  dataset_size: 100000,
  batch_size: 32,
  learning_rate: 0.001,
  epochs: 50,
  validation_split: 0.2
}

export const NewTrainingJobModal: React.FC<NewTrainingJobModalProps> = ({
  isOpen,
  onClose,
  onSuccess
}) => {
  const [formData, setFormData] = useState<FormData>(defaultFormData)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [errors, setErrors] = useState<Partial<Record<keyof FormData, string>>>({})

  if (!isOpen) return null

  const validateForm = (): boolean => {
    const newErrors: Partial<Record<keyof FormData, string>> = {}

    if (!formData.name.trim()) {
      newErrors.name = 'Job name is required'
    }

    if (formData.dataset_size < 1000) {
      newErrors.dataset_size = 'Dataset size must be at least 1000 samples'
    }

    if (formData.batch_size < 1 || formData.batch_size > 256) {
      newErrors.batch_size = 'Batch size must be between 1 and 256'
    }

    if (formData.learning_rate <= 0 || formData.learning_rate > 1) {
      newErrors.learning_rate = 'Learning rate must be between 0 and 1'
    }

    if (formData.epochs < 1 || formData.epochs > 1000) {
      newErrors.epochs = 'Epochs must be between 1 and 1000'
    }

    if (formData.validation_split < 0.1 || formData.validation_split > 0.5) {
      newErrors.validation_split = 'Validation split must be between 0.1 and 0.5'
    }

    setErrors(newErrors)
    return Object.keys(newErrors).length === 0
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!validateForm()) {
      return
    }

    try {
      setIsSubmitting(true)

      const config: TrainingConfig = {
        dataset_size: formData.dataset_size,
        batch_size: formData.batch_size,
        learning_rate: formData.learning_rate,
        epochs: formData.epochs,
        validation_split: formData.validation_split
      }

      await startTraining({
        name: formData.name,
        config
      })

      setFormData(defaultFormData)
      setErrors({})
      onSuccess()
    } catch (error) {
      console.error('Failed to start training:', error)
      toast.error('Failed to start training job')
    } finally {
      setIsSubmitting(false)
    }
  }

  const handleClose = () => {
    if (!isSubmitting) {
      setFormData(defaultFormData)
      setErrors({})
      onClose()
    }
  }

  const handleChange = (field: keyof FormData, value: string | number) => {
    setFormData((prev) => ({ ...prev, [field]: value }))
    // Clear error for this field
    if (errors[field]) {
      setErrors((prev) => {
        const newErrors = { ...prev }
        delete newErrors[field]
        return newErrors
      })
    }
  }

  return (
    <div className="fixed inset-0 z-50 overflow-y-auto">
      <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:block sm:p-0">
        {/* Background overlay */}
        <div
          className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75"
          onClick={handleClose}
        />

        {/* Modal panel */}
        <div className="inline-block align-bottom bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all sm:my-8 sm:align-middle sm:max-w-2xl sm:w-full">
          <form onSubmit={handleSubmit}>
            {/* Header */}
            <div className="bg-white px-6 pt-6 pb-4 border-b border-gray-200">
              <div className="flex items-center justify-between">
                <h2 className="text-2xl font-bold text-gray-900">
                  Start New Training Job
                </h2>
                <button
                  type="button"
                  onClick={handleClose}
                  disabled={isSubmitting}
                  className="text-gray-400 hover:text-gray-500"
                >
                  <svg
                    className="w-6 h-6"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M6 18L18 6M6 6l12 12"
                    />
                  </svg>
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="bg-white px-6 py-6 space-y-6">
              {/* Job Name */}
              <div>
                <label
                  htmlFor="name"
                  className="block text-sm font-medium text-gray-700 mb-1"
                >
                  Job Name *
                </label>
                <input
                  type="text"
                  id="name"
                  value={formData.name}
                  onChange={(e) => handleChange('name', e.target.value)}
                  className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                    errors.name ? 'border-red-500' : 'border-gray-300'
                  }`}
                  placeholder="e.g., Model Training v1.0"
                  disabled={isSubmitting}
                />
                {errors.name && (
                  <p className="mt-1 text-sm text-red-600">{errors.name}</p>
                )}
              </div>

              {/* Dataset Configuration */}
              <div className="border-t border-gray-200 pt-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Dataset Configuration
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label
                      htmlFor="dataset_size"
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      Dataset Size *
                    </label>
                    <input
                      type="number"
                      id="dataset_size"
                      value={formData.dataset_size}
                      onChange={(e) =>
                        handleChange('dataset_size', parseInt(e.target.value))
                      }
                      className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                        errors.dataset_size ? 'border-red-500' : 'border-gray-300'
                      }`}
                      min="1000"
                      disabled={isSubmitting}
                    />
                    {errors.dataset_size && (
                      <p className="mt-1 text-sm text-red-600">{errors.dataset_size}</p>
                    )}
                    <p className="mt-1 text-xs text-gray-500">
                      Minimum 1000 samples
                    </p>
                  </div>

                  <div>
                    <label
                      htmlFor="validation_split"
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      Validation Split *
                    </label>
                    <input
                      type="number"
                      id="validation_split"
                      value={formData.validation_split}
                      onChange={(e) =>
                        handleChange('validation_split', parseFloat(e.target.value))
                      }
                      className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                        errors.validation_split ? 'border-red-500' : 'border-gray-300'
                      }`}
                      step="0.05"
                      min="0.1"
                      max="0.5"
                      disabled={isSubmitting}
                    />
                    {errors.validation_split && (
                      <p className="mt-1 text-sm text-red-600">
                        {errors.validation_split}
                      </p>
                    )}
                    <p className="mt-1 text-xs text-gray-500">
                      {(formData.validation_split * 100).toFixed(0)}% for validation
                    </p>
                  </div>
                </div>
              </div>

              {/* Training Parameters */}
              <div className="border-t border-gray-200 pt-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">
                  Training Parameters
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label
                      htmlFor="epochs"
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      Epochs *
                    </label>
                    <input
                      type="number"
                      id="epochs"
                      value={formData.epochs}
                      onChange={(e) =>
                        handleChange('epochs', parseInt(e.target.value))
                      }
                      className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                        errors.epochs ? 'border-red-500' : 'border-gray-300'
                      }`}
                      min="1"
                      max="1000"
                      disabled={isSubmitting}
                    />
                    {errors.epochs && (
                      <p className="mt-1 text-sm text-red-600">{errors.epochs}</p>
                    )}
                  </div>

                  <div>
                    <label
                      htmlFor="batch_size"
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      Batch Size *
                    </label>
                    <input
                      type="number"
                      id="batch_size"
                      value={formData.batch_size}
                      onChange={(e) =>
                        handleChange('batch_size', parseInt(e.target.value))
                      }
                      className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                        errors.batch_size ? 'border-red-500' : 'border-gray-300'
                      }`}
                      min="1"
                      max="256"
                      disabled={isSubmitting}
                    />
                    {errors.batch_size && (
                      <p className="mt-1 text-sm text-red-600">{errors.batch_size}</p>
                    )}
                  </div>

                  <div>
                    <label
                      htmlFor="learning_rate"
                      className="block text-sm font-medium text-gray-700 mb-1"
                    >
                      Learning Rate *
                    </label>
                    <input
                      type="number"
                      id="learning_rate"
                      value={formData.learning_rate}
                      onChange={(e) =>
                        handleChange('learning_rate', parseFloat(e.target.value))
                      }
                      className={`w-full px-3 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${
                        errors.learning_rate ? 'border-red-500' : 'border-gray-300'
                      }`}
                      step="0.0001"
                      min="0.0001"
                      max="1"
                      disabled={isSubmitting}
                    />
                    {errors.learning_rate && (
                      <p className="mt-1 text-sm text-red-600">
                        {errors.learning_rate}
                      </p>
                    )}
                    <p className="mt-1 text-xs text-gray-500">
                      Scientific notation: {formData.learning_rate.toExponential(2)}
                    </p>
                  </div>
                </div>
              </div>

              {/* Info Box */}
              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                <div className="flex">
                  <svg
                    className="w-5 h-5 text-blue-600 mr-3 flex-shrink-0"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <div className="text-sm text-blue-800">
                    <p className="font-medium mb-1">Training Configuration</p>
                    <ul className="list-disc list-inside space-y-1">
                      <li>Model: Hybrid GNN + Transformer</li>
                      <li>Optimizer: AdamW with cosine annealing</li>
                      <li>Mixed Precision: FP16 enabled</li>
                      <li>Max VRAM: &lt; 8GB</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>

            {/* Footer */}
            <div className="bg-gray-50 px-6 py-4 border-t border-gray-200 flex justify-end gap-3">
              <Button
                type="button"
                onClick={handleClose}
                disabled={isSubmitting}
                variant="secondary"
              >
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={isSubmitting}
                variant="primary"
                className="flex items-center gap-2"
              >
                {isSubmitting ? (
                  <>
                    <Spinner size="sm" />
                    Starting...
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
                        d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"
                      />
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    Start Training
                  </>
                )}
              </Button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}
