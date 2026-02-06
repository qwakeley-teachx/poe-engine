import { SolveResponse } from '@/lib/types'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Zap, TrendingUp } from 'lucide-react'
import { PolicyView } from './PolicyView'

interface ResultsDisplayProps {
  results: SolveResponse
}

export function ResultsDisplay({ results }: ResultsDisplayProps) {
  const formatNumber = (n: number) => {
    if (n >= 1_000_000) {
      return `${(n / 1_000_000).toFixed(2)}M`
    }
    if (n >= 1_000) {
      return `${(n / 1_000).toFixed(1)}K`
    }
    return n.toFixed(1)
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Zap className="h-5 w-5" />
          Forged Path
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-6">
        {/* Stats */}
        <div className="grid grid-cols-2 gap-3 max-w-md">
          <div className="bg-gradient-to-br from-forge-primary/10 to-transparent rounded-xl p-4 text-center border border-forge-primary/20">
            <div className="flex items-center justify-center gap-1.5 mb-2">
              <TrendingUp className="h-3.5 w-3.5 text-forge-primary" />
              <p className="text-xs text-forge-text-muted uppercase tracking-wider font-medium">Expected Cost</p>
            </div>
            <p className="text-2xl font-bold text-forge-primary">
              {formatNumber(results.expected_cost)}
            </p>
          </div>
          <div className="bg-forge-surface rounded-xl p-4 text-center border border-forge-border">
            <div className="flex items-center justify-center gap-1.5 mb-2">
              <Zap className="h-3.5 w-3.5 text-forge-accent" />
              <p className="text-xs text-forge-text-muted uppercase tracking-wider font-medium">Avg Steps</p>
            </div>
            <p className="text-2xl font-bold text-forge-text">
              {formatNumber(results.expected_steps)}
            </p>
          </div>
        </div>

        {/* Policy View */}
        <PolicyView policy={results.policy} />
      </CardContent>
    </Card>
  )
}
