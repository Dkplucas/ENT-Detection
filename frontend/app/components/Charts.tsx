'use client'

import {
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { TrendData } from '@/lib/api'

interface TrendChartProps {
  data: TrendData[]
  loading?: boolean
}

export function TrendChart({ data, loading = false }: TrendChartProps) {
  if (loading) {
    return (
      <div className="card p-6 h-80 flex items-center justify-center">
        <p className="text-gray-500 dark:text-gray-400">Loading trend data...</p>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="card p-6 h-80 flex items-center justify-center">
        <p className="text-gray-500 dark:text-gray-400">No trend data available</p>
      </div>
    )
  }

  return (
    <div className="card p-6">
      <h3 className="text-lg font-semibold mb-4 text-gray-900 dark:text-white">Classification Trends</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" className="dark:stroke-slate-700" />
          <XAxis
            dataKey="date"
            stroke="#6b7280"
            className="dark:stroke-slate-500"
            style={{ fontSize: '12px' }}
          />
          <YAxis
            stroke="#6b7280"
            className="dark:stroke-slate-500"
            style={{ fontSize: '12px' }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
            }}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="harmful"
            stroke="#ef4444"
            strokeWidth={2}
            dot={{ fill: '#ef4444' }}
          />
          <Line
            type="monotone"
            dataKey="safe"
            stroke="#10b981"
            strokeWidth={2}
            dot={{ fill: '#10b981' }}
          />
          <Line
            type="monotone"
            dataKey="pending"
            stroke="#f59e0b"
            strokeWidth={2}
            dot={{ fill: '#f59e0b' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

interface ClassificationChartProps {
  harmful: number
  safe: number
  pending: number
  loading?: boolean
}

export function ClassificationChart({
  harmful,
  safe,
  pending,
  loading = false,
}: ClassificationChartProps) {
  const data = [
    { name: 'Harmful', value: harmful, color: '#ef4444' },
    { name: 'Safe', value: safe, color: '#10b981' },
    { name: 'Pending', value: pending, color: '#f59e0b' },
  ]

  const total = harmful + safe + pending

  if (loading) {
    return (
      <div className="card p-6 h-80 flex items-center justify-center">
        <p className="text-gray-500 dark:text-gray-400">Loading classification data...</p>
      </div>
    )
  }

  if (total === 0) {
    return (
      <div className="card p-6 h-80 flex items-center justify-center">
        <p className="text-gray-500 dark:text-gray-400">No data to display</p>
      </div>
    )
  }

  return (
    <div className="card p-6">
      <h3 className="text-lg font-semibold mb-4 text-gray-900 dark:text-white">Classification Distribution</h3>
      <ResponsiveContainer width="100%" height={300}>
        <PieChart>
          <Pie
            data={data}
            cx="50%"
            cy="50%"
            labelLine={false}
            label={({ name, value }) => `${name}: ${value}`}
            outerRadius={80}
            fill="#8884d8"
            dataKey="value"
          >
            {data.map((entry) => (
              <Cell key={`cell-${entry.name}`} fill={entry.color} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
            }}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}
