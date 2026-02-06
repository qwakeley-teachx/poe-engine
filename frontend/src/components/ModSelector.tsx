'use client'

import { useEffect, useState, useMemo } from 'react'
import { getModifiers } from '@/lib/api'
import { ModifierInfo } from '@/lib/types'
import { Button } from '@/components/ui/button'
import { X, ChevronDown, ChevronUp, Search } from 'lucide-react'

interface ModSelectorProps {
  itemBaseId: string
  selectedMods: number[]
  onSelectionChange: (mods: number[]) => void
  exactMod: boolean
}

interface GroupedMod {
  name: string
  affix: 'prefix' | 'suffix'
  tiers: ModifierInfo[]
}

export function ModSelector({
  itemBaseId,
  selectedMods,
  onSelectionChange,
  exactMod,
}: ModSelectorProps) {
  const [modifiers, setModifiers] = useState<ModifierInfo[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState('')

  useEffect(() => {
    if (!itemBaseId) return

    setLoading(true)
    setError(null)

    getModifiers(itemBaseId)
      .then((res) => {
        setModifiers(res.modifiers)
      })
      .catch((e) => {
        setError(e.message)
        setModifiers([])
      })
      .finally(() => {
        setLoading(false)
      })
  }, [itemBaseId])

  // Group mods by name, with tiers as sub-options
  const groupedMods = useMemo(() => {
    const groups: Record<string, GroupedMod> = {}
    
    for (const mod of modifiers) {
      if (!groups[mod.name]) {
        groups[mod.name] = {
          name: mod.name,
          affix: mod.affix as 'prefix' | 'suffix',
          tiers: [],
        }
      }
      groups[mod.name].tiers.push(mod)
    }

    // Sort tiers by tier number (lower = better)
    for (const group of Object.values(groups)) {
      group.tiers.sort((a, b) => a.tier - b.tier)
    }

    return Object.values(groups)
  }, [modifiers])

  const filteredGroups = useMemo(() => {
    if (!filter) return groupedMods
    const lowerFilter = filter.toLowerCase()
    return groupedMods.filter((g) => g.name.toLowerCase().includes(lowerFilter))
  }, [groupedMods, filter])

  const prefixGroups = filteredGroups.filter((g) => g.affix === 'prefix')
  const suffixGroups = filteredGroups.filter((g) => g.affix === 'suffix')

  const handleSelectTiers = (modIndices: number[]) => {
    const newMods = modIndices.filter((idx) => !selectedMods.includes(idx))
    if (newMods.length > 0) {
      onSelectionChange([...selectedMods, ...newMods])
    }
  }

  const handleRemoveTiers = (modIndices: number[]) => {
    const toRemove = new Set(modIndices)
    onSelectionChange(selectedMods.filter((m) => !toRemove.has(m)))
  }

  const handleRemoveMod = (modIndex: number) => {
    onSelectionChange(selectedMods.filter((m) => m !== modIndex))
  }

  const getSelectedModInfo = (index: number) => {
    return modifiers.find((m) => m.index === index)
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-12 text-forge-text-muted">
        <div className="relative">
          <div className="animate-spin rounded-full h-8 w-8 border-2 border-forge-border border-t-forge-primary"></div>
        </div>
        <span className="ml-3">Loading modifiers...</span>
      </div>
    )
  }

  if (error) {
    return <p className="text-red-400 py-4">{error}</p>
  }

  return (
    <div className="space-y-6">
      {/* Search */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-forge-text-dim" />
        <input
          type="text"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Search modifiers..."
          className="w-full bg-forge-bg border border-forge-border rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-forge-primary/50 focus:border-forge-primary transition-all placeholder:text-forge-text-dim"
        />
      </div>

      {/* Selected Mods */}
      {selectedMods.length > 0 && (
        <div className="space-y-3">
          <h4 className="text-sm font-semibold text-forge-primary flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-forge-primary animate-pulse"></span>
            Selected Modifiers ({selectedMods.length})
          </h4>
          <div className="space-y-2">
            {/* Group selected mods by name to avoid duplicates */}
            {(() => {
              const selectedByName: Record<string, ModifierInfo[]> = {}
              for (const idx of selectedMods) {
                const mod = getSelectedModInfo(idx)
                if (!mod) continue
                if (!selectedByName[mod.name]) {
                  selectedByName[mod.name] = []
                }
                selectedByName[mod.name].push(mod)
              }
              return Object.entries(selectedByName).map(([name, mods]) => {
                // Sort by tier to get range
                const sorted = [...mods].sort((a, b) => a.tier - b.tier)
                const bestTier = sorted[0]
                const worstTier = sorted[sorted.length - 1]
                const tierLabel = sorted.length === 1 
                  ? `T${bestTier.tier}` 
                  : `T${bestTier.tier}-T${worstTier.tier}`
                
                return (
                  <div
                    key={name}
                    className="flex items-center justify-between bg-gradient-to-r from-forge-primary/10 to-transparent border border-forge-primary/30 rounded-lg px-4 py-3 group"
                  >
                    <div className="flex-1">
                      <span className="text-forge-primary font-medium">{name}</span>
                      <span className="text-forge-text-muted text-sm ml-2 px-1.5 py-0.5 bg-forge-border/50 rounded">
                        {tierLabel}
                      </span>
                      {sorted.length === 1 && bestTier.values && (
                        <span className="text-forge-text-dim text-sm ml-2">
                          {bestTier.values}
                        </span>
                      )}
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => handleRemoveTiers(mods.map(m => m.index))}
                      className="text-red-400 hover:text-red-300 hover:bg-red-900/20 opacity-60 group-hover:opacity-100 transition-opacity"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                )
              })
            })()}
          </div>
        </div>
      )}

      {/* Mod Selection Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Prefixes */}
        <div>
          <h3 className="text-sm font-semibold text-forge-prefix mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-forge-prefix"></span>
            Prefixes ({prefixGroups.length})
          </h3>
          <div className="space-y-1 max-h-[400px] overflow-y-auto pr-2">
            {prefixGroups.map((group) => (
              <ModGroupRow
                key={group.name}
                group={group}
                selectedMods={selectedMods}
                onSelectTiers={handleSelectTiers}
                onRemoveTiers={handleRemoveTiers}
                exactMod={exactMod}
              />
            ))}
          </div>
        </div>

        {/* Suffixes */}
        <div>
          <h3 className="text-sm font-semibold text-forge-suffix mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-forge-suffix"></span>
            Suffixes ({suffixGroups.length})
          </h3>
          <div className="space-y-1 max-h-[400px] overflow-y-auto pr-2">
            {suffixGroups.map((group) => (
              <ModGroupRow
                key={group.name}
                group={group}
                selectedMods={selectedMods}
                onSelectTiers={handleSelectTiers}
                onRemoveTiers={handleRemoveTiers}
                exactMod={exactMod}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

function ModGroupRow({
  group,
  selectedMods,
  onSelectTiers,
  onRemoveTiers,
  exactMod,
}: {
  group: GroupedMod
  selectedMods: number[]
  onSelectTiers: (indices: number[]) => void
  onRemoveTiers: (indices: number[]) => void
  exactMod: boolean
}) {
  const [isExpanded, setIsExpanded] = useState(false)
  
  // Check if any tier of this mod is already selected
  const selectedTiersInGroup = group.tiers.filter((t) => selectedMods.includes(t.index))
  const isSelected = selectedTiersInGroup.length > 0
  // For display, show the best (lowest number) selected tier
  const bestTier = isSelected 
    ? selectedTiersInGroup.reduce((best, t) => t.tier < best.tier ? t : best)
    : null
  
  const isPrefix = group.affix === 'prefix'

  const handleRowClick = () => {
    setIsExpanded(!isExpanded)
  }

  const handleTierSelect = (tier: ModifierInfo) => {
    // First, remove any previously selected tiers from this group
    const previouslySelected = group.tiers
      .filter((t) => selectedMods.includes(t.index))
      .map((t) => t.index)
    if (previouslySelected.length > 0) {
      onRemoveTiers(previouslySelected)
    }

    if (exactMod) {
      // Exact mode: only select the specific tier
      onSelectTiers([tier.index])
    } else {
      // Non-exact mode: select this tier and all tiers below (higher tier number = worse)
      // e.g., selecting T1 gives T1, selecting T3 gives T1, T2, T3
      const tiersToSelect = group.tiers
        .filter((t) => t.tier >= tier.tier)
        .map((t) => t.index)
      onSelectTiers(tiersToSelect)
    }
    setIsExpanded(false)
  }

  // Use explicit classes for Tailwind to detect
  const selectedRowClasses = isPrefix
    ? 'bg-forge-prefix/10 border border-forge-prefix/30 hover:bg-forge-prefix/15'
    : 'bg-forge-suffix/10 border border-forge-suffix/30 hover:bg-forge-suffix/15'
  
  const selectedTextClass = isPrefix ? 'text-forge-prefix' : 'text-forge-suffix'

  return (
    <div className="rounded-lg overflow-hidden">
      {/* Main row - clickable to expand */}
      <button
        onClick={handleRowClick}
        className={`
          w-full flex items-center gap-3 p-3 text-left transition-all duration-200
          ${isSelected 
            ? selectedRowClasses
            : 'bg-forge-surface hover:bg-forge-card border border-transparent hover:border-forge-border'
          }
          ${isExpanded ? 'rounded-t-lg rounded-b-none' : 'rounded-lg'}
        `}
      >
        <div className="flex-1 min-w-0">
          <p className={`text-sm truncate font-medium ${isSelected ? selectedTextClass : 'text-forge-text'}`}>
            {group.name}
          </p>
          {isSelected && bestTier && (
            <p className="text-xs text-forge-text-muted mt-0.5">
              {exactMod ? (
                <>T{bestTier.tier} · {bestTier.values || '—'}</>
              ) : (
                <>T{bestTier.tier}+ · {selectedTiersInGroup.length} tier{selectedTiersInGroup.length > 1 ? 's' : ''}</>
              )}
            </p>
          )}
        </div>
        
        <div className={`p-1 rounded transition-colors ${isExpanded ? 'bg-forge-border/50' : ''}`}>
          {isExpanded ? (
            <ChevronUp className="h-4 w-4 text-forge-text-muted" />
          ) : (
            <ChevronDown className="h-4 w-4 text-forge-text-muted" />
          )}
        </div>
      </button>

      {/* Expanded tier options */}
      {isExpanded && (
        <div className="bg-forge-bg border-x border-b border-forge-border rounded-b-lg overflow-hidden">
          {group.tiers.map((tier) => {
            const isTierSelected = selectedMods.includes(tier.index)
            const tierSelectedBg = isPrefix ? 'bg-forge-prefix/20 text-forge-prefix' : 'bg-forge-suffix/20 text-forge-suffix'
            const tierBadgeBg = isPrefix ? 'bg-forge-prefix/30' : 'bg-forge-suffix/30'
            
            return (
              <button
                key={tier.index}
                onClick={() => handleTierSelect(tier)}
                className={`
                  w-full flex items-center justify-between px-4 py-2.5 text-left transition-all
                  ${isTierSelected ? tierSelectedBg : 'hover:bg-forge-card text-forge-text'}
                `}
              >
                <div className="flex items-center gap-3">
                  <span className={`text-xs font-semibold px-2 py-0.5 rounded ${isTierSelected ? tierBadgeBg : 'bg-forge-border/50'}`}>
                    T{tier.tier}
                  </span>
                  <span className="text-sm text-forge-text-muted">
                    {tier.values || '—'}
                  </span>
                </div>
                {isTierSelected && (
                  <span className={`text-xs ${selectedTextClass}`}>Selected</span>
                )}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}
