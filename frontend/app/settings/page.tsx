'use client'

import { useState } from 'react'
import { useLocalStorage } from '@/lib/hooks'
import { CheckCircle } from 'lucide-react'

export default function SettingsPage() {
  const { value: collectionInterval, setValue: setCollectionInterval } = useLocalStorage(
    'collectionInterval',
    '15'
  )
  const { value: assessmentInterval, setValue: setAssessmentInterval } = useLocalStorage(
    'assessmentInterval',
    '20'
  )
  const { value: alertThreshold, setValue: setAlertThreshold } = useLocalStorage('alertThreshold', '0.85')
  const { value: reviewThreshold, setValue: setReviewThreshold } = useLocalStorage('reviewThreshold', '0.65')

  const [saved, setSaved] = useState(false)

  const handleSave = () => {
    setSaved(true)
    setTimeout(() => setSaved(false), 3000)
  }

  return (
    <div className="container-xl">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Settings</h1>
        <p className="text-gray-600 dark:text-gray-400 mt-2">
          Configure dashboard and system behavior
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Settings Panels */}
        <div className="lg:col-span-2 space-y-6">
          {/* Data Collection Settings */}
          <div className="card p-6">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
              Data Collection
            </h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Collection Interval (minutes)
                </label>
                <input
                  type="number"
                  min="5"
                  max="300"
                  value={collectionInterval}
                  onChange={(e) => setCollectionInterval(e.target.value)}
                  className="input-field"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                  How often to collect posts from social media sources
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Assessment Interval (minutes)
                </label>
                <input
                  type="number"
                  min="5"
                  max="300"
                  value={assessmentInterval}
                  onChange={(e) => setAssessmentInterval(e.target.value)}
                  className="input-field"
                />
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                  How often to run classification on pending posts
                </p>
              </div>
            </div>
          </div>

          {/* Alert Thresholds */}
          <div className="card p-6">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
              Alert Thresholds
            </h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Immediate Alert Threshold
                </label>
                <div className="flex items-center gap-2">
                  <input
                    type="range"
                    min="0.5"
                    max="1.0"
                    step="0.01"
                    value={alertThreshold}
                    onChange={(e) => setAlertThreshold(e.target.value)}
                    className="flex-1"
                  />
                  <span className="text-sm font-medium text-gray-900 dark:text-white w-12">
                    {(Number(alertThreshold) * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                  Posts with confidence above this threshold trigger immediate alerts
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                  Human Review Threshold
                </label>
                <div className="flex items-center gap-2">
                  <input
                    type="range"
                    min="0.4"
                    max="0.9"
                    step="0.01"
                    value={reviewThreshold}
                    onChange={(e) => setReviewThreshold(e.target.value)}
                    className="flex-1"
                  />
                  <span className="text-sm font-medium text-gray-900 dark:text-white w-12">
                    {(Number(reviewThreshold) * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
                  Posts between this and the alert threshold are flagged for review
                </p>
              </div>
            </div>
          </div>

          {/* About */}
          <div className="card p-6">
            <h2 className="text-xl font-bold text-gray-900 dark:text-white mb-4">
              About
            </h2>
            <div className="space-y-2 text-sm text-gray-600 dark:text-gray-400">
              <p>
                <span className="font-medium text-gray-900 dark:text-white">Dashboard Version:</span> 1.0.0
              </p>
              <p>
                <span className="font-medium text-gray-900 dark:text-white">API Version:</span> 1.0.0
              </p>
              <p className="pt-2">
                Pediatric ENT health trend detection system powered by Claude AI and LangGraph.
              </p>
              <p className="text-xs">
                <a href="https://github.com" className="text-blue-600 hover:underline">
                  View on GitHub
                </a>
              </p>
            </div>
          </div>
        </div>

        {/* Quick Guide */}
        <div className="lg:col-span-1">
          <div className="card p-6 sticky top-20">
            <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-4">Quick Guide</h3>
            <div className="space-y-3">
              <div>
                <h4 className="font-medium text-gray-900 dark:text-white text-sm mb-1">Dashboard</h4>
                <p className="text-xs text-gray-600 dark:text-gray-400">
                  View statistics, trends, and recent items
                </p>
              </div>
              <div>
                <h4 className="font-medium text-gray-900 dark:text-white text-sm mb-1">Alerts</h4>
                <p className="text-xs text-gray-600 dark:text-gray-400">
                  Monitor real-time assessment events
                </p>
              </div>
              <div>
                <h4 className="font-medium text-gray-900 dark:text-white text-sm mb-1">Items</h4>
                <p className="text-xs text-gray-600 dark:text-gray-400">
                  Browse and filter collected posts
                </p>
              </div>
              <div className="pt-4 border-t border-gray-200 dark:border-slate-800">
                <p className="text-xs text-gray-600 dark:text-gray-400">
                  <strong>Tip:</strong> Use keyboard shortcuts to navigate faster
                </p>
              </div>
            </div>

            {/* Save Status */}
            {saved && (
              <div className="mt-6 p-3 bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 rounded-lg flex items-center gap-2">
                <CheckCircle size={18} className="text-green-600 dark:text-green-400" />
                <span className="text-sm font-medium text-green-700 dark:text-green-300">
                  Settings saved
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Save Button */}
      <div className="mt-8 flex justify-end">
        <button onClick={handleSave} className="btn-primary">
          Save Settings
        </button>
      </div>
    </div>
  )
}
