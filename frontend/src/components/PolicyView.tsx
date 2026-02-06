'use client'

import { useState, useMemo } from 'react'
import { StatePolicy } from '@/lib/types'
import { getCurrencyIcon } from '@/lib/currencies'
import { Search, ChevronRight, ArrowRight, Sparkles } from 'lucide-react'
import Image from 'next/image'

interface PolicyViewProps {
  policy: StatePolicy[]
}

// Currency icon component
function CurrencyIcon({ action, size = 20 }: { action: string; size?: number }) {
  const icon = getCurrencyIcon(action)
  if (!icon) return null
  return (
    <Image
      src={icon}
      alt={action}
      width={size}
      height={size}
      className="inline-block"
      unoptimized
    />
  )
}

export function PolicyView({ policy }: PolicyViewProps) {
  const [search, setSearch] = useState('')
  const [selectedState, setSelectedState] = useState<StatePolicy | null>(null)
  const [hiddenActions, setHiddenActions] = useState<Set<string>>(new Set(['scour']))

  // Group states by action for the summary view
  const actionGroups = useMemo(() => {
    const groups = new Map<string, StatePolicy[]>()
    policy.forEach((sp) => {
      const existing = groups.get(sp.action) || []
      existing.push(sp)
      groups.set(sp.action, existing)
    })
    return groups
  }, [policy])

  // Group by number of WANTED mods for flow visualization
  const statesByDepth = useMemo(() => {
    const depths = new Map<number, StatePolicy[]>()
    policy.forEach((sp) => {
      // Count only wanted mods (not "Unwanted Mod")
      const wantedCount = sp.state.filter((mod) => mod !== 'Unwanted Mod').length
      const existing = depths.get(wantedCount) || []
      existing.push(sp)
      depths.set(wantedCount, existing)
    })
    return Array.from(depths.entries()).sort((a, b) => a[0] - b[0])
  }, [policy])

  // Filter states by search AND action visibility
  const filteredPolicy = useMemo(() => {
    let filtered = policy.filter((sp) => !hiddenActions.has(sp.action))
    if (search.trim()) {
      const lowerSearch = search.toLowerCase()
      filtered = filtered.filter(
        (sp) =>
          sp.state.some((mod) => mod.toLowerCase().includes(lowerSearch)) ||
          sp.action.toLowerCase().includes(lowerSearch)
      )
    }
    return filtered
  }, [policy, search, hiddenActions])

  const toggleActionVisibility = (action: string) => {
    setHiddenActions((prev) => {
      const next = new Set(prev)
      if (next.has(action)) {
        next.delete(action)
      } else {
        next.add(action)
      }
      return next
    })
  }

  return (
    <div className="space-y-6">
      {/* Strategy Summary */}
      <div className="bg-forge-surface/50 rounded-xl p-4 border border-forge-border">
        <h4 className="text-sm font-semibold text-forge-text mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-forge-accent" />
          Strategy Overview
        </h4>
        
        {/* Flow by wanted mod count */}
        <div className="flex items-start gap-2 overflow-x-auto pb-2">
          {statesByDepth.map(([wantedCount, states], idx) => (
            <div key={wantedCount} className="flex items-center gap-2 flex-shrink-0">
              <div className="bg-forge-bg rounded-lg p-3 border border-forge-border min-w-[120px]">
                <div className="text-[10px] uppercase tracking-wider text-forge-text-muted mb-1">
                  {wantedCount === 0 ? 'No wanted' : `${wantedCount} wanted`}
                </div>
                <div className="text-lg font-bold text-forge-text">{states.length}</div>
                <div className="text-xs text-forge-text-muted">
                  {states.length === 1 ? 'state' : 'states'}
                </div>
                {/* Show common actions at this depth */}
                <div className="mt-2 flex flex-wrap gap-1">
                  {Array.from(new Set(states.map((s) => s.action))).map((action) => (
                    <span
                      key={action}
                      className="inline-flex items-center gap-1 text-[10px] px-1.5 py-0.5 rounded bg-forge-accent/20 text-forge-accent font-medium"
                    >
                      <CurrencyIcon action={action} size={14} />
                      {action}
                    </span>
                  ))}
                </div>
              </div>
              {idx < statesByDepth.length - 1 && (
                <ChevronRight className="h-4 w-4 text-forge-text-dim flex-shrink-0" />
              )}
            </div>
          ))}
          
          {/* Goal */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <ChevronRight className="h-4 w-4 text-forge-text-dim" />
            <div className="bg-green-500/10 rounded-lg p-3 border border-green-500/30 min-w-[100px]">
              <div className="text-[10px] uppercase tracking-wider text-green-400 mb-1">
                Goal
              </div>
              <div className="text-lg font-bold text-green-400">✓</div>
              <div className="text-xs text-green-400/70">Done!</div>
            </div>
          </div>
        </div>
      </div>

      {/* Action breakdown - clickable to filter */}
      <div>
        <div className="text-xs text-forge-text-muted mb-2">Click to show/hide in table:</div>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-2">
          {Array.from(actionGroups.entries()).map(([action, states]) => {
            const isVisible = !hiddenActions.has(action)
            return (
              <button
                key={action}
                onClick={() => toggleActionVisibility(action)}
                className={`rounded-lg p-3 border text-center transition-all ${
                  isVisible
                    ? 'bg-forge-surface border-forge-border'
                    : 'bg-forge-bg/50 border-forge-border/50 opacity-50'
                }`}
              >
                <div className="flex items-center justify-center gap-2 mb-1">
                  <CurrencyIcon action={action} size={24} />
                  <span className={`text-lg font-bold ${isVisible ? 'text-forge-accent' : 'text-forge-text-dim'}`}>
                    {action}
                  </span>
                </div>
                <div className="text-xs text-forge-text-muted">
                  {states.length} state{states.length > 1 ? 's' : ''}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Search / Lookup */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-forge-text-dim" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search states... (e.g. 'life' or 'alt')"
          className="w-full bg-forge-bg border border-forge-border rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-forge-primary/50 focus:border-forge-primary transition-all"
        />
      </div>

      {/* Decision Table */}
      <div className="border border-forge-border rounded-xl overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-forge-surface border-b border-forge-border">
              <th className="text-left text-xs font-semibold text-forge-text-muted uppercase tracking-wider px-4 py-3">
                Current State
              </th>
              <th className="text-left text-xs font-semibold text-forge-text-muted uppercase tracking-wider px-4 py-3 w-32">
                Action
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-forge-border/50">
            {filteredPolicy.map((sp, idx) => (
              <tr
                key={idx}
                className={`hover:bg-forge-surface/50 transition-colors cursor-pointer ${
                  selectedState === sp ? 'bg-forge-primary/10' : ''
                }`}
                onClick={() => setSelectedState(selectedState === sp ? null : sp)}
              >
                <td className="px-4 py-3">
                  {sp.state.length === 0 ? (
                    <span className="text-forge-text-dim italic text-sm">Empty item</span>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {sp.state.map((mod, i) => (
                        <span
                          key={i}
                          className="text-xs px-2 py-1 rounded-md bg-forge-bg border border-forge-border text-forge-text"
                        >
                          {mod}
                        </span>
                      ))}
                    </div>
                  )}
                </td>
                <td className="px-4 py-3">
                  <span className="inline-flex items-center gap-2 text-sm font-semibold text-forge-accent px-3 py-1.5 bg-forge-accent/10 border border-forge-accent/20 rounded-lg">
                    <CurrencyIcon action={sp.action} size={18} />
                    {sp.action}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        
        {filteredPolicy.length === 0 && (
          <div className="px-4 py-8 text-center text-forge-text-muted text-sm">
            No states match your search
          </div>
        )}
      </div>

      <div className="text-xs text-forge-text-dim text-center">
        {policy.length} total states in policy
      </div>
    </div>
  )
}
