import React from 'react'

export type BadgeSeverity = 'critical' | 'high' | 'medium' | 'low' | 'info' | 'success' | 'warning' | 'error'

export interface BadgeProps {
  children: React.ReactNode
  severity?: BadgeSeverity
  variant?: 'solid' | 'outline'
  size?: 'sm' | 'md' | 'lg'
  className?: string
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  severity = 'info',
  variant = 'solid',
  size = 'md',
  className = ''
}) => {
  const baseStyles = 'inline-flex items-center justify-center font-medium rounded-full'
  
  const solidColors = {
    critical: 'bg-red-100 text-red-800',
    high: 'bg-orange-100 text-orange-800',
    medium: 'bg-yellow-100 text-yellow-800',
    low: 'bg-blue-100 text-blue-800',
    info: 'bg-blue-100 text-blue-800',
    success: 'bg-green-100 text-green-800',
    warning: 'bg-yellow-100 text-yellow-800',
    error: 'bg-red-100 text-red-800'
  }
  
  const outlineColors = {
    critical: 'border border-red-500 text-red-700',
    high: 'border border-orange-500 text-orange-700',
    medium: 'border border-yellow-500 text-yellow-700',
    low: 'border border-blue-500 text-blue-700',
    info: 'border border-blue-500 text-blue-700',
    success: 'border border-green-500 text-green-700',
    warning: 'border border-yellow-500 text-yellow-700',
    error: 'border border-red-500 text-red-700'
  }
  
  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-1 text-sm',
    lg: 'px-3 py-1.5 text-base'
  }
  
  const colorStyles = variant === 'solid' ? solidColors[severity] : outlineColors[severity]
  
  return (
    <span className={`${baseStyles} ${colorStyles} ${sizes[size]} ${className}`}>
      {children}
    </span>
  )
}
