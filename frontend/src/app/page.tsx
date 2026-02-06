'use client'

import { useState } from 'react'
import { ModSelector } from '@/components/ModSelector'
import { BaseSelector } from '@/components/BaseSelector'
import { ResultsDisplay } from '@/components/ResultsDisplay'
import { CurrencySelector, ALL_CURRENCIES } from '@/components/CurrencySelector'
import { SolveResponse } from '@/lib/types'
import { solveCraft } from '@/lib/api'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Loader2, Flame, Sparkles, Coins, Settings2, Package } from 'lucide-react'

export default function Home() {
  const [itemBaseId, setItemBaseId] = useState('20')
  const [selectedMods, setSelectedMods] = useState<number[]>([])
  const [enabledCurrencies, setEnabledCurrencies] = useState<Set<string>>(
    new Set(ALL_CURRENCIES.map((c) => c.id))
  )
  const [currencyCosts, setCurrencyCosts] = useState<Record<string, number>>({})
  const [results, setResults] = useState<SolveResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [allowExtraMods, setAllowExtraMods] = useState(false)
  const [exactMod, setExactMod] = useState(false)

  const handleBaseChange = (baseId: string) => {
    setItemBaseId(baseId)
    setSelectedMods([]) // Clear mods when base changes
    setResults(null)
  }

  const handleToggleCurrency = (currency: string) => {
    setEnabledCurrencies((prev) => {
      const next = new Set(prev)
      if (next.has(currency)) {
        next.delete(currency)
      } else {
        next.add(currency)
      }
      return next
    })
  }

  const handleCostChange = (currency: string, cost: number) => {
    setCurrencyCosts((prev) => ({ ...prev, [currency]: cost }))
  }

  const handleSolve = async () => {
    if (selectedMods.length === 0) {
      setError('Please select at least one modifier')
      return
    }
    if (enabledCurrencies.size === 0) {
      setError('Please enable at least one currency')
      return
    }

    setLoading(true)
    setError(null)

    try {
      // Only include costs that differ from default (1)
      const costs: Record<string, number> = {}
      for (const [currency, cost] of Object.entries(currencyCosts)) {
        if (cost !== 1 && cost > 0) {
          costs[currency] = cost
        }
      }

      const response = await solveCraft({
        item_base_id: itemBaseId,
        wanted_mods: selectedMods,
        enabled_currencies: Array.from(enabledCurrencies),
        currency_costs: Object.keys(costs).length > 0 ? costs : undefined,
        allow_extra_mods: allowExtraMods,
        exact_mod: exactMod,
      })
      setResults(response)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to solve')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-forge-bg">
      {/* Header */}
      <header className="border-b border-forge-border bg-forge-surface/50 backdrop-blur-md sticky top-0 z-50">
        <div className="container mx-auto px-4 py-5 max-w-6xl">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-gradient-to-br from-forge-primary to-forge-primary-dark shadow-forge-glow">
              <Flame className="h-6 w-6 text-forge-bg" />
            </div>
            <div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-forge-primary-light via-forge-primary to-forge-primary-dark bg-clip-text text-transparent">
                Poe Forge
              </h1>
              <p className="text-forge-text-muted text-sm">
                Optimal crafting paths, forged with precision
              </p>
            </div>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-4 py-8 max-w-4xl">
        <div className="space-y-6">
          {/* Base Type Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Package className="h-5 w-5" />
                Select Base Type
              </CardTitle>
            </CardHeader>
            <CardContent>
              <BaseSelector
                selectedBaseId={itemBaseId}
                onBaseChange={handleBaseChange}
              />
            </CardContent>
          </Card>

          {/* Mod Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Sparkles className="h-5 w-5" />
                Select Target Modifiers
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ModSelector
                itemBaseId={itemBaseId}
                selectedMods={selectedMods}
                onSelectionChange={setSelectedMods}
                exactMod={exactMod}
              />
            </CardContent>
          </Card>

          {/* Currency Selection */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Coins className="h-5 w-5" />
                Available Currencies
              </CardTitle>
            </CardHeader>
            <CardContent>
              <CurrencySelector
                enabledCurrencies={enabledCurrencies}
                currencyCosts={currencyCosts}
                onToggle={handleToggleCurrency}
                onCostChange={handleCostChange}
              />
            </CardContent>
          </Card>

          {/* Strategy Options */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Settings2 className="h-5 w-5" />
                Strategy Options
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <label className="flex items-center gap-3 cursor-pointer group">
                  <input
                    type="checkbox"
                    checked={allowExtraMods}
                    onChange={(e) => setAllowExtraMods(e.target.checked)}
                    className="w-5 h-5 rounded border-forge-border bg-forge-bg text-forge-primary focus:ring-forge-primary/50 focus:ring-2 cursor-pointer"
                  />
                  <div>
                    <span className="text-forge-text font-medium group-hover:text-forge-primary transition-colors">
                      Allow Extra Mods
                    </span>
                    <p className="text-forge-text-muted text-sm">
                      Accept items with additional unwanted modifiers
                    </p>
                  </div>
                </label>
                <label className="flex items-center gap-3 cursor-pointer group">
                  <input
                    type="checkbox"
                    checked={exactMod}
                    onChange={(e) => setExactMod(e.target.checked)}
                    className="w-5 h-5 rounded border-forge-border bg-forge-bg text-forge-primary focus:ring-forge-primary/50 focus:ring-2 cursor-pointer"
                  />
                  <div>
                    <span className="text-forge-text font-medium group-hover:text-forge-primary transition-colors">
                      Exact Tier Match
                    </span>
                    <p className="text-forge-text-muted text-sm">
                      Require the exact tier selected (not tier or better)
                    </p>
                  </div>
                </label>
              </div>
            </CardContent>
          </Card>

          {/* Solve Button */}
          <Button
            onClick={handleSolve}
            disabled={loading || selectedMods.length === 0 || enabledCurrencies.size === 0}
            className="w-full"
            size="lg"
          >
            {loading ? (
              <>
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                Forging optimal path...
              </>
            ) : (
              <>
                <Flame className="mr-2 h-5 w-5" />
                Forge Optimal Path
              </>
            )}
          </Button>

          {error && (
            <div className="bg-red-900/20 border border-red-800/50 rounded-lg p-4 text-red-400 text-sm backdrop-blur-sm">
              {error}
            </div>
          )}

          {/* Results */}
          {results && <ResultsDisplay results={results} />}
        </div>
      </div>
    </main>
  )
}
