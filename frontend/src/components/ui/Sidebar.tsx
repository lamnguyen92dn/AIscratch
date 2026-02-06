import React from 'react'

export interface SidebarProps {
  children: React.ReactNode
  header?: React.ReactNode
  footer?: React.ReactNode
  className?: string
}

export const Sidebar: React.FC<SidebarProps> = ({
  children,
  header,
  footer,
  className = ''
}) => {
  return (
    <div className={`flex flex-col h-full bg-white ${className}`}>
      {/* Sidebar Header */}
      {header && (
        <div className="flex-shrink-0 px-4 py-4 border-b border-gray-200">
          {header}
        </div>
      )}
      
      {/* Sidebar Content */}
      <nav className="flex-1 overflow-y-auto px-2 py-4">
        {children}
      </nav>
      
      {/* Sidebar Footer */}
      {footer && (
        <div className="flex-shrink-0 px-4 py-4 border-t border-gray-200">
          {footer}
        </div>
      )}
    </div>
  )
}

export interface SidebarItemProps {
  icon?: React.ReactNode
  label: string
  active?: boolean
  onClick?: () => void
  badge?: React.ReactNode
  className?: string
}

export const SidebarItem: React.FC<SidebarItemProps> = ({
  icon,
  label,
  active = false,
  onClick,
  badge,
  className = ''
}) => {
  return (
    <button
      onClick={onClick}
      className={`
        w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors
        ${active
          ? 'bg-blue-50 text-blue-700'
          : 'text-gray-700 hover:bg-gray-100'
        }
        ${className}
      `}
    >
      <div className="flex items-center space-x-3">
        {icon && (
          <span className={active ? 'text-blue-700' : 'text-gray-500'}>
            {icon}
          </span>
        )}
        <span>{label}</span>
      </div>
      
      {badge && (
        <span>{badge}</span>
      )}
    </button>
  )
}

export interface SidebarGroupProps {
  title?: string
  children: React.ReactNode
  className?: string
}

export const SidebarGroup: React.FC<SidebarGroupProps> = ({
  title,
  children,
  className = ''
}) => {
  return (
    <div className={`mb-4 ${className}`}>
      {title && (
        <h3 className="px-3 mb-2 text-xs font-semibold text-gray-500 uppercase tracking-wider">
          {title}
        </h3>
      )}
      <div className="space-y-1">
        {children}
      </div>
    </div>
  )
}
