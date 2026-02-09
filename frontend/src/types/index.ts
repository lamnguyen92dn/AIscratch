// Project types
export interface Project {
  id: string
  name: string
  language: string
  status: 'uploaded' | 'analyzing' | 'completed' | 'failed'
  size_mb: number
  files_count: number
  created_at: string
  updated_at: string
}

export interface ProjectCreate {
  name: string
  language?: string
}

// Error types
export type ErrorSeverity = 'critical' | 'high' | 'medium' | 'low'

export interface DetectedError {
  id: string
  type: string
  severity: ErrorSeverity
  message: string
  file_path: string
  line_number: number
  column_number: number
  confidence: number
  explanation: string
  suggestion?: string
}

// Analysis types
export interface AnalysisReport {
  project_id: string
  analysis_id: string
  status: 'queued' | 'running' | 'completed' | 'failed'
  timestamp: string
  duration: number
  summary: {
    total_files: number
    total_lines: number
    total_errors: number
    critical: number
    high: number
    medium: number
    low: number
  }
  errors: DetectedError[]
  metrics: QualityMetrics
}

export interface QualityMetrics {
  error_density: number
  code_quality_score: number
  maintainability_index: number
  cyclomatic_complexity: number
}

// Settings types
export interface Settings {
  confidence_threshold: number
  max_analysis_time: number
  use_gpu: boolean
  max_vram_usage: number
  offline_mode: boolean
  encrypt_data: boolean
  auto_delete: boolean
}

// Model types
export interface ModelInfo {
  id: string
  version: string
  name?: string
  description?: string
  architecture?: string
  parameters_count?: number
  model_size_mb?: number
  accuracy: number
  precision?: number
  recall?: number
  f1_score?: number
  false_positive_rate: number
  vram_usage_gb: number
  inference_time_ms: number
  is_active: boolean
  is_production: boolean
  created_at: string
}

export interface TrainingJob {
  id: string
  name: string
  status: 'queued' | 'running' | 'completed' | 'failed' | 'cancelled'
  started_at: string
  completed_at?: string
  total_epochs: number
  current_epoch: number
  progress: number
  config: TrainingConfig
}

export interface TrainingConfig {
  dataset_size: number
  batch_size: number
  learning_rate: number
  epochs: number
  validation_split: number
}

export interface TrainingMetrics {
  epoch: number
  train_loss: number
  train_accuracy: number
  val_loss: number
  val_accuracy: number
  learning_rate: number
  progress: number
  time_remaining?: number
}

// Dataset types
export interface DatasetStats {
  total_samples: number
  quality_score: number
  last_updated: string
  samples_by_type: Record<string, number>
  samples_by_source: Record<string, number>
}

export interface DataSource {
  name: string
  type: string
  status: 'active' | 'inactive' | 'error'
  last_updated: string
  samples_collected: number
  error_rate: number
}

// WebSocket message types
export interface WSMessage {
  type: 'progress' | 'complete' | 'error' | 'training_progress'
  data: any
}

export interface ProgressUpdate {
  progress: number
  stage: string
  current_file?: string
  message?: string
}

// API Response types
export interface ApiResponse<T> {
  data: T
  message?: string
}

export interface ApiError {
  error: {
    code: string
    message: string
    details?: any[]
  }
}

export interface PaginatedResponse<T> {
  data: T[]
  pagination: {
    total: number
    skip: number
    limit: number
    has_more: boolean
  }
}
