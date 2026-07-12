'use client'

import { useState, useMemo } from 'react'
import { useItems, usePagination } from '@/lib/hooks'
import { filterItems } from '@/lib/api'
import FilterPanel from '@/app/components/FilterPanel'
import ItemsTable from '@/app/components/ItemsTable'
import { ChevronLeft, ChevronRight } from 'lucide-react'

export default function ItemsPage() {
  const { items, loading } = useItems(200)
  const [filters, setFilters] = useState({})
  const [selectedItem, setSelectedItem] = useState<typeof items[0] | null>(null)

  const filteredItems = useMemo(() => {
    return filterItems(items, filters)
  }, [items, filters])

  const pagination = usePagination(filteredItems.length, 20)
  const paginatedItems = filteredItems.slice(
    (pagination.currentPage - 1) * pagination.pageSize,
    pagination.currentPage * pagination.pageSize
  )

  return (
    <div className="container-xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Items</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          Browse and filter collected social media posts ({items.length} total)
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Filters (Sidebar) */}
        <div className="lg:col-span-1">
          <FilterPanel
            onFilter={(newFilters) => {
              setFilters(newFilters)
              pagination.goToPage(1)
            }}
          />
        </div>

        {/* Main Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Results Info */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Showing {(pagination.currentPage - 1) * pagination.pageSize + 1} to{' '}
              {Math.min(pagination.currentPage * pagination.pageSize, filteredItems.length)} of{' '}
              {filteredItems.length} results
            </p>
          </div>

          {/* Items Table */}
          <ItemsTable
            items={paginatedItems}
            loading={loading}
            onItemClick={(item) => setSelectedItem(item)}
          />

          {/* Pagination */}
          {pagination.totalPages > 1 && (
            <div className="flex items-center justify-between">
              <button
                onClick={() => pagination.prevPage()}
                disabled={pagination.currentPage === 1}
                className="btn-secondary disabled:opacity-50 flex items-center gap-2"
              >
                <ChevronLeft size={18} />
                Previous
              </button>

              <div className="flex items-center gap-2">
                {Array.from({ length: Math.min(5, pagination.totalPages) }, (_, i) => {
                  const page = i + 1
                  if (pagination.totalPages > 5 && i === 4) {
                    return (
                      <span key="ellipsis" className="px-2 py-1 text-gray-500">
                        ...
                      </span>
                    )
                  }
                  return (
                    <button
                      key={page}
                      onClick={() => pagination.goToPage(page)}
                      className={`px-3 py-1 rounded-lg font-medium transition-colors ${
                        pagination.currentPage === page
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-200 dark:bg-slate-700 text-gray-900 dark:text-white hover:bg-gray-300 dark:hover:bg-slate-600'
                      }`}
                    >
                      {page}
                    </button>
                  )
                })}
              </div>

              <button
                onClick={() => pagination.nextPage()}
                disabled={pagination.currentPage === pagination.totalPages}
                className="btn-secondary disabled:opacity-50 flex items-center gap-2"
              >
                Next
                <ChevronRight size={18} />
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Selected Item Details Modal */}
      {selectedItem && (
        <div className="fixed inset-0 bg-black bg-opacity-50 z-50 flex items-center justify-center p-4">
          <div className="card max-w-2xl w-full max-h-[80vh] overflow-y-auto">
            <div className="sticky top-0 bg-white dark:bg-slate-900 p-6 border-b border-gray-200 dark:border-slate-800 flex items-center justify-between">
              <h2 className="text-xl font-bold text-gray-900 dark:text-white">Item Details</h2>
              <button
                onClick={() => setSelectedItem(null)}
                className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
              >
                ✕
              </button>
            </div>
            <div className="p-6 space-y-4">
              <div>
                <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                  {selectedItem.title}
                </h3>
                <p className="text-gray-600 dark:text-gray-400 text-sm whitespace-pre-wrap">
                  {selectedItem.text}
                </p>
              </div>

              <div className="grid grid-cols-2 gap-4 pt-4 border-t border-gray-200 dark:border-slate-800">
                <div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">
                    Source
                  </p>
                  <p className="text-gray-900 dark:text-white font-medium mt-1">
                    {selectedItem.source}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">
                    Classification
                  </p>
                  <p className="text-gray-900 dark:text-white font-medium mt-1 capitalize">
                    {selectedItem.classification || 'Pending'}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">
                    Confidence
                  </p>
                  <p className="text-gray-900 dark:text-white font-medium mt-1">
                    {selectedItem.score ? `${(selectedItem.score * 100).toFixed(1)}%` : '—'}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 uppercase font-semibold">
                    Alert Sent
                  </p>
                  <p className="text-gray-900 dark:text-white font-medium mt-1">
                    {selectedItem.alert_sent ? '✓ Yes' : '—'}
                  </p>
                </div>
              </div>

              <div className="pt-4 border-t border-gray-200 dark:border-slate-800">
                <a
                  href={selectedItem.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-primary inline-block"
                >
                  View Original Post
                </a>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
