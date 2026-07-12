'use client'

import { useState } from 'react'
import AlertStream from '@/app/components/AlertStream'
import { Info } from 'lucide-react'

export default function AlertsPage() {
  const [sortBy, setSortBy] = useState<'recent' | 'severity'>('recent')

  return (
    <div className="container-xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Alerts</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          Real-time notifications and assessment events
        </p>
      </div>

      {/* Info Card */}
      <div className="card p-6 mb-8 border-l-4 border-l-blue-500 bg-blue-50 dark:bg-blue-900/20">
        <div className="flex gap-3">
          <Info size={20} className="text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
          <div>
            <p className="font-medium text-blue-900 dark:text-blue-200">
              How alerts work
            </p>
            <ul className="text-sm text-blue-800 dark:text-blue-300 mt-2 space-y-1 list-disc list-inside">
              <li>Posts with &gt; 85% confidence are immediately flagged</li>
              <li>Posts with 65-85% confidence are marked for human review</li>
              <li>Email alerts sent to configured recipients for harmful content</li>
              <li>Alerts stream in real-time as assessments are completed</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Sort Options */}
      <div className="mb-6 flex items-center gap-2">
        <label className="text-sm font-medium text-gray-700 dark:text-gray-300">Sort by:</label>
        <select
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as 'recent' | 'severity')}
          className="input-field text-sm w-40"
        >
          <option value="recent">Most recent</option>
          <option value="severity">Severity</option>
        </select>
      </div>

      {/* Alert Stream */}
      <AlertStream maxItems={100} />
    </div>
  )
}
