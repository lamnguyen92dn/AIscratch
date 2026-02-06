# End-to-End (E2E) Tests

This directory contains Playwright E2E tests for the AI Code Analyzer frontend application.

## Overview

The E2E tests cover critical user flows and ensure the application works correctly from the user's perspective. Tests are organized by feature and user flow.

## Test Structure

```
e2e/
├── fixtures/           # Test data and fixtures
│   └── test-data.ts   # Mock data for tests
├── helpers/           # Helper functions and utilities
│   └── api-mocks.ts   # API mocking helpers
├── 01-upload-and-analyze.spec.ts      # Upload and analysis flow
├── 02-view-analysis-report.spec.ts    # Report viewing and interaction
├── 03-configure-settings.spec.ts      # Settings configuration
├── 04-manage-models.spec.ts           # Model management and training
├── 05-responsive-design.spec.ts       # Responsive design tests
└── README.md          # This file
```

## Test Coverage

### 1. Upload and Analyze Flow (`01-upload-and-analyze.spec.ts`)
- Navigate to project management
- Upload project files
- Start analysis
- Monitor progress
- Handle errors
- Cancel analysis

**Requirements Covered:** 1, 2, 3, 9, 10

### 2. View Analysis Report (`02-view-analysis-report.spec.ts`)
- Display report metadata
- Show severity summary
- List and filter errors
- Search and sort errors
- View error details
- Display quality metrics
- Export reports (PDF, JSON)
- Share reports

**Requirements Covered:** 3, 4, 5, 10

### 3. Configure Settings (`03-configure-settings.spec.ts`)
- Load current settings
- Update general settings
- Configure analysis parameters
- Adjust performance settings
- Manage privacy settings
- Validate input
- Reset to defaults
- Handle save errors

**Requirements Covered:** 9, 10, 11

### 4. Manage Models (`04-manage-models.spec.ts`)
- View current model
- Display version history
- Update model
- Rollback to previous version
- View performance metrics
- Start training jobs
- Monitor training progress
- View training curves
- Cancel training
- Validate configuration

**Requirements Covered:** 6, 7, 8, 10

### 5. Responsive Design (`05-responsive-design.spec.ts`)
- Desktop layout (1920x1080)
- Tablet layout (iPad Pro)
- Mobile layout (iPhone 12)
- Landscape orientation
- Touch-friendly targets
- Text scaling
- Orientation changes

**Requirements Covered:** 10

## Running Tests

### Prerequisites

1. Install dependencies:
```bash
npm install
```

2. Install Playwright browsers:
```bash
npx playwright install
```

### Run All Tests

```bash
# Run all E2E tests
npm run test:e2e

# Run tests in headed mode (see browser)
npm run test:e2e:headed

# Run tests in UI mode (interactive)
npm run test:e2e:ui

# Run tests in debug mode
npm run test:e2e:debug
```

### Run Specific Tests

```bash
# Run a specific test file
npx playwright test e2e/01-upload-and-analyze.spec.ts

# Run tests matching a pattern
npx playwright test --grep "upload"

# Run tests in a specific browser
npx playwright test --project=chromium
npx playwright test --project=firefox
npx playwright test --project=webkit
```

### Run Tests on Specific Devices

```bash
# Run on mobile
npx playwright test --project="Mobile Chrome"
npx playwright test --project="Mobile Safari"

# Run on tablet
npx playwright test --project="iPad Pro"
```

## Viewing Test Results

### HTML Report

After running tests, view the HTML report:

```bash
npx playwright show-report
```

The report includes:
- Test results summary
- Screenshots of failures
- Videos of failed tests
- Trace files for debugging

### Trace Viewer

For failed tests, view the trace:

```bash
npx playwright show-trace playwright-report/trace.zip
```

## Writing New Tests

### Test Structure

```typescript
import { test, expect } from '@playwright/test'
import { setupAllMocks } from './helpers/api-mocks'

test.describe('Feature Name', () => {
  test.beforeEach(async ({ page }) => {
    await setupAllMocks(page)
    await page.goto('/your-page')
  })

  test('should do something', async ({ page }) => {
    // Arrange
    await page.click('button:has-text("Click Me")')
    
    // Act
    await page.fill('input[name="field"]', 'value')
    await page.click('button:has-text("Submit")')
    
    // Assert
    await expect(page.locator('text=Success')).toBeVisible()
  })
})
```

### Best Practices

1. **Use Data Test IDs**: Prefer `data-testid` attributes over CSS selectors
   ```typescript
   await page.click('[data-testid="submit-button"]')
   ```

2. **Wait for Elements**: Use Playwright's auto-waiting
   ```typescript
   await expect(page.locator('text=Success')).toBeVisible()
   ```

3. **Mock API Calls**: Use the API mocking helpers
   ```typescript
   await setupAllMocks(page)
   ```

4. **Test User Flows**: Focus on complete user journeys, not individual components

5. **Handle Async Operations**: Wait for network requests and state changes
   ```typescript
   await page.waitForResponse('**/api/v1/projects')
   ```

6. **Use Descriptive Names**: Test names should describe the behavior
   ```typescript
   test('should display error message when upload fails', ...)
   ```

7. **Clean Up**: Use `beforeEach` and `afterEach` for setup/teardown

8. **Test Error Cases**: Include negative test cases

## CI/CD Integration

### GitHub Actions

The tests run automatically on:
- Pull requests
- Pushes to main branch
- Scheduled runs (nightly)

Configuration in `.github/workflows/e2e-tests.yml`

### Running in CI

```yaml
- name: Install dependencies
  run: npm ci

- name: Install Playwright browsers
  run: npx playwright install --with-deps

- name: Run E2E tests
  run: npm run test:e2e

- name: Upload test results
  if: always()
  uses: actions/upload-artifact@v3
  with:
    name: playwright-report
    path: playwright-report/
```

## Debugging Tests

### Debug Mode

Run tests in debug mode with Playwright Inspector:

```bash
npm run test:e2e:debug
```

### Headed Mode

See the browser while tests run:

```bash
npm run test:e2e:headed
```

### Slow Motion

Run tests in slow motion:

```bash
npx playwright test --slow-mo=1000
```

### Screenshots

Take screenshots during test execution:

```typescript
await page.screenshot({ path: 'screenshot.png' })
```

### Console Logs

View console logs from the page:

```typescript
page.on('console', msg => console.log(msg.text()))
```

## Performance Testing

### Lighthouse Integration

Run Lighthouse audits:

```bash
npx playwright test --project=lighthouse
```

### Network Throttling

Simulate slow networks:

```typescript
await page.route('**/*', route => {
  setTimeout(() => route.continue(), 1000)
})
```

## Accessibility Testing

### Axe Integration

Run accessibility tests:

```typescript
import { injectAxe, checkA11y } from 'axe-playwright'

test('should be accessible', async ({ page }) => {
  await page.goto('/')
  await injectAxe(page)
  await checkA11y(page)
})
```

## Visual Regression Testing

### Screenshot Comparison

Compare screenshots:

```typescript
await expect(page).toHaveScreenshot('homepage.png')
```

## Troubleshooting

### Common Issues

1. **Tests timing out**
   - Increase timeout: `test.setTimeout(60000)`
   - Check if dev server is running
   - Verify API mocks are set up

2. **Element not found**
   - Use `await expect().toBeVisible()` instead of direct clicks
   - Check if element is in viewport
   - Verify selector is correct

3. **Flaky tests**
   - Add explicit waits for network requests
   - Use `waitForLoadState('networkidle')`
   - Avoid hard-coded timeouts

4. **Browser not launching**
   - Reinstall browsers: `npx playwright install --force`
   - Check system dependencies

## Resources

- [Playwright Documentation](https://playwright.dev)
- [Best Practices](https://playwright.dev/docs/best-practices)
- [API Reference](https://playwright.dev/docs/api/class-playwright)
- [Selectors Guide](https://playwright.dev/docs/selectors)
