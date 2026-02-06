/**
 * API mock helpers for E2E tests
 */
import { Page } from '@playwright/test'
import { mockProject, mockAnalysisReport, mockSettings, mockTrainingJob } from '../fixtures/test-data'

/**
 * Setup API mocks for project management
 */
export async function mockProjectAPIs(page: Page) {
  // Mock project list
  await page.route('**/api/v1/projects*', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          data: [mockProject],
          pagination: {
            total: 1,
            skip: 0,
            limit: 20,
            has_more: false,
          },
        }),
      })
    } else if (route.request().method() === 'POST') {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify(mockProject),
      })
    }
  })

  // Mock project upload
  await page.route('**/api/v1/projects/upload', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(mockProject),
    })
  })

  // Mock specific project
  await page.route('**/api/v1/projects/*', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockProject),
      })
    } else if (route.request().method() === 'DELETE') {
      await route.fulfill({
        status: 204,
      })
    }
  })
}

/**
 * Setup API mocks for analysis
 */
export async function mockAnalysisAPIs(page: Page) {
  // Mock start analysis
  await page.route('**/api/v1/projects/*/analyze', async (route) => {
    await route.fulfill({
      status: 202,
      contentType: 'application/json',
      body: JSON.stringify({
        analysis_id: 'analysis_test_456',
        project_id: 'proj_test_123',
        status: 'queued',
        estimated_duration: 45,
      }),
    })
  })

  // Mock analysis status
  await page.route('**/api/v1/analysis/*/status', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'completed',
        progress: 100,
      }),
    })
  })

  // Mock analysis report
  await page.route('**/api/v1/projects/*/report', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(mockAnalysisReport),
    })
  })

  // Mock report export
  await page.route('**/api/v1/reports/*/export/*', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/pdf',
      body: Buffer.from('Mock PDF content'),
    })
  })
}

/**
 * Setup API mocks for settings
 */
export async function mockSettingsAPIs(page: Page) {
  await page.route('**/api/v1/settings', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockSettings),
      })
    } else if (route.request().method() === 'PUT') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(mockSettings),
      })
    }
  })
}

/**
 * Setup API mocks for model management
 */
export async function mockModelAPIs(page: Page) {
  // Mock current model
  await page.route('**/api/v1/models/current', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 'model_v1',
        version: '1.0.0',
        accuracy: 0.95,
        fpr: 0.18,
        created_at: '2024-01-01T00:00:00Z',
      }),
    })
  })

  // Mock model versions
  await page.route('**/api/v1/models/versions', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        data: [
          {
            id: 'model_v1',
            version: '1.0.0',
            accuracy: 0.95,
            fpr: 0.18,
            created_at: '2024-01-01T00:00:00Z',
          },
        ],
      }),
    })
  })
}

/**
 * Setup API mocks for training
 */
export async function mockTrainingAPIs(page: Page) {
  // Mock training jobs list
  await page.route('**/api/v1/training/jobs*', async (route) => {
    if (route.request().method() === 'GET') {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          data: [mockTrainingJob],
        }),
      })
    } else if (route.request().method() === 'POST') {
      await route.fulfill({
        status: 201,
        contentType: 'application/json',
        body: JSON.stringify(mockTrainingJob),
      })
    }
  })

  // Mock specific training job
  await page.route('**/api/v1/training/jobs/*', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(mockTrainingJob),
    })
  })

  // Mock training metrics
  await page.route('**/api/v1/training/jobs/*/metrics', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        data: [
          {
            epoch: 1,
            train_loss: 0.5,
            train_accuracy: 0.8,
            val_loss: 0.55,
            val_accuracy: 0.78,
            learning_rate: 0.001,
          },
          {
            epoch: 2,
            train_loss: 0.4,
            train_accuracy: 0.85,
            val_loss: 0.45,
            val_accuracy: 0.83,
            learning_rate: 0.001,
          },
        ],
      }),
    })
  })
}

/**
 * Setup API mocks for statistics
 */
export async function mockStatisticsAPIs(page: Page) {
  await page.route('**/api/v1/stats/dashboard', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        total_projects: 10,
        total_errors: 42,
        avg_accuracy: 95.5,
        fpr: 18.2,
      }),
    })
  })
}

/**
 * Setup all API mocks
 */
export async function setupAllMocks(page: Page) {
  await mockProjectAPIs(page)
  await mockAnalysisAPIs(page)
  await mockSettingsAPIs(page)
  await mockModelAPIs(page)
  await mockTrainingAPIs(page)
  await mockStatisticsAPIs(page)
}
