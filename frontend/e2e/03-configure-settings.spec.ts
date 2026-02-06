/**
 * E2E Test: Configure Settings
 * 
 * Critical user flow: Configure application settings
 * Requirements: 9, 10, 11 (Performance, UI, Security)
 */
import { test, expect } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('Configure Settings Flow', () => {
  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/settings')
  })

  test('should display settings page', async ({ page }) => {
    // Verify page title
    await expect(page.locator('h1')).toContainText('Settings')
    
    // Verify all settings sections are visible
    await expect(page.locator('text=General')).toBeVisible()
    await expect(page.locator('text=Analysis')).toBeVisible()
    await expect(page.locator('text=Performance')).toBeVisible()
    await expect(page.locator('text=Privacy & Security')).toBeVisible()
  })

  test('should load current settings', async ({ page }) => {
    // Verify general settings
    const languageSelect = page.locator('select[name="default_language"]')
    await expect(languageSelect).toHaveValue('python')
    
    // Verify analysis settings
    const thresholdInput = page.locator('input[name="confidence_threshold"]')
    await expect(thresholdInput).toHaveValue('0.7')
    
    // Verify performance settings
    const gpuToggle = page.locator('input[name="use_gpu"]')
    await expect(gpuToggle).toBeChecked()
    
    // Verify privacy settings
    const encryptToggle = page.locator('input[name="encrypt_data"]')
    await expect(encryptToggle).toBeChecked()
  })

  test('should update general settings', async ({ page }) => {
    // Change default language
    await page.selectOption('select[name="default_language"]', 'javascript')
    
    // Toggle auto-delete
    await page.click('input[name="auto_delete_projects"]')
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify success message
    await expect(page.locator('text=Settings saved successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should update analysis settings', async ({ page }) => {
    // Change confidence threshold
    const thresholdSlider = page.locator('input[name="confidence_threshold"]')
    await thresholdSlider.fill('0.8')
    
    // Verify value display
    await expect(page.locator('text=0.8')).toBeVisible()
    
    // Change max analysis time
    await page.fill('input[name="max_analysis_time"]', '600')
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify success
    await expect(page.locator('text=Settings saved successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should update performance settings', async ({ page }) => {
    // Toggle GPU usage
    await page.click('input[name="use_gpu"]')
    
    // Verify GPU is disabled
    await expect(page.locator('input[name="use_gpu"]')).not.toBeChecked()
    
    // Change max VRAM
    await page.fill('input[name="max_vram_usage"]', '4')
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify success
    await expect(page.locator('text=Settings saved successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should update privacy settings', async ({ page }) => {
    // Enable offline mode
    await page.click('input[name="offline_mode"]')
    
    // Verify offline mode is enabled
    await expect(page.locator('input[name="offline_mode"]')).toBeChecked()
    
    // Verify warning message
    await expect(page.locator('text=Offline mode will disable')).toBeVisible()
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify success
    await expect(page.locator('text=Settings saved successfully')).toBeVisible({ timeout: 5000 })
  })

  test('should validate confidence threshold range', async ({ page }) => {
    // Try to set invalid value (> 1)
    await page.fill('input[name="confidence_threshold"]', '1.5')
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify validation error
    await expect(page.locator('text=Must be between 0 and 1')).toBeVisible()
  })

  test('should validate max VRAM range', async ({ page }) => {
    // Try to set invalid value (> 8)
    await page.fill('input[name="max_vram_usage"]', '16')
    
    // Save settings
    await page.click('button:has-text("Save Changes")')
    
    // Verify validation error
    await expect(page.locator('text=Maximum 8 GB')).toBeVisible()
  })

  test('should reset settings to defaults', async ({ page }) => {
    // Change some settings
    await page.selectOption('select[name="default_language"]', 'javascript')
    await page.fill('input[name="confidence_threshold"]', '0.9')
    
    // Click reset button
    await page.click('button:has-text("Reset to Defaults")')
    
    // Confirm reset
    await page.click('button:has-text("Confirm")')
    
    // Verify settings are reset
    await expect(page.locator('select[name="default_language"]')).toHaveValue('python')
    await expect(page.locator('input[name="confidence_threshold"]')).toHaveValue('0.7')
  })

  test('should show unsaved changes warning', async ({ page }) => {
    // Change a setting
    await page.selectOption('select[name="default_language"]', 'javascript')
    
    // Try to navigate away
    await page.click('text=Projects')
    
    // Verify warning dialog
    await expect(page.locator('text=Unsaved changes')).toBeVisible()
    await expect(page.locator('text=Do you want to save')).toBeVisible()
  })

  test('should handle save error gracefully', async ({ page }) => {
    // Mock error response
    await page.route('**/api/v1/settings', async (route) => {
      if (route.request().method() === 'PUT') {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({
            error: {
              code: 'SERVER_ERROR',
              message: 'Failed to save settings',
            },
          }),
        })
      }
    })
    
    // Change a setting
    await page.selectOption('select[name="default_language"]', 'javascript')
    
    // Try to save
    await page.click('button:has-text("Save Changes")')
    
    // Verify error message
    await expect(page.locator('text=Failed to save settings')).toBeVisible({ timeout: 5000 })
  })

  test('should display GPU availability status', async ({ page }) => {
    // Verify GPU status indicator
    await expect(page.locator('[data-testid="gpu-status"]')).toBeVisible()
    
    // Should show available or not available
    const gpuStatus = page.locator('[data-testid="gpu-status"]')
    await expect(gpuStatus).toContainText(/Available|Not Available/)
  })

  test('should show VRAM usage indicator', async ({ page }) => {
    // Enable GPU
    const gpuToggle = page.locator('input[name="use_gpu"]')
    if (!(await gpuToggle.isChecked())) {
      await gpuToggle.click()
    }
    
    // Verify VRAM indicator
    await expect(page.locator('[data-testid="vram-indicator"]')).toBeVisible()
  })
})
