import React from 'react'

export interface HeaderProps {
  title?: string
  logo?: React.ReactNode
  actions?: React.ReactNode
  navigation?: React.ReactNode
  className?: string
}

export const Header: React.FC<HeaderProps> = ({
  title,
  logo,
  actions,
  navigation,
  className = ''
}) => {
  return (
    <header className={`bg-white border-b border-gray-200 ${className}`}>
      <div className="px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Left section - Logo and Title */}
          <div className="flex items-center space-x-4">
            {logo && (
              <div className="flex-shrink-0">
                {logo}
              </div>
            )}
            
            {title && (
              <h1 className="text-xl font-bold text-gray-900">
                {title}
              </h1>
            )}
          </div>
          
          {/* Center section - Navigation */}
          {navigation && (
            <div className="hidden md:flex items-center space-x-4">
              {navigation}
            </div>
          )}
          
          {/* Right section - Actions */}
          {actions && (
            <div className="flex items-center space-x-4">
              {actions}
            </div>
          )}
        </div>
      </div>
    </header>
  )
}
