import { ModListResponse, SolveRequest, SolveResponse, BasesResponse } from './types'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export async function getBases(): Promise<BasesResponse> {
  const res = await fetch(`${API_BASE}/api/craft/bases`)
  
  if (!res.ok) {
    throw new Error(`Failed to fetch bases: ${res.statusText}`)
  }
  
  return res.json()
}

export async function getModifiers(itemBaseId: string): Promise<ModListResponse> {
  const res = await fetch(`${API_BASE}/api/craft/mods/${itemBaseId}`)
  
  if (!res.ok) {
    throw new Error(`Failed to fetch modifiers: ${res.statusText}`)
  }
  
  return res.json()
}

export async function solveCraft(request: SolveRequest): Promise<SolveResponse> {
  const res = await fetch(`${API_BASE}/api/craft/solve`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  })
  
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(error.detail || 'Failed to solve')
  }
  
  return res.json()
}
