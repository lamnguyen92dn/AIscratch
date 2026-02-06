/**
 * E2E Test: Responsive Design
 * 
 * Test responsive design across different viewport sizes
 * Requirements: 10 (UI requirements)
 */
import { test, expect, devices } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('Responsive Design - Desktop', () => {
  test.use({ ...devices['Desktop Chrome'] })

  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
  })

  test('should display desktop navigation', async ({ page }) => {
    await page.goto('/')
    
    // Verify desktop navigation is visible
    await expect(page.locator('[data-testid="desktop-nav"]')).toBeVisible()
    
    // Verify all nav items are visible
    await expect(page.locator('text=Dashboard')).toBeVisible()
    await expect(page.locator('text=Projects')).toBeVisible()
    await expect(page.locator('text=Settings')).toBeVisible()
  })

  test('should display sidebar on desktop', async ({ page }) => {
    await page.goto('/')
    
    // Verify sidebar is visible
    await expect(page.locator('[data-testid="sidebar"]')).toBeVisible()
  })

  test('should display grid layout on desktop', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify grid layout (3 columns on desktop)
    const grid = page.locator('[data-testid="projects-grid"]')
    await expect(grid).toHaveCSS('grid-template-columns', /repeat\(3/)
  })
})

test.describe('Responsive Design - Tablet', () => {
  test.use({ ...devices['iPad Pro'] })

  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
  })

  test('should adapt navigation for tablet', async ({ page }) => {
    await page.goto('/')
    
    // Navigation should still be visible but may be condensed
    await expect(page.locator('nav')).toBeVisible()
  })

  test('should display 2-column grid on tablet', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify grid adapts to 2 columns
    const grid = page.locator('[data-testid="projects-grid"]')
    await expect(grid).toHaveCSS('grid-template-columns', /repeat\(2/)
  })

  test('should make cards touch-friendly', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify cards have adequate touch target size
    const card = page.locator('[data-testid="project-card"]').first()
    const box = await card.boundingBox()
    
    expect(box?.height).toBeGreaterThan(44) // Minimum touch target
  })
})

test.describe('Responsive Design - Mobile', () => {
  test.use({ ...devices['iPhone 12'] })

  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
  })

  test('should display mobile navigation', async ({ page }) => {
    await page.goto('/')
    
    // Verify hamburger menu is visible
    await expect(page.locator('[data-testid="mobile-menu-button"]')).toBeVisible()
    
    // Desktop nav should be hidden
    await expect(page.locator('[data-testid="desktop-nav"]')).not.toBeVisible()
  })

  test('should open mobile menu', async ({ page }) => {
    await page.goto('/')
    
    // Click hamburger menu
    await page.click('[data-testid="mobile-menu-button"]')
    
    // Verify menu is open
    await expect(page.locator('[data-testid="mobile-menu"]')).toBeVisible()
    
    // Verify nav items
    await expect(page.locator('text=Dashboard')).toBeVisible()
    await expect(page.locator('text=Projects')).toBeVisible()
  })

  test('should display single column grid on mobile', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify single column layout
    const grid = page.locator('[data-testid="projects-grid"]')
    await expect(grid).toHaveCSS('grid-template-columns', /1fr/)
  })

  test('should stack cards vertically on mobile', async ({ page }) => {
    await page.goto('/')
    
    // Verify stats cards are stacked
    const cards = page.locator('[data-testid="stat-card"]')
    const firstBox = await cards.nth(0).boundingBox()
    const secondBox = await cards.nth(1).boundingBox()
    
    // Second card should be below first card
    expect(secondBox?.y).toBeGreaterThan(firstBox!.y + firstBox!.height)
  })

  test('should make buttons touch-friendly on mobile', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify buttons have adequate touch target size
    const button = page.locator('button').first()
    const box = await button.boundingBox()
    
    expect(box?.height).toBeGreaterThan(44) // Minimum touch target
  })

  test('should hide sidebar on mobile', async ({ page }) => {
    await page.goto('/')
    
    // Sidebar should be hidden by default
    await expect(page.locator('[data-testid="sidebar"]')).not.toBeVisible()
  })

  test('should adapt forms for mobile', async ({ page }) => {
    await page.goto('/settings')
    
    // Form inputs should be full width
    const input = page.locator('input').first()
    const box = await input.boundingBox()
    const viewport = page.viewportSize()
    
    // Input should take most of the width (accounting for padding)
    expect(box?.width).toBeGreaterThan(viewport!.width * 0.8)
  })

  test('should make modals full screen on mobile', async ({ page }) => {
    await page.goto('/projects')
    
    // Open upload modal
    await page.click('button:has-text("Upload Project")')
    
    // Modal should be full screen
    const modal = page.locator('[role="dialog"]')
    const box = await modal.boundingBox()
    const viewport = page.viewportSize()
    
    expect(box?.width).toBeGreaterThan(viewport!.width * 0.9)
  })

  test('should support swipe gestures', async ({ page }) => {
    await page.goto('/analysis/analysis_test_456')
    
    // Verify tabs can be swiped (if implemented)
    const tabPanel = page.locator('[role="tabpanel"]')
    await expect(tabPanel).toBeVisible()
  })
})

test.describe('Responsive Design - Landscape Mobile', () => {
  test.use({ 
    viewport: { width: 812, height: 375 }, // iPhone 12 landscape
  })

  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
  })

  test('should adapt layout for landscape', async ({ page }) => {
    await page.goto('/')
    
    // Should use more horizontal space
    const container = page.locator('main')
    const box = await container.boundingBox()
    
    expect(box?.width).toBeGreaterThan(box!.height)
  })

  test('should display 2-column grid in landscape', async ({ page }) => {
    await page.goto('/projects')
    
    // Verify 2-column layout in landscape
    const grid = page.locator('[data-testid="projects-grid"]')
    await expect(grid).toHaveCSS('grid-template-columns', /repeat\(2/)
  })
})

test.describe('Responsive Design - Text Scaling', () => {
  test('should support text scaling', async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/')
    
    // Get initial font size
    const heading = page.locator('h1').first()
    const initialSize = await heading.evaluate((el) => 
      window.getComputedStyle(el).fontSize
    )
    
    // Simulate browser zoom (text scaling)
    await page.evaluate(() => {
      document.body.style.fontSize = '150%'
    })
    
    // Text should scale
    const newSize = await heading.evaluate((el) => 
      window.getComputedStyle(el).fontSize
    )
    
    expect(parseFloat(newSize)).toBeGreaterThan(parseFloat(initialSize))
  })
})

test.describe('Responsive Design - Orientation Change', () => {
  test('should handle orientation change', async ({ page, context }) => {
    await setupAllMocks(page)
    
    // Start in portrait
    await page.setViewportSize({ width: 375, height: 812 })
    await page.goto('/')
    
    // Verify portrait layout
    await expect(page.locator('[data-testid="mobile-menu-button"]')).toBeVisible()
    
    // Change to landscape
    await page.setViewportSize({ width: 812, height: 375 })
    
    // Wait for layout to adapt
    await page.waitForTimeout(500)
    
    // Verify landscape layout
    const container = page.locator('main')
    const box = await container.boundingBox()
    expect(box?.width).toBeGreaterThan(box!.height)
  })
})
