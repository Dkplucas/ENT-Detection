import type { ReactNode } from 'react'
import './globals.css'
import Navigation from './components/Navigation'

export const metadata = {
  title: 'ENT Trend Dashboard',
  description: 'Real-time Pediatric ENT trend detection dashboard',
  viewport: 'width=device-width, initial-scale=1',
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="bg-gray-50 dark:bg-slate-950 transition-colors duration-300">
        <Navigation />
        <main className="min-h-screen pt-4 pb-8">
          {children}
        </main>
        <footer className="bg-white dark:bg-slate-900 border-t border-gray-200 dark:border-slate-800 mt-12">
          <div className="container-xl py-6 text-center text-sm text-gray-500 dark:text-gray-400">
            <p>ENT Trend Detection Dashboard © 2026 • GSoC Project</p>
          </div>
        </footer>
      </body>
    </html>
  )
}
