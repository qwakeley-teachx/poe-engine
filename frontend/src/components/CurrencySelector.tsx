'use client'

import { CURRENCY_ICONS } from '@/lib/currencies'
import Image from 'next/image'

interface CurrencySelectorProps {
  enabledCurrencies: Set<string>
  currencyCosts: Record<string, number>
  onToggle: (currency: string) => void
  onCostChange: (currency: string, cost: number) => void
}

const ALL_CURRENCIES = [
  { id: 'transmutation', name: 'Transmutation' },
  { id: 'alteration', name: 'Alteration' },
  { id: 'augmentation', name: 'Augmentation' },
  { id: 'regal', name: 'Regal' },
  { id: 'alchemy', name: 'Alchemy' },
  { id: 'scour', name: 'Scouring' },
  { id: 'exalt', name: 'Exalted' },
  { id: 'annul', name: 'Annulment' },
  { id: 'fracturing_orb', name: 'Fracturing Orb' },
  { id: 'imprint', name: 'Imprint' },
  { id: 'prefix_to_suffix', name: 'Prefix to Suffix' },
  { id: 'suffix_to_prefix', name: 'Suffix to Prefix' },
  { id: 'prefixes_cannot_be_changed', name: 'Prefixes Cannot Be Changed' },
  { id: 'suffixes_cannot_be_changed', name: 'Suffixes Cannot Be Changed' },
]

export function CurrencySelector({ enabledCurrencies, currencyCosts, onToggle, onCostChange }: CurrencySelectorProps) {
  return (
    <div className="space-y-3">
      {ALL_CURRENCIES.map((currency) => {
        const enabled = enabledCurrencies.has(currency.id)
        const icon = CURRENCY_ICONS[currency.id]
        const cost = currencyCosts[currency.id] ?? 1
        
        return (
          <div
            key={currency.id}
            className={`
              flex items-center gap-3 px-3 py-2 rounded-lg border transition-all
              ${enabled
                ? 'bg-forge-surface border-forge-border'
                : 'bg-forge-bg/50 border-forge-border/50 opacity-50'
              }
            `}
          >
            <button
              onClick={() => onToggle(currency.id)}
              className="flex items-center gap-2 flex-1 text-left"
            >
              {icon && (
                <Image
                  src={icon}
                  alt={currency.name}
                  width={24}
                  height={24}
                  className={enabled ? 'opacity-100' : 'opacity-50'}
                  unoptimized
                />
              )}
              <span className={`text-sm font-medium ${enabled ? 'text-forge-text' : 'text-forge-text-dim'}`}>
                {currency.name}
              </span>
            </button>
            
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-forge-text-muted">Cost:</span>
              <input
                type="number"
                min="0"
                step="0.1"
                value={cost}
                onChange={(e) => onCostChange(currency.id, parseFloat(e.target.value) || 0)}
                disabled={!enabled}
                className={`
                  w-20 px-2 py-1 text-sm rounded border text-right
                  ${enabled
                    ? 'bg-forge-bg border-forge-border text-forge-text focus:outline-none focus:ring-1 focus:ring-forge-accent'
                    : 'bg-forge-bg/50 border-forge-border/50 text-forge-text-dim cursor-not-allowed'
                  }
                `}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}

export { ALL_CURRENCIES }
