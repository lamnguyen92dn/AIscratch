import React from 'react'

export interface NavigationItem {
  label: string
  href?: string
  onClick?: () => void
  active?: boolean
  icon?: React.ReactNode
  badge?: React.ReactNode
}

export interface NavigationProps {
  items: NavigationItem[]
  orientation?: 'horizontal' | 'vertical'
  className?: string
}

export const Navigation: React.FC<NavigationProps> = ({
  items,
  orientation = 'horizontal',
  className = ''
}) => {
  const containerStyles = orientation === 'horizontal'
    ? 'flex items-center space-x-1'
    : 'flex flex-col space-y-1'
  
  return (
    <nav className={`${containerStyles} ${className}`}>
      {items.map((item, index) => (
        <NavigationLink key={index} {...item} />
      ))}
    </nav>
  )
}

export interface NavigationLinkProps extends NavigationItem {
  className?: string
}

export const NavigationLink: React.FC<NavigationLinkProps> = ({
  label,
  href,
  onClick,
  active = false,
  icon,
  badge,
  className = ''
}) => {
  const baseStyles = `
    inline-flex items-center px-3 py-2 rounded-lg text-sm font-medium transition-colors
    ${active
      ? 'bg-blue-50 text-blue-700'
      : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
    }
  `
  
  const content = (
    <>
      {icon && (
        <span className={`mr-2 ${active ? 'text-blue-700' : 'text-gray-500'}`}>
          {icon}
        </span>
      )}
      <span>{label}</span>
      {badge && (
        <span className="ml-2">
          {badge}
        </span>
      )}
    </>
  )
  
  if (href) {
    return (
      <a
        href={href}
        className={`${baseStyles} ${className}`}
        onClick={onClick}
      >
        {content}
      </a>
    )
  }
  
  return (
    <button
      onClick={onClick}
      className={`${baseStyles} ${className}`}
    >
      {content}
    </button>
  )
}

export interface BreadcrumbItem {
  label: string
  href?: string
  onClick?: () => void
}

export interface BreadcrumbProps {
  items: BreadcrumbItem[]
  separator?: React.ReactNode
  className?: string
}

export const Breadcrumb: React.FC<BreadcrumbProps> = ({
  items,
  separator = '/',
  className = ''
}) => {
  return (
    <nav className={`flex items-center space-x-2 text-sm ${className}`}>
      {items.map((item, index) => (
        <React.Fragment key={index}>
          {index > 0 && (
            <span className="text-gray-400">
              {separator}
            </span>
          )}
          
          {item.href || item.onClick ? (
            <a
              href={item.href}
              onClick={item.onClick}
              className="text-gray-600 hover:text-gray-900 transition-colors"
            >
              {item.label}
            </a>
          ) : (
            <span className="text-gray-900 font-medium">
              {item.label}
            </span>
          )}
        </React.Fragment>
      ))}
    </nav>
  )
}
