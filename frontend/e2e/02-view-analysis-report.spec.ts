/**
 * E2E Test: View Analysis Report
 * 
 * Critical user flow: View and interact with analysis reports
 * Requirements: 3, 4, 5 (Error detection, severity classification, report generation)
 */
import { test, expect } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('View Analysis Report Flow', () => {
  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/analysis/analysis_test_456')
  })

  test('should display report header with metadata', async ({ page }) => {
    // Verify report title
    await expect(page.locator('h1')).toContainText('test-project')
    
    // Verify metadata
    await expect(page.locator('text=Analyzed:')).toBeVisible()
    await expect(page.locator('text=Duration:')).toBeVisible()
    await expect(page.locator('text=Files:')).toBeVisible()
  })

  test('should display severity summary cards', async ({ page }) => {
    // Verify all severity cards are visible
    await expect(page.locator('text=Critical')).toBeVisible()
    await expect(page.locator('text=High')).toBeVisible()
    await expect(page.locator('text=Medium')).toBeVisible()
    await expect(page.locator('text=Low')).toBeVisible()
    
    // Verify counts
    await expect(page.locator('[data-testid="critical-count"]')).toContainText('1')
    await expect(page.locator('[data-testid="high-count"]')).toContainText('2')
    await expect(page.locator('[data-testid="medium-count"]')).toContainText('1')
    await expect(page.locator('[data-testid="low-count"]')).toContainText('1')
  })

  test('should display error list', async ({ page }) => {
    // Click on Errors tab
    await page.click('button:has-text("Errors")')
    
    // Verify error list is visible
    await expect(page.locator('[data-testid="error-list"]')).toBeVisible()
    
    // Verify at least one error is displayed
    await expect(page.locator('[data-testid="error-item"]').first()).toBeVisible()
    
    // Verify error details
    await expect(page.locator('text=Undefined variable')).toBeVisible()
    await expect(page.locator('text=main.py')).toBeVisible()
  })

  test('should filter errors by severity', async ({ page }) => {
    await page.click('button:has-text("Errors")')
    
    // Open filter dropdown
    await page.click('button:has-text("Filter")')
    
    // Select Critical severity
    await page.click('text=Critical')
    
    // Verify only critical errors are shown
    const errorItems = page.locator('[data-testid="error-item"]')
    await expect(errorItems).toHaveCount(1)
    
    // Verify the error is critical
    await expect(errorItems.first().locator('[data-severity="critical"]')).toBeVisible()
  })

  test('should filter errors by confidence threshold', async ({ page }) => {
    await page.click('button:has-text("Errors")')
    
    // Open filter dropdown
    await page.click('button:has-text("Filter")')
    
    // Set confidence threshold
    const slider = page.locator('input[type="range"]')
    await slider.fill('0.9')
    
    // Verify high confidence errors are shown
    await expect(page.locator('text=95%')).toBeVisible()
  })

  test('should search errors', async ({ page }) => {
    await page.click('button:has-text("Errors")')
    
    // Type in search box
    await page.fill('input[placeholder*="Search"]', 'undefined')
    
    // Verify filtered results
    await expect(page.locator('text=Undefined variable')).toBeVisible()
    await expect(page.locator('text=Hardcoded credentials')).not.toBeVisible()
  })

  test('should sort errors by confidence', async ({ page }) => {
    await page.click('button:has-text("Errors")')
    
    // Click sort dropdown
    await page.click('button:has-text("Sort")')
    
    // Select confidence sort
    await page.click('text=Confidence')
    
    // Verify errors are sorted (highest confidence first)
    const firstError = page.locator('[data-testid="error-item"]').first()
    await expect(firstError.locator('text=95%')).toBeVisible()
  })

  test('should expand error details', async ({ page }) => {
    await page.click('button:has-text("Errors")')
    
    // Click on first error
    const firstError = page.locator('[data-testid="error-item"]').first()
    await firstError.click()
    
    // Verify expanded details
    await expect(page.locator('text=Explanation')).toBeVisible()
    await expect(page.locator('text=Variable x is used but not defined')).toBeVisible()
    
    // Verify code snippet
    await expect(page.locator('[data-testid="code-snippet"]')).toBeVisible()
  })

  test('should display quality metrics tab', async ({ page }) => {
    // Click on Quality Metrics tab
    await page.click('button:has-text("Quality Metrics")')
    
    // Verify metrics are displayed
    await expect(page.locator('text=Code Quality Score')).toBeVisible()
    await expect(page.locator('text=75')).toBeVisible()
    
    await expect(page.locator('text=Maintainability Index')).toBeVisible()
    await expect(page.locator('text=68')).toBeVisible()
    
    await expect(page.locator('text=Complexity Average')).toBeVisible()
    await expect(page.locator('text=5.2')).toBeVisible()
  })

  test('should display file analysis tab', async ({ page }) => {
    // Click on File Analysis tab
    await page.click('button:has-text("File Analysis")')
    
    // Verify file list is visible
    await expect(page.locator('[data-testid="file-list"]')).toBeVisible()
    
    // Verify file items
    await expect(page.locator('text=main.py')).toBeVisible()
    await expect(page.locator('text=config.py')).toBeVisible()
  })

  test('should display timeline tab', async ({ page }) => {
    // Click on Timeline tab
    await page.click('button:has-text("Timeline")')
    
    // Verify timeline is visible
    await expect(page.locator('[data-testid="timeline"]')).toBeVisible()
    
    // Verify timeline events
    await expect(page.locator('text=Analysis started')).toBeVisible()
    await expect(page.locator('text=Analysis completed')).toBeVisible()
  })

  test('should export report as PDF', async ({ page }) => {
    // Click export button
    await page.click('button:has-text("Export PDF")')
    
    // Wait for download
    const downloadPromise = page.waitForEvent('download')
    const download = await downloadPromise
    
    // Verify download
    expect(download.suggestedFilename()).toContain('.pdf')
  })

  test('should export report as JSON', async ({ page }) => {
    // Click export dropdown
    await page.click('button:has-text("Export")')
    
    // Select JSON export
    await page.click('text=JSON')
    
    // Wait for download
    const downloadPromise = page.waitForEvent('download')
    const download = await downloadPromise
    
    // Verify download
    expect(download.suggestedFilename()).toContain('.json')
  })

  test('should share report', async ({ page }) => {
    // Click share button
    await page.click('button:has-text("Share")')
    
    // Verify share modal
    await expect(page.locator('[role="dialog"]')).toBeVisible()
    await expect(page.locator('text=Share Report')).toBeVisible()
    
    // Verify share link
    await expect(page.locator('input[readonly]')).toBeVisible()
  })

  test('should navigate back to projects', async ({ page }) => {
    // Click back button
    await page.click('button:has-text("Back to Projects")')
    
    // Verify navigation
    await expect(page).toHaveURL(/.*projects/)
  })

  test('should handle report loading error', async ({ page }) => {
    // Mock error response
    await page.route('**/api/v1/projects/*/report', async (route) => {
      await route.fulfill({
        status: 404,
        contentType: 'application/json',
        body: JSON.stringify({
          error: {
            code: 'NOT_FOUND',
            message: 'Report not found',
          },
        }),
      })
    })
    
    await page.goto('/analysis/invalid_id')
    
    // Verify error message
    await expect(page.locator('text=Report not found')).toBeVisible()
  })
})
