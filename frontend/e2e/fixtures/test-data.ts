/**
 * Test data fixtures for E2E tests
 */

export const mockProject = {
  id: 'proj_test_123',
  name: 'test-project',
  language: 'python',
  status: 'uploaded',
  size_mb: 5.2,
  files_count: 10,
  created_at: '2024-01-15T10:30:00Z',
  updated_at: '2024-01-15T10:30:00Z',
}

export const mockAnalysisReport = {
  project_id: 'proj_test_123',
  analysis_id: 'analysis_test_456',
  status: 'completed',
  timestamp: '2024-01-15T10:45:00Z',
  duration: 42,
  summary: {
    total_files: 10,
    total_lines: 1000,
    total_errors: 5,
    critical: 1,
    high: 2,
    medium: 1,
    low: 1,
  },
  errors: [
    {
      id: 'err_1',
      type: 'syntax_error',
      severity: 'critical',
      message: 'Undefined variable "x"',
      file: 'main.py',
      line: 10,
      column: 5,
      confidence: 0.95,
      explanation: 'Variable x is used but not defined',
    },
    {
      id: 'err_2',
      type: 'security',
      severity: 'high',
      message: 'Hardcoded credentials detected',
      file: 'config.py',
      line: 5,
      column: 1,
      confidence: 0.88,
      explanation: 'Credentials should not be hardcoded',
    },
  ],
  metrics: {
    code_quality_score: 75,
    maintainability_index: 68,
    complexity_average: 5.2,
  },
}

export const mockSettings = {
  general: {
    default_language: 'python',
    auto_delete_projects: false,
  },
  analysis: {
    confidence_threshold: 0.7,
    max_analysis_time: 300,
  },
  performance: {
    use_gpu: true,
    max_vram_usage: 8,
  },
  privacy: {
    offline_mode: false,
    encrypt_data: true,
  },
}

export const mockTrainingJob = {
  id: 'job_test_789',
  name: 'Test Training Job',
  status: 'running',
  started_at: '2024-01-15T10:00:00Z',
  total_epochs: 10,
  current_epoch: 5,
  progress: 50,
  metrics: {
    train_loss: 0.25,
    train_accuracy: 0.92,
    val_loss: 0.30,
    val_accuracy: 0.89,
    learning_rate: 0.001,
  },
}
