# Contributing to AI Code Analyzer

Thank you for your interest in contributing to AI Code Analyzer! This document provides guidelines and instructions for contributing.

## Code of Conduct

Please be respectful and constructive in all interactions.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone <your-fork-url>`
3. Create a feature branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Run tests and linting
6. Commit your changes
7. Push to your fork
8. Create a Pull Request

## Development Setup

Follow the instructions in [README.md](README.md) to set up your development environment.

## Coding Standards

### Python (Backend)

- Follow PEP 8 style guide
- Use Black for formatting (88 character line length)
- Use type hints for all function signatures
- Write docstrings for all public functions and classes
- Minimum pylint score: 8.0/10

### TypeScript/React (Frontend)

- Use ESLint with Airbnb config
- Use Prettier for formatting
- Use TypeScript strict mode
- Prefer functional components with hooks
- Write meaningful component and variable names

## Testing

### Backend

```bash
cd backend
source venv/bin/activate
pytest
```

- Write unit tests for all new functions
- Write property-based tests for core logic
- Aim for >80% code coverage
- All tests must pass before submitting PR

### Frontend

```bash
cd frontend
npm test
```

- Write component tests for all new components
- Test user interactions
- Test error states
- All tests must pass before submitting PR

## Commit Messages

Use conventional commit format:

```
feat: add new feature
fix: resolve bug
docs: update documentation
refactor: refactor code
test: add tests
chore: update dependencies
```

## Pull Request Process

1. Update documentation if needed
2. Add tests for new functionality
3. Ensure all tests pass
4. Ensure code passes linting
5. Update CHANGELOG.md if applicable
6. Request review from maintainers

## Questions?

Open an issue for questions or discussions.
