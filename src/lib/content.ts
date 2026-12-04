import charactersJson from '../content/characters.json'
import artifactsJson from '../content/artifacts.json'
import placesJson from '../content/places.json'
import pagesJson from '../content/pages.json'

export type Tag = 'fact' | 'interpretation' | 'fiction'
export type CharId = 'C1' | 'C2' | 'C3'

export type Character = {
  id: string; seal: string; role: string
  name?: string; age?: number; portrait?: string; accent?: string
  origin?: string; home?: string; since?: number; work?: string; legal?: string; civic?: string; court?: string; vote?: string
  question?: string; goal?: string
}
export type Playable = Required<Character> & { id: CharId }

export type Artifact = {
  id: string; title: string; year: string; type: string; tag: string
  summary: string; connection: string; source: string; link: string | null; license: string; hint: string
}
export type Place = { id: string; name: string; inGame: boolean; text: string; tag: string; cards: string[] }

export const characters = charactersJson as Character[]
export const playable = characters as Playable[]
export const artifacts = artifactsJson as Artifact[]
export const places = placesJson as Place[]
export const pages = pagesJson

