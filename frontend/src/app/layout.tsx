import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Poe Forge - Crafting Optimizer',
  description: 'Find the optimal crafting path for your Path of Exile items',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-forge-bg">{children}</body>
    </html>
  )
}
