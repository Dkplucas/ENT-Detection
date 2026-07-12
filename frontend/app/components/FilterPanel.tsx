'use client'

import { useState } from 'react'
import { X } from 'lucide-react'

interface FilterPanelProps {
  onFilter: (filters: {
    source?: string
    classification?: string
    harmfulOnly?: boolean
    search?: string
  }) => void
}

export default function FilterPanel({ onFilter }: FilterPanelProps) {
  const [search, setSearch] = useState('')
  const [source, setSource] = useState('')
  const [classification, setClassification] = useState('')
  const [harmfulOnly, setHarmfulOnly] = useState(false)

  const handleFilter = () => {
    onFilter({
      search: search || undefined,
      source: source || undefined,
      classification: classification || undefined,
      harmfulOnly,
    })
  }

  const handleReset = () => {
    setSearch('')
    setSource('')
    setClassification('')
    setHarmfulOnly(false)
    onFilter({})
  }

  return (
    <div className="card p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Filters</h3>
        <button
          onClick={handleReset}
          className="flex items-center gap-1 text-sm text-gray-500 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white"
        >
          <X size={16} />
          Reset
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Search */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Search
          </label>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search title or content..."
            className="input-field"
          />
        </div>

        {/* Source */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Source
          </label>
          <select
            value={source}
            onChange={(e) => setSource(e.target.value)}
            className="input-field"
          >
            <option value="">All sources</option>
            <option value="reddit">Reddit</option>
            <option value="youtube">YouTube</option>
          </select>
        </div>

        {/* Classification */}
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Classification
          </label>
          <select
            value={classification}
            onChange={(e) => setClassification(e.target.value)}
            className="input-field"
          >
            <option value="">All classifications</option>
            <option value="harmful">Harmful</option>
            <option value="safe">Safe</option>
          </select>
        </div>

        {/* Harmful Only */}
        <div className="flex items-end">
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={harmfulOnly}
              onChange={(e) => setHarmfulOnly(e.target.checked)}
              className="w-4 h-4 rounded border-gray-300 text-red-600 focus:ring-red-500 dark:border-slate-700 dark:bg-slate-800"
            />
            <span className="text-sm font-medium text-gray-700 dark:text-gray-300">
              Harmful only
            </span>
          </label>
        </div>
      </div>

      <div className="mt-4 flex gap-2">
        <button onClick={handleFilter} className="btn-primary">
          Apply Filters
        </button>
      </div>
    </div>
  )
}
