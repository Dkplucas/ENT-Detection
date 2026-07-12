'use client'

import { Item } from '@/lib/api'
import { formatDate, getBadgeClass, formatConfidence, getConfidenceColor } from '@/lib/api'
import { AlertCircle, CheckCircle, Clock } from 'lucide-react'

interface ItemsTableProps {
  items: Item[]
  loading?: boolean
  onItemClick?: (item: Item) => void
}

export default function ItemsTable({ items, loading = false, onItemClick }: ItemsTableProps) {
  const getStatusIcon = (item: Item) => {
    if (item.classification === 'harmful') {
      return <AlertCircle size={16} className="text-red-600 dark:text-red-400" />
    } else if (item.classification === 'safe') {
      return <CheckCircle size={16} className="text-green-600 dark:text-green-400" />
    } else {
      return <Clock size={16} className="text-amber-600 dark:text-amber-400" />
    }
  }

  if (loading) {
    return (
      <div className="card p-6">
        <p className="text-center text-gray-500 dark:text-gray-400">Loading items...</p>
      </div>
    )
  }

  if (items.length === 0) {
    return (
      <div className="card p-6">
        <p className="text-center text-gray-500 dark:text-gray-400">No items found</p>
      </div>
    )
  }

  return (
    <div className="card overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-gray-200 dark:border-slate-800 bg-gray-50 dark:bg-slate-800/50">
              <th className="table-header text-left">Title</th>
              <th className="table-header text-left">Source</th>
              <th className="table-header text-center">Classification</th>
              <th className="table-header text-center">Confidence</th>
              <th className="table-header text-left">Date</th>
              <th className="table-header text-center">Alert</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr
                key={item.id}
                className="border-b border-gray-200 dark:border-slate-800 hover:bg-gray-50 dark:hover:bg-slate-800/50 transition-colors cursor-pointer"
                onClick={() => onItemClick?.(item)}
              >
                <td className="table-cell">
                  <div className="flex items-start gap-2">
                    <div className="flex-shrink-0 mt-1">{getStatusIcon(item)}</div>
                    <div className="flex-1">
                      <p className="font-medium text-gray-900 dark:text-white line-clamp-1">
                        {item.title}
                      </p>
                      <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-1">
                        {item.text.substring(0, 80)}...
                      </p>
                    </div>
                  </div>
                </td>
                <td className="table-cell">
                  <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-gray-100 dark:bg-slate-700 text-gray-700 dark:text-gray-300">
                    {item.source}
                  </span>
                </td>
                <td className="table-cell text-center">
                  {item.classification ? (
                    <span className={getBadgeClass(item.classification)}>
                      {item.classification.charAt(0).toUpperCase() + item.classification.slice(1)}
                    </span>
                  ) : (
                    <span className="badge-pending">Pending</span>
                  )}
                </td>
                <td className={`table-cell text-center font-medium ${getConfidenceColor(item.score || 0)}`}>
                  {item.score ? formatConfidence(item.score) : '—'}
                </td>
                <td className="table-cell text-xs text-gray-500 dark:text-gray-400">
                  {formatDate(item.assessed_at || item.created_at)}
                </td>
                <td className="table-cell text-center">
                  {item.alert_sent ? (
                    <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-300">
                      ✓
                    </span>
                  ) : (
                    <span className="text-gray-400 dark:text-gray-600">—</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
