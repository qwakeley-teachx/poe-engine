'use client'

import { useEffect, useState, useMemo } from 'react'
import { getBases } from '@/lib/api'
import { Category, BaseType } from '@/lib/types'
import { ChevronDown, Search } from 'lucide-react'
import Image from 'next/image'

interface BaseSelectorProps {
  selectedBaseId: string
  onBaseChange: (baseId: string) => void
}

export function BaseSelector({ selectedBaseId, onBaseChange }: BaseSelectorProps) {
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedCategory, setSelectedCategory] = useState<string>('')
  const [searchQuery, setSearchQuery] = useState('')
  const [isOpen, setIsOpen] = useState(false)

  useEffect(() => {
    getBases()
      .then((res) => {
        setCategories(res.categories)
        // Find the category containing the selected base
        if (selectedBaseId) {
          for (const cat of res.categories) {
            if (cat.bases.some((b) => b.id === selectedBaseId)) {
              setSelectedCategory(cat.id)
              break
            }
          }
        }
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [selectedBaseId])

  const currentCategory = useMemo(
    () => categories.find((c) => c.id === selectedCategory),
    [categories, selectedCategory]
  )

  const filteredBases = useMemo(() => {
    if (!currentCategory) return []
    const query = searchQuery.toLowerCase()
    return currentCategory.bases.filter(
      (base) =>
        base.name.toLowerCase().includes(query) ||
        base.items.some((item) => item.name.toLowerCase().includes(query))
    )
  }, [currentCategory, searchQuery])

  const selectedBase = useMemo(() => {
    for (const cat of categories) {
      const base = cat.bases.find((b) => b.id === selectedBaseId)
      if (base) return base
    }
    return null
  }, [categories, selectedBaseId])

  const handleCategoryChange = (catId: string) => {
    setSelectedCategory(catId)
    setSearchQuery('')
  }

  const handleBaseSelect = (base: BaseType) => {
    onBaseChange(base.id)
    setIsOpen(false)
  }

  if (loading) {
    return (
      <div className="animate-pulse bg-forge-surface rounded-lg p-4">
        <div className="h-10 bg-forge-border rounded"></div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-red-400 text-sm p-2 bg-red-900/20 rounded-lg border border-red-800/50">
        Failed to load bases: {error}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {/* Selected Base Display */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center gap-3 p-3 bg-forge-bg border border-forge-border rounded-lg hover:border-forge-primary/50 transition-all"
      >
        {selectedBase?.icon && (
          <Image
            src={selectedBase.icon}
            alt={selectedBase.name}
            width={32}
            height={32}
            className="rounded"
            unoptimized
          />
        )}
        <div className="flex-1 text-left">
          <div className="text-forge-text font-medium">
            {selectedBase?.name || 'Select a base type...'}
          </div>
          {selectedBase && (
            <div className="text-forge-text-muted text-xs">
              {selectedBase.items.length} item{selectedBase.items.length !== 1 ? 's' : ''}
            </div>
          )}
        </div>
        <ChevronDown
          className={`h-5 w-5 text-forge-text-muted transition-transform ${isOpen ? 'rotate-180' : ''}`}
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div className="bg-forge-surface border border-forge-border rounded-lg overflow-hidden shadow-lg">
          {/* Category Tabs */}
          <div className="flex flex-wrap gap-1 p-2 border-b border-forge-border bg-forge-bg/50">
            {categories.map((cat) => (
              <button
                key={cat.id}
                onClick={() => handleCategoryChange(cat.id)}
                className={`px-3 py-1.5 text-xs font-medium rounded-md transition-all ${
                  selectedCategory === cat.id
                    ? 'bg-forge-primary text-forge-bg'
                    : 'text-forge-text-muted hover:text-forge-text hover:bg-forge-border/50'
                }`}
              >
                {cat.name}
              </button>
            ))}
          </div>

          {/* Search */}
          <div className="p-2 border-b border-forge-border">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-forge-text-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search bases..."
                className="w-full pl-9 pr-3 py-2 bg-forge-bg border border-forge-border rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-forge-primary/50"
              />
            </div>
          </div>

          {/* Base List */}
          <div className="max-h-64 overflow-y-auto">
            {filteredBases.length === 0 ? (
              <div className="p-4 text-center text-forge-text-muted text-sm">
                {currentCategory ? 'No bases found' : 'Select a category'}
              </div>
            ) : (
              <div className="p-2 space-y-1">
                {filteredBases.map((base) => (
                  <button
                    key={base.id}
                    onClick={() => handleBaseSelect(base)}
                    className={`w-full flex items-center gap-3 p-2 rounded-md transition-all text-left ${
                      selectedBaseId === base.id
                        ? 'bg-forge-primary/20 border border-forge-primary/30'
                        : 'hover:bg-forge-border/50'
                    }`}
                  >
                    {base.icon ? (
                      <Image
                        src={base.icon}
                        alt={base.name}
                        width={28}
                        height={28}
                        className="rounded"
                        unoptimized
                      />
                    ) : (
                      <div className="w-7 h-7 bg-forge-border rounded flex items-center justify-center text-xs text-forge-text-muted">
                        ?
                      </div>
                    )}
                    <div className="flex-1 min-w-0">
                      <div className="text-sm font-medium text-forge-text truncate">
                        {base.name}
                      </div>
                      <div className="text-xs text-forge-text-muted">
                        {base.items.length} item{base.items.length !== 1 ? 's' : ''}
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
