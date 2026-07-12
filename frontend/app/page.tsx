'use client'

import React, { useEffect, useState } from 'react'
import Link from 'next/link'
import AlertStream from './components/AlertStream'
import { Activity, Shield, Zap, TrendingUp, Users, AlertTriangle, CheckCircle, Clock } from 'lucide-react'

export default function Home() {
  const [items, setItems] = useState<any[]>([])
  const [reports, setReports] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true)
        const API_URL = (process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000').trim()

        const itemsRes = await fetch(`${API_URL}/api/items?limit=5`, {
          cache: 'no-store',
        })
        if (itemsRes.ok) {
          const itemsData = await itemsRes.json()
          setItems(Array.isArray(itemsData) ? itemsData : [])
        }

        const reportsRes = await fetch(`${API_URL}/api/reports?limit=5`, {
          cache: 'no-store',
        })
        if (reportsRes.ok) {
          const reportsData = await reportsRes.json()
          setReports(Array.isArray(reportsData) ? reportsData : [])
        }

        setError(null)
      } catch (err) {
        console.error('Failed to fetch data:', err)
        setError('Unable to connect to API. Please ensure the backend is running.')
        setItems([])
        setReports([])
      } finally {
        setLoading(false)
      }
    }

    fetchData()
  }, [])

  return (
    <main>
      {/* Hero Section */}
      <section className="bg-gradient-to-br from-blue-600 via-blue-500 to-indigo-600 dark:from-blue-900 dark:via-blue-800 dark:to-indigo-900 text-white py-20">
        <div className="container-xl">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
            <div>
              <span className="inline-block px-4 py-2 bg-white/20 rounded-full text-sm font-medium mb-6 backdrop-blur-sm">
                🏥 Healthcare Innovation
              </span>
              <h1 className="text-5xl font-bold mb-6 leading-tight">
                Detect Pediatric ENT Misinformation in Real-Time
              </h1>
              <p className="text-xl text-blue-50 mb-8">
                Monitor social media trends, identify health misinformation, and alert clinicians instantly with AI-powered accuracy.
              </p>
              <div className="flex gap-4">
                <Link href="/dashboard" className="btn-primary bg-white text-blue-600 hover:bg-blue-50">
                  Launch Dashboard
                </Link>
                <a href="#how-it-works" className="btn-primary bg-white text-blue-600 hover:bg-blue-50">
                  Learn More
                </a>
              </div>
            </div>

            {/* Hero Illustration */}
            <div className="hidden md:block">
              <svg viewBox="0 0 400 450" className="w-full h-auto">
                <defs>
                  <linearGradient id="gradShield" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" style={{stopColor: '#fff', stopOpacity: 0.9}} />
                    <stop offset="100%" style={{stopColor: '#fff', stopOpacity: 0.7}} />
                  </linearGradient>
                  <linearGradient id="gradFlow" x1="0%" y1="0%" x2="0%" y2="100%">
                    <stop offset="0%" style={{stopColor: '#fff', stopOpacity: 0.3}} />
                    <stop offset="100%" style={{stopColor: '#fff', stopOpacity: 0.8}} />
                  </linearGradient>
                </defs>

                {/* Stethoscope - Medical Shield */}
                <circle cx="200" cy="60" r="50" fill="url(#gradShield)" stroke="white" strokeWidth="2" opacity="0.8" />
                <path d="M 175 50 Q 170 60 175 75" stroke="white" strokeWidth="4" fill="none" strokeLinecap="round" />
                <path d="M 225 50 Q 230 60 225 75" stroke="white" strokeWidth="4" fill="none" strokeLinecap="round" />
                <circle cx="175" cy="80" r="6" fill="white" />
                <circle cx="225" cy="80" r="6" fill="white" />
                <path d="M 175 80 Q 200 100 225 80" stroke="white" strokeWidth="3" fill="none" strokeLinecap="round" />

                {/* Social Media Flow - Left Column */}
                <rect x="30" y="150" width="70" height="70" rx="8" fill="#ff6b6b" opacity="0.85" />
                <text x="65" y="200" fontSize="38" textAnchor="middle" fill="white" fontWeight="bold">📱</text>

                {/* Social Media Flow - Center Column */}
                <rect x="165" y="130" width="70" height="70" rx="8" fill="#ff6b6b" opacity="0.85" />
                <text x="200" y="180" fontSize="38" textAnchor="middle" fill="white" fontWeight="bold">🎬</text>

                {/* Social Media Flow - Right Column */}
                <rect x="300" y="150" width="70" height="70" rx="8" fill="#ff6b6b" opacity="0.85" />
                <text x="335" y="200" fontSize="38" textAnchor="middle" fill="white" fontWeight="bold">💬</text>

                {/* Flow Arrows Downward */}
                <line x1="65" y1="220" x2="65" y2="260" stroke="white" strokeWidth="2.5" opacity="0.8" />
                <polygon points="65,265 58,255 72,255" fill="white" opacity="0.8" />

                <line x1="200" y1="200" x2="200" y2="240" stroke="white" strokeWidth="2.5" opacity="0.8" />
                <polygon points="200,245 193,235 207,235" fill="white" opacity="0.8" />

                <line x1="335" y1="220" x2="335" y2="260" stroke="white" strokeWidth="2.5" opacity="0.8" />
                <polygon points="335,265 328,255 342,255" fill="white" opacity="0.8" />

                {/* Convergence Lines */}
                <line x1="65" y1="260" x2="200" y2="290" stroke="white" strokeWidth="2" opacity="0.6" />
                <line x1="335" y1="260" x2="200" y2="290" stroke="white" strokeWidth="2" opacity="0.6" />

                {/* AI Processing Center */}
                <circle cx="200" cy="320" r="60" fill="white" opacity="0.15" stroke="white" strokeWidth="2" />
                <rect x="155" y="295" width="90" height="50" rx="10" fill="#4ecdc4" stroke="white" strokeWidth="2" />

                {/* AI Brain Icon */}
                <circle cx="180" cy="310" r="8" fill="white" opacity="0.9" />
                <circle cx="220" cy="310" r="8" fill="white" opacity="0.9" />
                <path d="M 180 318 Q 200 330 220 318" stroke="white" strokeWidth="2.5" fill="none" strokeLinecap="round" opacity="0.9" />

                {/* Neural connections */}
                <line x1="180" y1="310" x2="220" y2="310" stroke="white" strokeWidth="2" opacity="0.7" />

                {/* Output Checkmark */}
                <circle cx="200" cy="400" r="30" fill="white" opacity="0.2" />
                <path d="M 190 400 L 198 408 L 215 390" stroke="white" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" opacity="0.95" />

                {/* Decorative elements - stars */}
                <circle cx="100" cy="100" r="3" fill="white" opacity="0.5" />
                <circle cx="300" cy="110" r="3" fill="white" opacity="0.5" />
                <circle cx="80" cy="380" r="2.5" fill="white" opacity="0.4" />
                <circle cx="320" cy="370" r="2.5" fill="white" opacity="0.4" />
              </svg>
            </div>
          </div>
        </div>
      </section>

      {/* Error Banner */}
      {error && (
        <section className="bg-red-50 dark:bg-red-900/20 border-l-4 border-red-500 p-6">
          <div className="container-xl">
            <p className="text-red-800 dark:text-red-200"><strong>⚠️ {error}</strong></p>
            <p className="text-red-700 dark:text-red-300 text-sm mt-2">
              Visit <Link href="/dashboard" className="font-semibold underline">/dashboard</Link> to access the monitoring interface.
            </p>
          </div>
        </section>
      )}

      {/* Features Section */}
      <section className="py-20 bg-white dark:bg-slate-900">
        <div className="container-xl">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">How It Works</h2>
            <p className="text-xl text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
              A complete pipeline for detecting and classifying health misinformation from social media
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
            {/* Feature 1: Collection */}
            <div className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-center justify-center h-20 w-20 rounded-lg bg-blue-100 dark:bg-blue-900/30 mb-4 mx-auto">
                <svg viewBox="0 0 100 100" className="w-12 h-12 text-blue-600">
                  <rect x="10" y="20" width="25" height="35" rx="2" fill="#3b82f6" opacity="0.8" />
                  <rect x="15" y="30" width="15" height="15" fill="white" opacity="0.7" />
                  <rect x="65" y="25" width="25" height="30" rx="2" fill="#3b82f6" opacity="0.8" />
                  <rect x="70" y="35" width="15" height="12" fill="white" opacity="0.7" />
                  <circle cx="35" cy="70" r="12" fill="#3b82f6" opacity="0.8" />
                  <path d="M 35 65 L 35 75 M 30 70 L 40 70" stroke="white" strokeWidth="1.5" opacity="0.7" />
                  <path d="M 15 55 Q 35 45 65 55" stroke="#3b82f6" strokeWidth="2" fill="none" opacity="0.6" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold mb-2">Collect</h3>
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                Monitors Reddit, YouTube, TikTok, and Instagram for pediatric ENT-related content in real-time
              </p>
            </div>

            {/* Feature 2: Processing */}
            <div className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-center justify-center h-20 w-20 rounded-lg bg-purple-100 dark:bg-purple-900/30 mb-4 mx-auto">
                <svg viewBox="0 0 100 100" className="w-12 h-12 text-purple-600">
                  {/* Gears/Processing */}
                  <circle cx="35" cy="35" r="15" fill="none" stroke="#a855f7" strokeWidth="3" />
                  <circle cx="35" cy="35" r="8" fill="white" opacity="0.8" />
                  <path d="M 35 20 L 35 10 M 35 60 L 35 50 M 20 35 L 10 35 M 50 35 L 60 35" stroke="#a855f7" strokeWidth="2" />

                  <circle cx="65" cy="65" r="12" fill="none" stroke="#a855f7" strokeWidth="2.5" />
                  <circle cx="65" cy="65" r="6" fill="white" opacity="0.8" />
                  <path d="M 65 53 L 65 45 M 77 65 L 85 65" stroke="#a855f7" strokeWidth="1.5" />

                  {/* Connection line */}
                  <path d="M 48 42 L 58 58" stroke="#a855f7" strokeWidth="2" opacity="0.6" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold mb-2">Process</h3>
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                AI-powered analysis retrieves evidence from PubMed to fact-check medical claims
              </p>
            </div>

            {/* Feature 3: Classify */}
            <div className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-center justify-center h-20 w-20 rounded-lg bg-green-100 dark:bg-green-900/30 mb-4 mx-auto">
                <svg viewBox="0 0 100 100" className="w-12 h-12 text-green-600">
                  {/* Score bars */}
                  <rect x="15" y="45" width="12" height="35" rx="2" fill="#10b981" opacity="0.8" />
                  <rect x="35" y="35" width="12" height="45" rx="2" fill="#10b981" opacity="0.8" />
                  <rect x="55" y="55" width="12" height="25" rx="2" fill="#10b981" opacity="0.8" />
                  <rect x="75" y="40" width="12" height="40" rx="2" fill="#10b981" opacity="0.8" />

                  {/* Checkmark */}
                  <circle cx="50" cy="20" r="10" fill="white" stroke="#10b981" strokeWidth="2" />
                  <path d="M 45 20 L 48 23 L 55 16" stroke="#10b981" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold mb-2">Classify</h3>
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                LangGraph pipeline assigns confidence scores and clinical relevance ratings
              </p>
            </div>

            {/* Feature 4: Alert */}
            <div className="card p-6 hover:shadow-lg transition-shadow duration-200">
              <div className="flex items-center justify-center h-20 w-20 rounded-lg bg-red-100 dark:bg-red-900/30 mb-4 mx-auto">
                <svg viewBox="0 0 100 100" className="w-12 h-12 text-red-600">
                  {/* Bell */}
                  <path d="M 50 15 Q 65 15 65 35 L 65 55 Q 65 65 55 70 L 55 75 Q 55 80 50 80 Q 45 80 45 75 L 45 70 Q 35 65 35 55 L 35 35 Q 35 15 50 15 Z"
                        fill="#ef4444" opacity="0.8" />

                  {/* Sound waves */}
                  <path d="M 72 30 Q 75 30 75 33 Q 75 36 72 36" stroke="#ef4444" strokeWidth="2" fill="none" />
                  <path d="M 78 25 Q 82 25 82 40 Q 82 55 78 55" stroke="#ef4444" strokeWidth="2" fill="none" />

                  {/* Clapper - notification indicator */}
                  <circle cx="50" cy="85" r="4" fill="#ef4444" />
                </svg>
              </div>
              <h3 className="text-lg font-semibold mb-2">Alert</h3>
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                Real-time SSE alerts and email reports notify clinicians of harmful misinformation
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Illustration Divider */}
      <section className="py-16 bg-gradient-to-b from-white to-gray-50 dark:from-slate-900 dark:to-slate-950 relative overflow-hidden">
        <div className="absolute inset-0 opacity-5 dark:opacity-10" style={{backgroundImage: 'radial-gradient(circle at 2px 2px, #0066cc 1px, transparent 1px)', backgroundSize: '40px 40px'}} />
        <div className="container-xl relative z-10">
          <svg viewBox="0 0 1000 200" className="w-full h-auto">
            {/* Medical Shield Icons */}
            <circle cx="100" cy="100" r="40" fill="none" stroke="#3b82f6" strokeWidth="2" opacity="0.3" />
            <path d="M 100 70 L 110 100 L 100 130 L 90 100 Z" fill="#3b82f6" opacity="0.4" />

            <circle cx="500" cy="100" r="50" fill="none" stroke="#10b981" strokeWidth="2" opacity="0.3" />
            <path d="M 500 55 Q 530 80 500 145 Q 470 80 500 55 Z" fill="#10b981" opacity="0.4" />

            <circle cx="900" cy="100" r="40" fill="none" stroke="#f59e0b" strokeWidth="2" opacity="0.3" />
            <rect x="880" y="80" width="40" height="40" fill="#f59e0b" opacity="0.4" rx="4" />

            {/* Connecting lines */}
            <line x1="140" y1="100" x2="450" y2="100" stroke="#06b6d4" strokeWidth="1.5" opacity="0.2" />
            <line x1="550" y1="100" x2="860" y2="100" stroke="#06b6d4" strokeWidth="1.5" opacity="0.2" />
          </svg>
        </div>
      </section>

      {/* Data Overview Section */}
      <section className="py-20 bg-gray-50 dark:bg-slate-950">
        <div className="container-xl">
          {loading ? (
            <div className="text-center py-12">
              <div className="inline-block animate-spin">
                <Clock className="w-8 h-8 text-blue-600" />
              </div>
              <p className="mt-4 text-gray-600 dark:text-gray-400">Connecting to API...</p>
            </div>
          ) : (
            <>
              <div className="text-center mb-16">
                <h2 className="text-4xl font-bold mb-4">Real-Time Insights</h2>
                <p className="text-xl text-gray-600 dark:text-gray-400">
                  Latest data from your monitoring pipeline
                </p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Recent Items Card */}
                <div className="card p-8">
                  <div className="flex items-center gap-3 mb-6">
                    <Activity className="w-6 h-6 text-blue-600 dark:text-blue-400" />
                    <h3 className="text-2xl font-bold">Latest Collected Items</h3>
                  </div>

                  {items.length > 0 ? (
                    <div className="space-y-4">
                      {items.map((item: any) => (
                        <div key={item.id} className="flex items-start gap-3 p-3 bg-gray-50 dark:bg-slate-800 rounded-lg hover:bg-gray-100 dark:hover:bg-slate-700 transition-colors">
                          <span className="text-lg flex-shrink-0">
                            {item.source === 'reddit' && '🔴'}
                            {item.source === 'youtube' && '🎬'}
                            {item.source === 'tiktok' && '🎵'}
                            {item.source === 'instagram' && '📸'}
                          </span>
                          <div className="flex-1 min-w-0">
                            <a href={item.url} target="_blank" rel="noreferrer" className="text-blue-600 dark:text-blue-400 hover:underline font-medium line-clamp-2">
                              {item.title || 'Untitled'}
                            </a>
                            <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                              {item.source} · <span className="badge-pending">{item.classification || 'pending'}</span>
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="py-8 text-center">
                      <Users className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
                      <p className="text-gray-600 dark:text-gray-400">
                        No items collected yet. Start the collection process in the dashboard.
                      </p>
                    </div>
                  )}

                  <Link href="/items" className="btn-primary mt-6 w-full text-center block">
                    View All Items
                  </Link>
                </div>

                {/* Recent Assessments Card */}
                <div className="card p-8">
                  <div className="flex items-center gap-3 mb-6">
                    <Shield className="w-6 h-6 text-green-600 dark:text-green-400" />
                    <h3 className="text-2xl font-bold">Recent Assessments</h3>
                  </div>

                  {reports.length > 0 ? (
                    <div className="space-y-4">
                      {reports.map((report: any) => (
                        <div key={report.id} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-slate-800 rounded-lg">
                          <div>
                            <p className="font-medium">{report.label || 'Assessment'}</p>
                            <p className="text-xs text-gray-500 dark:text-gray-400">Classification score</p>
                          </div>
                          <div className="flex items-center gap-2">
                            <div className="w-24 bg-gray-200 dark:bg-slate-700 rounded-full h-2">
                              <div
                                className={`h-2 rounded-full ${
                                  (report.probability || 0) > 0.7 ? 'bg-red-500' : 'bg-green-500'
                                }`}
                                style={{ width: `${(report.probability || 0) * 100}%` }}
                              />
                            </div>
                            <span className="text-sm font-semibold min-w-fit">
                              {report.probability ? (report.probability * 100).toFixed(0) : 'N/A'}%
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="py-8 text-center">
                      <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-3" />
                      <p className="text-gray-600 dark:text-gray-400">
                        No assessments yet. Run the assessment process in the dashboard.
                      </p>
                    </div>
                  )}

                  <Link href="/dashboard" className="btn-primary mt-6 w-full text-center block">
                    Run Assessment
                  </Link>
                </div>
              </div>
            </>
          )}
        </div>
      </section>

      {/* Alert Stream Section */}
      <section className="py-20 bg-white dark:bg-slate-900">
        <div className="container-xl">
          <h2 className="text-3xl font-bold mb-8">Live Alert Stream</h2>
          <AlertStream />
        </div>
      </section>

      {/* CTA Section */}
      <section className="bg-gradient-to-r from-blue-600 to-indigo-600 dark:from-blue-900 dark:to-indigo-900 text-white py-16">
        <div className="container-xl text-center">
          <h2 className="text-3xl font-bold mb-4">Ready to Monitor Health Trends?</h2>
          <p className="text-xl text-blue-50 mb-8">
            Access the full monitoring dashboard with real-time data and advanced filtering.
          </p>
          <Link href="/dashboard" className="inline-block px-8 py-3 bg-white text-blue-600 font-semibold rounded-lg hover:bg-blue-50 transition-colors">
            Go to Dashboard →
          </Link>
        </div>
      </section>
    </main>
  )
}
