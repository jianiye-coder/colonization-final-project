import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { getPlayable, type CharId } from './content'

export type Phase = 'morning' | 'afternoon' | 'done'
export type Completion = { records: string[]; aftermath: string }
type Panel = null | { kind: 'dialogue'; npc: string } | { kind: 'scenario' } | { kind: 'archive'; tab: 'cards' | 'places'; card?: string } | { kind: 'people' }

type State = {
  charId: CharId | null
  phase: Phase
  asked: string[]            // "N1:news" — current run only
  cards: Record<string, CharId[]> // card id -> identities that found it
  completed: Partial<Record<CharId, Completion>>
  panel: Panel
  nearest: string | null
  toasts: { id: number; text: string }[]
  start: (id: CharId) => void
  ask: (npc: string, option: string, unlocks: string[]) => void
  unlock: (ids: string[]) => void
  setPhase: (p: Phase) => void
  complete: (c: Completion) => void
  open: (p: Panel) => void
  close: () => void
  setNearest: (id: string | null) => void
  toast: (text: string) => void
  resetAll: () => void
}

let toastId = 0
// World-space labels (drei Html) live outside React's DOM tree; hide them with a root class while any panel is open.
const markPanel = (on: boolean) => document.documentElement.classList.toggle('panel-open', on)

export const useGame = create<State>()(
  persist(
    (set, get) => ({
      charId: null,
      phase: 'morning',
      asked: [],
      cards: {},
      completed: {},
      panel: null,
      nearest: null,
      toasts: [],
      start: (id) => {
        set({ charId: id, phase: 'morning', asked: [], panel: null, nearest: null })
        get().unlock(getPlayable(id)?.startCards ?? [])
      },
      ask: (npc, option, unlocks) => {
        const key = `${npc}:${option}`
        if (!get().asked.includes(key)) set({ asked: [...get().asked, key] })
        get().unlock(unlocks)
      },
      unlock: (ids) => {
        const who = get().charId
        if (!who) return
        const cards = { ...get().cards }
        const fresh: string[] = []
        for (const id of ids) {
          const found = cards[id] ?? []
          if (!found.length) fresh.push(id)
          if (!found.includes(who)) cards[id] = [...found, who]
        }
        set({ cards })
        fresh.forEach((id) => get().toast(`New archive card · ${id}`))
      },
      setPhase: (phase) => set({ phase }),
      complete: (c) => {
        const who = get().charId
        if (!who) return
        set({ completed: { ...get().completed, [who]: c }, phase: 'done' })
      },
      open: (panel) => { set({ panel }); markPanel(!!panel) },
      close: () => { set({ panel: null }); markPanel(false) },
      setNearest: (nearest) => { if (get().nearest !== nearest) set({ nearest }) },
      toast: (text) => {
        const id = ++toastId
        set({ toasts: [...get().toasts, { id, text }] })
        setTimeout(() => set({ toasts: get().toasts.filter((t) => t.id !== id) }), 3200)
      },
      resetAll: () => set({ charId: null, phase: 'morning', asked: [], cards: {}, completed: {}, panel: null }),
    }),
    {
      name: 'whose-shanghai',
      partialize: (s) => ({ charId: s.charId, phase: s.phase, asked: s.asked, cards: s.cards, completed: s.completed }),
    }
  )
)

/** NPCs the player has actually questioned in this run. */
export const talkedTo = (asked: string[]) => new Set(asked.map((k) => k.split(':')[0]))
