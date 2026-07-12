import { ReactNode } from 'react'

interface StatCardProps {
  title: string
  value: number | string
  change?: number
  icon?: ReactNode
  color?: 'blue' | 'red' | 'green' | 'amber' | 'purple'
  loading?: boolean
}

export default function StatCard({
  title,
  value,
  change,
  icon,
  color = 'blue',
  loading = false,
}: StatCardProps) {
  const colorMap = {
    blue: 'bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800',
    red: 'bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800',
    green: 'bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300 border-green-200 dark:border-green-800',
    amber: 'bg-amber-50 dark:bg-amber-900/20 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800',
    purple: 'bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800',
  }

  const changeColor = change === undefined ? '' : change >= 0 ? 'text-green-600 dark:text-green-400' : 'text-red-600 dark:text-red-400'

  return (
    <div className={`card p-6 border-l-4 ${colorMap[color]}`}>
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-600 dark:text-gray-400 mb-2">{title}</p>
          <p className="text-2xl sm:text-3xl font-bold text-gray-900 dark:text-white">
            {loading ? '—' : value}
          </p>
          {change !== undefined && !loading && (
            <p className={`text-xs mt-2 font-medium ${changeColor}`}>
              {change >= 0 ? '+' : ''}{change}% from last period
            </p>
          )}
        </div>
        {icon && (
          <div className={`p-3 rounded-lg ${colorMap[color].split(' ')[0]}`}>
            {icon}
          </div>
        )}
      </div>
    </div>
  )
}
