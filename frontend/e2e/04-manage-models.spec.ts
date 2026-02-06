/**
 * E2E Test: Manage Models
 * 
 * Critical user flow: Manage AI models and training
 * Requirements: 6, 7, 8 (Learning, Model building, Dataset)
 */
import { test, expect } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('Manage Models Flow', () => {
  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/model-config')
  })

  test('should display model configuration page', async ({ page }) => {
    // Verify page title
    await expect(page.locator('h1')).toContainText('Model Configuration')
    
    // Verify main sections
    await expect(page.locator('text=Current Model')).toBeVisible()
    await expect(page.locator('text=Training Configuration')).toBeVisible()
    await expect(page.locator('text=Performance Metrics')).toBeVisible()
    await expect(page.locator('text=Version History')).toBeVisible()
  })

  test('should display current model information', async ({ page }) => {
    // Verify model details
    await expect(page.locator('text=Version: 1.0.0')).toBeVisible()
    await expect(page.locator('text=Accuracy: 95%')).toBeVisible()
    await expect(page.locator('text=FPR: 18%')).toBeVisible()
  })

  test('should display model version history', async ({ page }) => {
    // Verify version list
    await expect(page.locator('[data-testid="version-list"]')).toBeVisible()
    
    // Verify at least one version
    await expect(page.locator('[data-testid="version-item"]').first()).toBeVisible()
  })

  test('should update model', async ({ page }) => {
    // Click update button
    await page.click('button:has-text("Update Model")')
    
    // Verify confirmation dialog
    await expect(page.locator('text=Update Model')).toBeVisible()
    await expect(page.locator('text=This will replace the current model')).toBeVisible()
    
    // Confirm update
    await page.click('button:has-text("Confirm")')
    
    // Verify success message
    await expect(page.locator('text=Model updated successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should rollback to previous model version', async ({ page }) => {
    // Click rollback button
    await page.click('button:has-text("Rollback")')
    
    // Select version from list
    await page.click('[data-testid="version-item"]').first()
    
    // Confirm rollback
    await page.click('button:has-text("Confirm Rollback")')
    
    // Verify success message
    await expect(page.locator('text=Model rolled back successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should display performance metrics chart', async ({ page }) => {
    // Verify chart is visible
    await expect(page.locator('[data-testid="metrics-chart"]')).toBeVisible()
    
    // Verify chart has data
    await expect(page.locator('svg')).toBeVisible()
  })

  test('should navigate to training dashboard', async ({ page }) => {
    // Click training tab or button
    await page.click('text=Training')
    
    // Verify navigation
    await expect(page).toHaveURL(/.*training/)
    await expect(page.locator('h1')).toContainText('Model Training')
  })
})

test.describe('Training Dashboard Flow', () => {
  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/training')
  })

  test('should display training dashboard', async ({ page }) => {
    // Verify page title
    await expect(page.locator('h1')).toContainText('Model Training')
    
    // Verify start training button
    await expect(page.locator('button:has-text("Start New Training")')).toBeVisible()
  })

  test('should display active training jobs', async ({ page }) => {
    // Verify training job cards
    await expect(page.locator('[data-testid="training-job-card"]').first()).toBeVisible()
    
    // Verify job details
    await expect(page.locator('text=Test Training Job')).toBeVisible()
    await expect(page.locator('text=running')).toBeVisible()
  })

  test('should show real-time training progress', async ({ page }) => {
    const jobCard = page.locator('[data-testid="training-job-card"]').first()
    
    // Verify progress bar
    await expect(jobCard.locator('[role="progressbar"]')).toBeVisible()
    
    // Verify progress percentage
    await expect(jobCard.locator('text=50%')).toBeVisible()
    
    // Verify epoch information
    await expect(jobCard.locator('text=Epoch 5 / 10')).toBeVisible()
  })

  test('should display training metrics', async ({ page }) => {
    const jobCard = page.locator('[data-testid="training-job-card"]').first()
    
    // Verify metrics
    await expect(jobCard.locator('text=Train Loss')).toBeVisible()
    await expect(jobCard.locator('text=Train Accuracy')).toBeVisible()
    await expect(jobCard.locator('text=Val Loss')).toBeVisible()
    await expect(jobCard.locator('text=Val Accuracy')).toBeVisible()
  })

  test('should open new training job modal', async ({ page }) => {
    // Click start training button
    await page.click('button:has-text("Start New Training")')
    
    // Verify modal
    await expect(page.locator('[role="dialog"]')).toBeVisible()
    await expect(page.locator('text=New Training Job')).toBeVisible()
  })

  test('should configure and start training job', async ({ page }) => {
    // Open modal
    await page.click('button:has-text("Start New Training")')
    
    // Fill in job name
    await page.fill('input[name="job_name"]', 'My Training Job')
    
    // Select dataset
    await page.selectOption('select[name="dataset"]', 'default')
    
    // Set epochs
    await page.fill('input[name="epochs"]', '20')
    
    // Set batch size
    await page.fill('input[name="batch_size"]', '32')
    
    // Set learning rate
    await page.fill('input[name="learning_rate"]', '0.001')
    
    // Start training
    await page.click('button:has-text("Start Training")')
    
    // Verify success
    await expect(page.locator('text=Training job started')).toBeVisible({ timeout: 5000 })
  })

  test('should open training details modal', async ({ page }) => {
    // Click on training job card
    await page.click('[data-testid="training-job-card"]').first()
    
    // Verify details modal
    await expect(page.locator('[role="dialog"]')).toBeVisible()
    await expect(page.locator('text=Training Job Details')).toBeVisible()
  })

  test('should display training curves in details', async ({ page }) => {
    // Open details
    await page.click('[data-testid="training-job-card"]').first()
    
    // Click metrics tab
    await page.click('button:has-text("Metrics")')
    
    // Verify charts
    await expect(page.locator('text=Loss Curves')).toBeVisible()
    await expect(page.locator('text=Accuracy Curves')).toBeVisible()
    await expect(page.locator('text=Learning Rate Schedule')).toBeVisible()
    
    // Verify SVG charts
    const charts = page.locator('svg')
    await expect(charts.first()).toBeVisible()
  })

  test('should display training configuration', async ({ page }) => {
    // Open details
    await page.click('[data-testid="training-job-card"]').first()
    
    // Click configuration tab
    await page.click('button:has-text("Configuration")')
    
    // Verify configuration details
    await expect(page.locator('text=Epochs')).toBeVisible()
    await expect(page.locator('text=Batch Size')).toBeVisible()
    await expect(page.locator('text=Learning Rate')).toBeVisible()
  })

  test('should display training logs', async ({ page }) => {
    // Open details
    await page.click('[data-testid="training-job-card"]').first()
    
    // Click logs tab
    await page.click('button:has-text("Logs")')
    
    // Verify logs container
    await expect(page.locator('[data-testid="training-logs"]')).toBeVisible()
  })

  test('should cancel training job', async ({ page }) => {
    // Open details
    await page.click('[data-testid="training-job-card"]').first()
    
    // Click cancel button
    await page.click('button:has-text("Cancel Training")')
    
    // Confirm cancellation
    await page.click('button:has-text("Confirm")')
    
    // Verify success
    await expect(page.locator('text=Training cancelled')).toBeVisible({ timeout: 5000 })
  })

  test('should display training history', async ({ page }) => {
    // Verify history table
    await expect(page.locator('text=Training History')).toBeVisible()
    await expect(page.locator('[data-testid="history-table"]')).toBeVisible()
  })

  test('should validate training configuration', async ({ page }) => {
    // Open modal
    await page.click('button:has-text("Start New Training")')
    
    // Try to submit without required fields
    await page.click('button:has-text("Start Training")')
    
    // Verify validation errors
    await expect(page.locator('text=Job name is required')).toBeVisible()
  })

  test('should handle training start error', async ({ page }) => {
    // Mock error response
    await page.route('**/api/v1/training/jobs', async (route) => {
      if (route.request().method() === 'POST') {
        await route.fulfill({
          status: 400,
          contentType: 'application/json',
          body: JSON.stringify({
            error: {
              code: 'INVALID_CONFIG',
              message: 'Invalid training configuration',
            },
          }),
        })
      }
    })
    
    // Open modal and try to start training
    await page.click('button:has-text("Start New Training")')
    await page.fill('input[name="job_name"]', 'Test Job')
    await page.click('button:has-text("Start Training")')
    
    // Verify error message
    await expect(page.locator('text=Invalid training configuration')).toBeVisible({ timeout: 5000 })
  })
})
