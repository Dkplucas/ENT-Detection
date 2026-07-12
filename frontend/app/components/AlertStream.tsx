'use client'

import { useEffect, useMemo, useState } from 'react'
import { AlertCircle, CheckCircle, Clock, RadioTower } from 'lucide-react'

interface AlertData {
  id: number
  type: string
  item_id: number
  source: string
  label: string
  confidence: number
  alert: boolean
  alert_reason: string
  timestamp: string
}

interface AlertStreamProps {
  maxItems?: number
}

export default function AlertStream({ maxItems = 50 }: AlertStreamProps) {
  const [alerts, setAlerts] = useState<AlertData[]>([])
  const [status, setStatus] = useState('Connecting...')
  const [isConnected, setIsConnected] = useState(false)

  const apiUrl = useMemo(
    () => (process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000').trim(),
    []
  )

  useEffect(() => {
    const source = new EventSource(`${apiUrl}/api/alerts`)
    let nextId = 1

    source.addEventListener('message', (event) => {
      const text = event.data?.toString().trim()
      if (!text || text.startsWith('data: ')) {
        return
      }

      try {
        const parsed = JSON.parse(text)
        const alertData: AlertData = {
          id: nextId++,
          type: parsed.type || 'assessment',
          item_id: parsed.item_id,
          source: parsed.source,
          label: parsed.label,
          confidence: parsed.confidence,
          alert: parsed.alert,
          alert_reason: parsed.alert_reason || '',
          timestamp: new Date().toLocaleTimeString(),
        }

        setAlerts((prev) => [alertData, ...prev].slice(0, maxItems))
      } catch {
        // Ignore parsing errors
      }
    })

    source.addEventListener('open', () => {
      setStatus('Connected')
      setIsConnected(true)
    })

    source.addEventListener('error', () => {
      setStatus('Disconnected - retrying...')
      setIsConnected(false)
    })

    return () => {
      source.close()
    }
  }, [apiUrl, maxItems])

  const getAlertIcon = (label: string) => {
    if (label === 'harmful') {
      return <AlertCircle size={18} className="text-red-600 dark:text-red-400" />
    } else if (label === 'safe') {
      return <CheckCircle size={18} className="text-green-600 dark:text-green-400" />
    } else {
      return <Clock size={18} className="text-amber-600 dark:text-amber-400" />
    }
  }

  return (
    <section className="card">
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-200 dark:border-slate-800">
        <div className="flex items-center gap-2">
          <RadioTower size={20} className={isConnected ? 'text-green-600 dark:text-green-400' : 'text-gray-400'} />
          <h2 className="text-lg font-semibold text-gray-900 dark:text-white">Live Alerts</h2>
        </div>
        <span className={`text-xs font-medium px-2 py-1 rounded-full ${
          isConnected
            ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
            : 'bg-gray-100 dark:bg-slate-700 text-gray-700 dark:text-gray-300'
        }`}>
          {status}
        </span>
      </div>
      <div className="max-h-[600px] overflow-y-auto">
        {alerts.length === 0 ? (
          <div className="p-6 text-center">
            <p className="text-gray-500 dark:text-gray-400">
              No alerts yet. Assessment events will appear here in real-time.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-200 dark:divide-slate-800">
            {alerts.map((alert) => (
              <div
                key={alert.id}
                className={`p-4 hover:bg-gray-50 dark:hover:bg-slate-800/50 transition-colors ${
                  alert.alert ? 'bg-red-50 dark:bg-red-900/10' : ''
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0 mt-0.5">
                    {getAlertIcon(alert.label)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 dark:text-white">
                      Item #{alert.item_id} from {alert.source}
                    </p>
                    <p className="text-xs text-gray-600 dark:text-gray-400 mt-1">
                      Classification: <span className="font-semibold capitalize">{alert.label}</span>
                      {' · '}
                      Confidence: <span className="font-semibold">{(alert.confidence * 100).toFixed(0)}%</span>
                    </p>
                    {alert.alert && alert.alert_reason && (
                      <p className="text-xs text-red-600 dark:text-red-400 mt-1 font-medium">
                        🔔 {alert.alert_reason}
                      </p>
                    )}
                    <p className="text-xs text-gray-500 dark:text-gray-500 mt-2">
                      {alert.timestamp}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
