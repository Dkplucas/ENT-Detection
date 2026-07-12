'use client'

import { useState, useEffect } from 'react'
import { useItems, useStats, useTrendData } from '@/lib/hooks'
import { triggerCollection, triggerAssessment } from '@/lib/api'
import StatCard from '@/app/components/StatCard'
import { TrendChart, ClassificationChart } from '@/app/components/Charts'
import AlertStream from '@/app/components/AlertStream'
import ItemsTable from '@/app/components/ItemsTable'
import { BarChart3, Zap, AlertTriangle, CheckCheck, Clock } from 'lucide-react'

export default function DashboardPage() {
  const { items, loading: itemsLoading, refetch } = useItems(100)
  const { stats, loading: statsLoading } = useStats(items)
  const { data: trendData, loading: trendLoading } = useTrendData(items)

  const [isCollecting, setIsCollecting] = useState(false)
  const [isAssessing, setIsAssessing] = useState(false)
  const [refreshInterval, setRefreshInterval] = useState(30)
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  useEffect(() => {
    const interval = setInterval(() => {
      refetch()
    }, refreshInterval * 1000)

    return () => clearInterval(interval)
  }, [refetch, refreshInterval])

  useEffect(() => {
    if (message) {
      const timer = setTimeout(() => setMessage(null), 5000)
      return () => clearTimeout(timer)
    }
  }, [message])

  const handleCollect = async () => {
    setIsCollecting(true)
    try {
      const result = await triggerCollection()
      if (result.success) {
        setMessage({ type: 'success', text: result.message })
        setTimeout(() => refetch(), 2000)
      } else {
        setMessage({ type: 'error', text: result.message })
      }
    } finally {
      setIsCollecting(false)
    }
  }

  const handleAssess = async () => {
    setIsAssessing(true)
    try {
      const result = await triggerAssessment()
      if (result.success) {
        setMessage({ type: 'success', text: result.message })
        setTimeout(() => refetch(), 2000)
      } else {
        setMessage({ type: 'error', text: result.message })
      }
    } finally {
      setIsAssessing(false)
    }
  }

  return (
    <div className="container-xl">
      {/* Message Toast */}
      {message && (
        <div className={`mb-6 p-4 rounded-lg ${
          message.type === 'success'
            ? 'bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800 text-green-800 dark:text-green-200'
            : 'bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 text-red-800 dark:text-red-200'
        }`}>
          <p className="text-sm font-medium">{message.text}</p>
        </div>
      )}

      {/* Header */}
      <div className="mb-8">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
            <p className="text-gray-600 dark:text-gray-400 mt-2">
              Real-time pediatric ENT health misinformation detection
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={handleCollect}
              disabled={isCollecting}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              <Zap size={18} />
              {isCollecting ? 'Collecting...' : 'Collect Data'}
            </button>
            <button
              onClick={handleAssess}
              disabled={isAssessing}
              className="btn-primary disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              <BarChart3 size={18} />
              {isAssessing ? 'Assessing...' : 'Assess Items'}
            </button>
          </div>
        </div>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
        <StatCard
          title="Total Items"
          value={stats?.total_items ?? 0}
          icon={<BarChart3 size={20} />}
          loading={statsLoading}
          color="blue"
        />
        <StatCard
          title="Harmful"
          value={stats?.harmful_items ?? 0}
          icon={<AlertTriangle size={20} />}
          loading={statsLoading}
          color="red"
          change={stats ? Math.round(stats.harmful_rate * 100) : 0}
        />
        <StatCard
          title="Safe"
          value={stats?.safe_items ?? 0}
          icon={<CheckCheck size={20} />}
          loading={statsLoading}
          color="green"
        />
        <StatCard
          title="Pending"
          value={stats?.pending_items ?? 0}
          icon={<Clock size={20} />}
          loading={statsLoading}
          color="amber"
        />
        <StatCard
          title="Accuracy"
          value={stats ? `${(stats.accuracy * 100).toFixed(1)}%` : '—'}
          loading={statsLoading}
          color="purple"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <TrendChart data={trendData} loading={trendLoading} />
        <ClassificationChart
          harmful={stats?.harmful_items ?? 0}
          safe={stats?.safe_items ?? 0}
          pending={stats?.pending_items ?? 0}
          loading={statsLoading}
        />
      </div>

      {/* Live Alerts */}
      <div className="mb-8">
        <AlertStream maxItems={20} />
      </div>

      {/* Recent Items Table */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-bold text-gray-900 dark:text-white">Recent Items</h2>
          <div className="flex items-center gap-2">
            <label className="text-sm text-gray-600 dark:text-gray-400">
              Auto-refresh:
            </label>
            <select
              value={refreshInterval}
              onChange={(e) => setRefreshInterval(Number(e.target.value))}
              className="input-field text-sm w-20"
            >
              <option value="10">10s</option>
              <option value="30">30s</option>
              <option value="60">60s</option>
              <option value="300">5m</option>
            </select>
          </div>
        </div>
        <ItemsTable items={items.slice(0, 20)} loading={itemsLoading} />
      </div>

      {/* Settings */}
      <div className="card p-6">
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">Quick Settings</h3>
        <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
          Configure data collection and assessment frequency
        </p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Collection Interval
            </label>
            <select className="input-field text-sm">
              <option>15 minutes</option>
              <option>30 minutes</option>
              <option>1 hour</option>
              <option>Manual only</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              Assessment Interval
            </label>
            <select className="input-field text-sm">
              <option>20 minutes</option>
              <option>30 minutes</option>
              <option>1 hour</option>
              <option>Manual only</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  )
}
