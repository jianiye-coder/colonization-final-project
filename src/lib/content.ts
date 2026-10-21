import charactersJson from '../content/characters.json'
import npcsJson from '../content/npcs.json'
import scenarioJson from '../content/scenario.json'
import artifactsJson from '../content/artifacts.json'
import placesJson from '../content/places.json'
import compareJson from '../content/compare.json'
import pagesJson from '../content/pages.json'

export type Tag = 'fact' | 'interpretation' | 'fiction'
export type CharId = 'C1' | 'C2' | 'C3'

export type Outfit = { coat: string; trousers: string; skin: string; hat: string; hatColor: string }

export type Character = {
  id: string; seal: string; role: string
  locked?: string; lockNote?: string
  name?: string; age?: number; origin?: string; work?: string; legal?: string; civic?: string
  question?: string; goal?: string; outfit?: Outfit; startCards?: string[]
}
export type Playable = Required<Omit<Character, 'locked' | 'lockNote'>> & { id: CharId }

export type DialogueOption = {
  id: string; label: string; for: string[]
  locked?: Partial<Record<CharId | 'default', string>>
  reply: Partial<Record<CharId, string>>
  tag: string; basis?: string; unlocks: string[]
}
export type Npc = {
  id: string; name: string; role: string; composite: boolean; bio: string
  position: number[]; outfit: Outfit
  attitude: Record<CharId, string>; greeting: Record<CharId, string>
  options: DialogueOption[]
}

export type Choice = { label: string; next?: string; locked?: string }
export type StoryNode = { time?: string; text: string; tag: string; choices?: Choice[]; next?: string; record?: string; end?: boolean }
export type AftermathOption = {
  id: string; label: string; for: string[]
  locked: Partial<Record<CharId, string>>; result: Partial<Record<CharId, string>>
  tag: string; unlocks: string[]
}
export type Scenario = {
  id: string; title: string; question: string
  frame: { text: string; tag: string; cards: string[] }
  paths: Record<CharId, { start: string; nodes: Record<string, StoryNode> }>
  history: { text: string; tag: string; cards: string[] }
  aftermath: { prompt: string; options: AftermathOption[] }
}
export type Artifact = {
  id: string; title: string; year: string; type: string; tag: string
  summary: string; connection: string; source: string; link: string | null; license: string; hint: string
}
export type Place = { id: string; name: string; inGame: boolean; text: string; tag: string; cards: string[] }

export const characters = charactersJson as Character[]
export const playable = characters.filter((c) => !c.locked) as Playable[]
export const npcs = npcsJson as Npc[]
export const scenario = scenarioJson as unknown as Scenario
export const artifacts = artifactsJson as Artifact[]
export const places = placesJson as Place[]
export const compare = compareJson as {
  questions: ({ q: string } & Record<CharId, string>)[]
  places: ({ place: string } & Record<CharId, string>)[]
}
export const pages = pagesJson

export const getPlayable = (id: string | null | undefined) => playable.find((c) => c.id === id)
export const getNpc = (id: string | null | undefined) => npcs.find((n) => n.id === id)
export const getArtifact = (id: string) => artifacts.find((a) => a.id === id)
