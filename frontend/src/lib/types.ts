export interface ModifierInfo {
  index: number
  name: string
  affix: 'prefix' | 'suffix'
  tier: number
  weight: number
  values: string
  mtypes: string[]
}

export interface SolveRequest {
  item_base_id: string
  wanted_mods: number[]
  currency_costs?: Record<string, number>
  enabled_currencies?: string[]
  allow_extra_mods?: boolean
  exact_mod?: boolean
}

export interface TransitionInfo {
  next_state: string[]
  probability: number
  is_terminal: boolean
}

export interface StatePolicy {
  state: string[]
  action: string
  transitions: TransitionInfo[]
}

export interface SolveResponse {
  expected_cost: number
  expected_steps: number
  policy: StatePolicy[]
}

export interface ModListResponse {
  item_base_id: string
  modifiers: ModifierInfo[]
}

export interface BaseItem {
  id: string
  name: string
  icon: string | null
  level: number | null
}

export interface BaseType {
  id: string
  name: string
  icon: string | null
  items: BaseItem[]
}

export interface Category {
  id: string
  name: string
  bases: BaseType[]
}

export interface BasesResponse {
  categories: Category[]
}
