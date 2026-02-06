# Contributing Guide

## Table of Contents

1. [Getting Started](#getting-started)
2. [Development Process](#development-process)
3. [Code Standards](#code-standards)
4. [Testing Requirements](#testing-requirements)
5. [Pull Request Process](#pull-request-process)
6. [Code Review Guidelines](#code-review-guidelines)
7. [Documentation](#documentation)
8. [Community Guidelines](#community-guidelines)

## Getting Started

### Prerequisites

Before contributing, ensure you have:

1. **Completed Development Setup:** Follow [DEVELOPMENT_SETUP.md](./DEVELOPMENT_SETUP.md)
2. **Read Architecture Documentation:** Understand the system in [ARCHITECTURE.md](./ARCHITECTURE.md)
3. **Reviewed Existing Code:** Familiarize yourself with the codebase
4. **Checked Open Issues:** Look for issues labeled `good-first-issue` or `help-wanted`

### Finding Something to Work On

1. **Browse Issues:** Check [GitHub Issues](https://github.com/your-org/ai-code-analyzer/issues)
2. **Check Project Board:** See our [Project Board](https://github.com/your-org/ai-code-analyzer/projects)
3. **Ask in Discussions:** Post in [GitHub Discussions](https://github.com/your-org/ai-code-analyzer/discussions)
4. **Propose New Features:** Create a feature request issue

### Claiming an Issue

1. Comment on the issue: "I'd like to work on this"
2. Wait for maintainer approval
3. Get assigned to the issue
4. Start working within 7 days or the issue may be reassigned

## Development Process

### 1. Fork and Clone

```bash
# Fork the repository on GitHub
# Then clone your fork
git clone https://github.com/YOUR_USERNAME/ai-code-analyzer.git
cd ai-code-analyzer

# Add upstream remote
git remote add upstream https://github.com/your-org/ai-code-analyzer.git
```

### 2. Create a Branch

Use descriptive branch names following this pattern:

```bash
# Feature branches
git checkout -b feature/add-rust-parser

# Bug fix branches
git checkout -b fix/memory-leak-in-parser

# Documentation branches
git checkout -b docs/update-api-guide

# Refactoring branches
git checkout -b refactor/simplify-detector-logic
```

### 3. Make Changes

Follow our [Code Standards](#code-standards) and write tests for your changes.

### 4. Commit Your Changes

We follow [Conventional Commits](https://www.conventionalcommits.org/):

```bash
# Format: <type>(<scope>): <description>

# Types:
# - feat: New feature
# - fix: Bug fix
# - docs: Documentation changes
# - style: Code style changes (formatting, etc.)
# - refactor: Code refactoring
# - test: Adding or updating tests
# - chore: Maintenance tasks

# Examples:
git commit -m "feat(parser): add Rust language support"
git commit -m "fix(detector): resolve memory leak in AST processing"
git commit -m "docs(api): update analysis endpoint documentation"
git commit -m "test(parser): add property tests for Python parser"
```

**Commit Message Guidelines:**

- Use present tense ("add feature" not "added feature")
- Use imperative mood ("move cursor to..." not "moves cursor to...")
- Limit first line to 72 characters
- Reference issues: "fixes #123" or "closes #456"
- Add detailed description for complex changes

### 5. Keep Your Branch Updated

```bash
# Fetch latest changes from upstream
git fetch upstream

# Rebase your branch on upstream/main
git rebase upstream/main

# Force push to your fork (if already pushed)
git push origin feature/your-feature --force-with-lease
```

### 6. Push and Create Pull Request

```bash
# Push to your fork
git push origin feature/your-feature

# Create pull request on GitHub
```

## Code Standards

### Python (Backend)

#### Style Guide

Follow [PEP 8](https://pep8.org/) with these specifics:

```python
# Use Black formatter (88 character line length)
black src/

# Use Pylint (minimum score: 8.0/10)
pylint src/

# Use mypy for type checking
mypy src/
```

#### Code Structure

```python
"""Module docstring explaining purpose."""

import os  # Standard library
from typing import List, Optional  # Standard library types

import torch  # Third-party
from fastapi import FastAPI  # Third-party

from src.models.project import Project  # Local imports


class ProjectLoader:
    """Class docstring explaining purpose.
    
    Attributes:
        max_size: Maximum project size in MB
        supported_extensions: Set of supported file extensions
    """
    
    def __init__(self, max_size: int = 1024):
        """Initialize ProjectLoader.
        
        Args:
            max_size: Maximum project size in MB
        """
        self.max_size = max_size
        self.supported_extensions = {'.py', '.js', '.ts'}
    
    def load_project(self, path: str) -> Project:
        """Load project from path.
        
        Args:
            path: Path to project directory or ZIP file
            
        Returns:
            Project object with loaded files
            
        Raises:
            ProjectTooLargeError: If project exceeds max_size
            InvalidProjectError: If project structure is invalid
        """
        # Implementation
        pass
    
    def _validate_size(self, size: int) -> bool:
        """Private method for internal use."""
        return size <= self.max_size * 1024 * 1024
```

#### Type Hints

Always use type hints:

```python
# Good
def analyze_code(code: str, language: str) -> List[DetectedError]:
    pass

# Bad
def analyze_code(code, language):
    pass

# Use Optional for nullable values
def get_error(error_id: str) -> Optional[DetectedError]:
    pass

# Use Union for multiple types
from typing import Union
def process_input(data: Union[str, bytes]) -> str:
    pass
```

#### Error Handling

```python
# Use specific exceptions
class ProjectTooLargeError(Exception):
    """Raised when project exceeds size limit."""
    pass

# Always log errors
import logging
logger = logging.getLogger(__name__)

try:
    result = process_file(file_path)
except FileNotFoundError as e:
    logger.error(f"File not found: {file_path}", exc_info=True)
    raise
except Exception as e:
    logger.exception(f"Unexpected error: {e}")
    raise ProcessingError(f"Failed to process: {e}") from e
```

### TypeScript/React (Frontend)

#### Style Guide

```bash
# Use ESLint
npm run lint

# Use Prettier
npm run format
```

#### Component Structure

```typescript
import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'

import { Card } from '@/components/ui/Card'
import { useAnalysisReport } from '@/hooks/useAnalysisReport'
import type { AnalysisReport } from '@/types'

/**
 * Props for Dashboard component
 */
interface DashboardProps {
  projectId: string
  onAnalysisComplete?: (report: AnalysisReport) => void
}

/**
 * Dashboard component displays project analysis overview
 */
export const Dashboard = ({ projectId, onAnalysisComplete }: DashboardProps) => {
  // Hooks
  const [isLoading, setIsLoading] = useState(false)
  const { data: report } = useAnalysisReport(projectId)
  
  // Effects
  useEffect(() => {
    if (report) {
      onAnalysisComplete?.(report)
    }
  }, [report, onAnalysisComplete])
  
  // Handlers
  const handleRefresh = () => {
    setIsLoading(true)
    // Implementation
  }
  
  // Early return for loading state
  if (isLoading) {
    return <LoadingSpinner />
  }
  
  // Render
  return (
    <div className="dashboard">
      {/* Component JSX */}
    </div>
  )
}
```

#### Type Definitions

```typescript
// Use interfaces for objects
interface Project {
  id: string
  name: string
  createdAt: Date
}

// Use type for unions
type Status = 'pending' | 'analyzing' | 'completed' | 'failed'

// Avoid 'any', use 'unknown' if needed
const parseData = (data: unknown): Project => {
  if (isProject(data)) {
    return data
  }
  throw new Error('Invalid project data')
}

// Type guard
function isProject(data: unknown): data is Project {
  return (
    typeof data === 'object' &&
    data !== null &&
    'id' in data &&
    'name' in data
  )
}
```

#### React Best Practices

```typescript
// Use functional components
const MyComponent = () => {
  return <div>Content</div>
}

// Destructure props
const ErrorCard = ({ error, onDismiss }: ErrorCardProps) => {
  // ...
}

// Use optional chaining
const errorCount = report?.errors?.length ?? 0

// Memoize expensive computations
const sortedErrors = useMemo(
  () => errors.sort((a, b) => b.confidence - a.confidence),
  [errors]
)

// Memoize callbacks
const handleClick = useCallback(() => {
  console.log('clicked')
}, [])
```

### General Principles

1. **Keep Functions Small:** Max 50 lines per function
2. **Avoid Deep Nesting:** Max 3 levels of indentation
3. **Use Meaningful Names:** No single letters except loop counters
4. **Write Self-Documenting Code:** Comments explain "why", not "what"
5. **Follow DRY:** Don't Repeat Yourself - extract common code
6. **SOLID Principles:** Single Responsibility, Open/Closed, etc.

## Testing Requirements

### Test Coverage

- **Minimum Coverage:** 80% overall
- **Critical Paths:** 95%+ coverage
- **New Code:** 100% coverage required

### Test Types

#### 1. Unit Tests

Test individual functions and classes:

```python
# backend/tests/unit/test_project_loader.py
import pytest
from src.core.project_loader import ProjectLoader

class TestProjectLoader:
    """Test ProjectLoader functionality."""
    
    @pytest.fixture
    def loader(self):
        """Create ProjectLoader instance."""
        return ProjectLoader()
    
    def test_load_zip_project_success(self, loader, tmp_path):
        """Test loading valid ZIP project."""
        # Arrange
        zip_path = tmp_path / "project.zip"
        create_test_zip(zip_path)
        
        # Act
        project = loader.load_zip_project(str(zip_path))
        
        # Assert
        assert isinstance(project, ProjectStructure)
        assert len(project.files) > 0
```

#### 2. Property-Based Tests

Test universal properties:

```python
from hypothesis import given, strategies as st

class TestCodeParser:
    @given(
        code=st.text(min_size=1, max_size=1000),
        language=st.sampled_from(['python', 'javascript'])
    )
    def test_parse_always_returns_ast(self, code, language):
        """Property: Valid code always produces AST."""
        parser = CodeParser()
        
        try:
            ast = parser.parse(code, language)
            assert ast is not None
        except SyntaxError:
            # Syntax errors are expected for invalid code
            pass
```

#### 3. Integration Tests

Test component interactions:

```python
# backend/tests/integration/test_analysis_workflow.py
def test_full_analysis_workflow():
    """Test complete analysis from upload to report."""
    # Upload project
    response = client.post("/api/projects/upload", files={"file": test_zip})
    project_id = response.json()["project_id"]
    
    # Start analysis
    response = client.post(f"/api/analysis/start", json={"project_id": project_id})
    analysis_id = response.json()["analysis_id"]
    
    # Wait for completion
    wait_for_analysis(analysis_id)
    
    # Get report
    response = client.get(f"/api/analysis/{analysis_id}/report")
    assert response.status_code == 200
    assert "errors" in response.json()
```

#### 4. E2E Tests

Test user workflows:

```typescript
// frontend/e2e/01-upload-and-analyze.spec.ts
import { test, expect } from '@playwright/test'

test('user can upload and analyze project', async ({ page }) => {
  // Navigate to app
  await page.goto('http://localhost:3000')
  
  // Upload project
  await page.click('text=Upload Project')
  await page.setInputFiles('input[type="file"]', 'test-project.zip')
  await page.click('text=Analyze')
  
  // Wait for analysis
  await page.waitForSelector('text=Analysis Complete')
  
  // Verify results
  await expect(page.locator('.error-count')).toBeVisible()
})
```

### Running Tests

```bash
# Backend unit tests
cd backend
pytest tests/unit/

# Backend integration tests
pytest tests/integration/

# Backend with coverage
pytest --cov=src --cov-report=html

# Frontend unit tests
cd frontend
npm test

# Frontend E2E tests
npm run test:e2e

# All tests
npm run test:all
```

### Test Guidelines

1. **Test Behavior, Not Implementation:** Focus on what, not how
2. **One Assertion Per Test:** Keep tests focused
3. **Use Descriptive Names:** `test_load_zip_project_raises_error_when_too_large`
4. **Arrange-Act-Assert Pattern:** Structure tests clearly
5. **Use Fixtures:** Share test setup code
6. **Mock External Dependencies:** Don't call real APIs in tests
7. **Test Edge Cases:** Empty inputs, boundary values, errors

## Pull Request Process

### Before Submitting

- [ ] Code follows style guidelines
- [ ] All tests pass locally
- [ ] New tests added for new features
- [ ] Documentation updated
- [ ] Commit messages follow conventions
- [ ] Branch is up to date with main

### PR Template

When creating a PR, include:

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Related Issues
Fixes #123
Closes #456

## Changes Made
- Added Rust parser support
- Updated documentation
- Added unit tests

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] E2E tests pass
- [ ] Manual testing completed

## Screenshots (if applicable)
[Add screenshots for UI changes]

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex code
- [ ] Documentation updated
- [ ] No new warnings generated
- [ ] Tests added/updated
- [ ] All tests pass
```

### PR Size Guidelines

- **Small:** <200 lines changed (preferred)
- **Medium:** 200-500 lines changed
- **Large:** >500 lines changed (split if possible)

Large PRs should be split into smaller, logical commits.

### Review Process

1. **Automated Checks:** CI/CD runs tests and linters
2. **Code Review:** At least one maintainer reviews
3. **Address Feedback:** Make requested changes
4. **Approval:** Maintainer approves PR
5. **Merge:** Maintainer merges to main

### Addressing Review Comments

```bash
# Make changes based on feedback
git add .
git commit -m "fix: address review comments"

# Push changes
git push origin feature/your-feature

# PR automatically updates
```

## Code Review Guidelines

### For Authors

1. **Keep PRs Small:** Easier to review
2. **Write Clear Descriptions:** Explain what and why
3. **Respond Promptly:** Address feedback quickly
4. **Be Open to Feedback:** Reviews improve code quality
5. **Test Thoroughly:** Don't rely on reviewers to find bugs

### For Reviewers

1. **Be Respectful:** Constructive, not critical
2. **Explain Reasoning:** Why changes are needed
3. **Suggest Solutions:** Don't just point out problems
4. **Approve Quickly:** Don't block unnecessarily
5. **Focus on Important Issues:** Don't nitpick style

### Review Checklist

- [ ] Code is readable and maintainable
- [ ] Logic is correct and efficient
- [ ] Error handling is appropriate
- [ ] Tests are comprehensive
- [ ] Documentation is clear
- [ ] No security vulnerabilities
- [ ] Performance is acceptable
- [ ] Follows project conventions

## Documentation

### Code Documentation

#### Python Docstrings

```python
def analyze_project(project_path: str, config: AnalysisConfig) -> AnalysisReport:
    """Analyze a code project for errors and quality issues.
    
    This function performs a comprehensive analysis of the project,
    including syntax checking, semantic analysis, and security scanning.
    
    Args:
        project_path: Path to the project directory or ZIP file
        config: Analysis configuration with thresholds and options
        
    Returns:
        AnalysisReport containing detected errors, metrics, and recommendations
        
    Raises:
        ProjectTooLargeError: If project exceeds size limit
        InvalidProjectError: If project structure is invalid
        AnalysisTimeoutError: If analysis exceeds timeout
        
    Example:
        >>> config = AnalysisConfig(confidence_threshold=0.8)
        >>> report = analyze_project("/path/to/project", config)
        >>> print(f"Found {len(report.errors)} errors")
    """
    pass
```

#### TypeScript JSDoc

```typescript
/**
 * Analyze a code project for errors and quality issues
 * 
 * @param projectId - Unique identifier for the project
 * @param config - Analysis configuration options
 * @returns Promise resolving to analysis report
 * @throws {ProjectNotFoundError} If project doesn't exist
 * @throws {AnalysisError} If analysis fails
 * 
 * @example
 * ```typescript
 * const report = await analyzeProject('proj_123', {
 *   confidenceThreshold: 0.8
 * })
 * console.log(`Found ${report.errors.length} errors`)
 * ```
 */
async function analyzeProject(
  projectId: string,
  config: AnalysisConfig
): Promise<AnalysisReport> {
  // Implementation
}
```

### Documentation Files

Update relevant documentation:

- **README.md:** Project overview and quick start
- **ARCHITECTURE.md:** System design changes
- **API_DOCUMENTATION.md:** API endpoint changes
- **USER_MANUAL.md:** User-facing feature changes
- **CHANGELOG.md:** Version history

### Documentation Standards

1. **Keep It Current:** Update docs with code changes
2. **Be Clear:** Use simple language
3. **Add Examples:** Show how to use features
4. **Include Diagrams:** Visual aids help understanding
5. **Link Related Docs:** Cross-reference relevant sections

## Community Guidelines

### Code of Conduct

We follow the [Contributor Covenant Code of Conduct](https://www.contributor-covenant.org/):

1. **Be Respectful:** Treat everyone with respect
2. **Be Inclusive:** Welcome diverse perspectives
3. **Be Collaborative:** Work together constructively
4. **Be Professional:** Maintain professional conduct
5. **Be Patient:** Help newcomers learn

### Communication Channels

- **GitHub Issues:** Bug reports and feature requests
- **GitHub Discussions:** Questions and general discussion
- **Pull Requests:** Code review and feedback
- **Discord/Slack:** Real-time chat (if available)

### Getting Help

1. **Search First:** Check existing issues and docs
2. **Ask Clearly:** Provide context and details
3. **Be Patient:** Maintainers are volunteers
4. **Help Others:** Answer questions when you can

### Recognition

Contributors are recognized in:

- **CONTRIBUTORS.md:** List of all contributors
- **Release Notes:** Major contributions highlighted
- **GitHub Insights:** Contribution statistics

## Additional Resources

- [Architecture Overview](./ARCHITECTURE.md)
- [Development Setup](./DEVELOPMENT_SETUP.md)
- [API Documentation](../../backend/API_DOCUMENTATION.md)
- [Testing Strategy](../../.kiro/steering/testing.md)
- [Code Style Guide](../../.kiro/steering/coding-standards.md)

## Questions?

If you have questions not covered here:

1. Check [GitHub Discussions](https://github.com/your-org/ai-code-analyzer/discussions)
2. Create an issue with the `question` label
3. Ask in our community chat

Thank you for contributing to AI Code Analyzer! 🎉
