import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { CharId } from './content'

export type Phase = 'morning' | 'afternoon'

type State = {
  charId: CharId | null // the life last chosen on #/select (its card is outlined there)
  phase: Phase          // the street's light and tram follow it; #/walk sets it from the story stage
  start: (id: CharId) => void
  setPhase: (p: Phase) => void
}

export const useGame = create<State>()(
  persist(
    (set) => ({
      charId: null,
      phase: 'morning',
      start: (id) => set({ charId: id, phase: 'morning' }),
      setPhase: (phase) => set({ phase }),
    }),
    {
      name: 'whose-shanghai',
      partialize: (s) => ({ charId: s.charId, phase: s.phase }),
    }
  )
)
