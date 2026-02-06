/**
 * E2E Test: Upload Project and Analyze
 * 
 * Critical user flow: Upload a project and run analysis
 * Requirements: All requirements (1-11)
 */
import { test, expect } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('Upload Project and Analyze Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Setup API mocks
    await setupAllMocks(page)
    
    // Navigate to the application
    await page.goto('/')
  })

  test('should navigate to project management page', async ({ page }) => {
    // Click on Projects navigation
    await page.click('text=Projects')
    
    // Verify URL
    await expect(page).toHaveURL(/.*projects/)
    
    // Verify page title
    await expect(page.locator('h1')).toContainText('Projects')
  })

  test('should open upload modal', async ({ page }) => {
    await page.goto('/projects')
    
    // Click upload button
    await page.click('button:has-text("Upload Project")')
    
    // Verify modal is visible
    await expect(page.locator('[role="dialog"]')).toBeVisible()
    await expect(page.locator('text=Upload Project')).toBeVisible()
  })

  test('should upload a project file', async ({ page }) => {
    await page.goto('/projects')
    
    // Open upload modal
    await page.click('button:has-text("Upload Project")')
    
    // Create a mock file
    const fileContent = 'print("Hello World")'
    const buffer = Buffer.from(fileContent)
    
    // Upload file
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles({
      name: 'test-project.zip',
      mimeType: 'application/zip',
      buffer,
    })
    
    // Verify file name is displayed
    await expect(page.locator('text=test-project.zip')).toBeVisible()
    
    // Click upload button
    await page.click('button:has-text("Upload")')
    
    // Wait for success message
    await expect(page.locator('text=uploaded successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should start analysis on uploaded project', async ({ page }) => {
    await page.goto('/projects')
    
    // Find project card
    const projectCard = page.locator('[data-testid="project-card"]').first()
    await expect(projectCard).toBeVisible()
    
    // Click analyze button
    await projectCard.locator('button:has-text("Analyze")').click()
    
    // Verify analysis started
    await expect(page.locator('text=Analysis started')).toBeVisible({ timeout: 5000 })
  })

  test('should show analysis progress', async ({ page }) => {
    await page.goto('/projects')
    
    // Start analysis
    const projectCard = page.locator('[data-testid="project-card"]').first()
    await projectCard.locator('button:has-text("Analyze")').click()
    
    // Wait for progress modal
    await expect(page.locator('[data-testid="progress-modal"]')).toBeVisible({ timeout: 5000 })
    
    // Verify progress bar exists
    await expect(page.locator('[role="progressbar"]')).toBeVisible()
    
    // Verify progress percentage
    await expect(page.locator('text=%')).toBeVisible()
  })

  test('should complete full upload and analyze workflow', async ({ page }) => {
    await page.goto('/projects')
    
    // Step 1: Upload project
    await page.click('button:has-text("Upload Project")')
    
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles({
      name: 'test-project.zip',
      mimeType: 'application/zip',
      buffer: Buffer.from('test content'),
    })
    
    await page.click('button:has-text("Upload")')
    await expect(page.locator('text=uploaded successfully')).toBeVisible({ timeout: 5000 })
    
    // Step 2: Start analysis
    await page.click('button:has-text("Analyze")').first()
    await expect(page.locator('text=Analysis started')).toBeVisible({ timeout: 5000 })
    
    // Step 3: Wait for completion (mocked)
    await page.waitForTimeout(1000)
    
    // Step 4: Navigate to report
    await page.click('button:has-text("View Report")').first()
    
    // Verify we're on the report page
    await expect(page).toHaveURL(/.*analysis\/.*/)
    await expect(page.locator('h1')).toContainText('Analysis Report')
  })

  test('should handle upload errors gracefully', async ({ page }) => {
    // Mock error response
    await page.route('**/api/v1/projects/upload', async (route) => {
      await route.fulfill({
        status: 400,
        contentType: 'application/json',
        body: JSON.stringify({
          error: {
            code: 'INVALID_FILE',
            message: 'File is too large',
          },
        }),
      })
    })
    
    await page.goto('/projects')
    
    // Try to upload
    await page.click('button:has-text("Upload Project")')
    
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles({
      name: 'large-project.zip',
      mimeType: 'application/zip',
      buffer: Buffer.from('test content'),
    })
    
    await page.click('button:has-text("Upload")')
    
    // Verify error message
    await expect(page.locator('text=File is too large')).toBeVisible({ timeout: 5000 })
  })

  test('should cancel analysis', async ({ page }) => {
    await page.goto('/projects')
    
    // Start analysis
    await page.click('button:has-text("Analyze")').first()
    await expect(page.locator('[data-testid="progress-modal"]')).toBeVisible({ timeout: 5000 })
    
    // Click cancel button
    await page.click('button:has-text("Cancel")')
    
    // Verify cancellation
    await expect(page.locator('text=Analysis cancelled')).toBeVisible({ timeout: 5000 })
  })
})
