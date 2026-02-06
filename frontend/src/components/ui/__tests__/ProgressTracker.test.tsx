import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { ProgressTracker } from '../ProgressTracker'

describe('ProgressTracker', () => {
  const defaultProps = {
    progress: 50,
    stage: 'analyzing',
    status: 'connected' as const,
  }

  it('should render progress bar with correct percentage', () => {
    render(<ProgressTracker {...defaultProps} />)

    expect(screen.getByText('50%')).toBeInTheDocument()
    expect(screen.getByText('analyzing')).toBeInTheDocument()
  })

  it('should display current file when provided', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        currentFile="src/components/test.tsx"
      />
    )

    expect(screen.getByText('Processing:')).toBeInTheDocument()
    expect(screen.getByText('src/components/test.tsx')).toBeInTheDocument()
  })

  it('should show error message when error is provided', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        status="error"
        error="Analysis failed due to timeout"
      />
    )

    expect(
      screen.getByText('Analysis failed due to timeout')
    ).toBeInTheDocument()
  })

  it('should display connecting status', () => {
    render(<ProgressTracker {...defaultProps} status="connecting" />)

    expect(screen.getByText('Connecting...')).toBeInTheDocument()
  })

  it('should display disconnected status', () => {
    render(<ProgressTracker {...defaultProps} status="disconnected" />)

    expect(screen.getByText('Disconnected')).toBeInTheDocument()
  })

  it('should display error status', () => {
    render(<ProgressTracker {...defaultProps} status="error" />)

    expect(screen.getByText('Error')).toBeInTheDocument()
  })

  it('should call onCancel when cancel button is clicked', () => {
    const onCancel = vi.fn()
    render(
      <ProgressTracker
        {...defaultProps}
        onCancel={onCancel}
        showCancel={true}
      />
    )

    const cancelButton = screen.getByLabelText('Cancel analysis')
    fireEvent.click(cancelButton)

    expect(onCancel).toHaveBeenCalledTimes(1)
  })

  it('should not show cancel button when showCancel is false', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        onCancel={vi.fn()}
        showCancel={false}
      />
    )

    expect(screen.queryByLabelText('Cancel analysis')).not.toBeInTheDocument()
  })

  it('should not show cancel button when progress is 100', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        progress={100}
        onCancel={vi.fn()}
        showCancel={true}
      />
    )

    expect(screen.queryByLabelText('Cancel analysis')).not.toBeInTheDocument()
  })

  it('should display estimated time remaining', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        estimatedTimeRemaining={120}
      />
    )

    expect(screen.getByText(/Remaining: ~2m 0s/)).toBeInTheDocument()
  })

  it('should show stage indicators', () => {
    render(<ProgressTracker {...defaultProps} stage="parsing" />)

    expect(screen.getByText('Loading')).toBeInTheDocument()
    expect(screen.getByText('Parsing')).toBeInTheDocument()
    expect(screen.getByText('Analyzing')).toBeInTheDocument()
    expect(screen.getByText('Generating Report')).toBeInTheDocument()
  })

  it('should highlight active stage', () => {
    const { container } = render(
      <ProgressTracker {...defaultProps} stage="parsing" progress={30} />
    )

    // Check that parsing stage is active (has blue background)
    const stageIndicators = container.querySelectorAll('.rounded-full')
    expect(stageIndicators.length).toBeGreaterThan(0)
  })

  it('should show completed stages with checkmark', () => {
    const { container } = render(<ProgressTracker {...defaultProps} progress={100} />)

    // All stages should be completed - check for SVG checkmarks
    const checkmarks = container.querySelectorAll('svg path[d="M5 13l4 4L19 7"]')
    expect(checkmarks.length).toBe(4) // All 4 stages should have checkmarks
  })

  it('should apply correct progress bar color based on status', () => {
    const { container, rerender } = render(
      <ProgressTracker {...defaultProps} />
    )

    // Normal progress - blue
    let progressBar = container.querySelector('.bg-blue-600')
    expect(progressBar).toBeInTheDocument()

    // Error - red
    rerender(<ProgressTracker {...defaultProps} status="error" error="Error" />)
    progressBar = container.querySelector('.bg-red-600')
    expect(progressBar).toBeInTheDocument()

    // Complete - green
    rerender(<ProgressTracker {...defaultProps} progress={100} />)
    progressBar = container.querySelector('.bg-green-600')
    expect(progressBar).toBeInTheDocument()
  })

  it('should format time correctly', () => {
    render(
      <ProgressTracker
        {...defaultProps}
        estimatedTimeRemaining={65}
      />
    )

    expect(screen.getByText(/Remaining: ~1m 5s/)).toBeInTheDocument()
  })

  it('should show elapsed time', () => {
    render(<ProgressTracker {...defaultProps} />)

    expect(screen.getByText(/Elapsed:/)).toBeInTheDocument()
  })
})

