import axios from 'axios'

const client = (import.meta.env.VITE_BACKEND_URL || 'https://sudoku-solver-egtr.onrender.com').replace(/\/+$/, '')

export type Algorithm = 'bitmask' | 'mrv' | 'dlx'
export type Reader = 'v1' | 'v2'

export interface Reading {
  grid: number[][]
  version: Reader
  rotation?: number
  consistent?: boolean
  lowConfidenceCells?: [number, number][]
  suggestions?: {row: number, col: number, previous: number, digit: number}[]
}

export const predictGrid = async (file: File, version: Reader): Promise<Reading> => {
  const form = new FormData()
  form.append('file', file)
  form.append('version', version)
  try {
    const { data } = await axios.post(`${client}/predict`, form)
    if (data?.error) throw new Error(data.error)
    if (!Array.isArray(data?.grid) || data.version !== version) {
      throw new Error('The requested reader is unavailable. Try again or enter the clues manually.')
    }
    return data
  } catch (error) {
    if (axios.isAxiosError(error)) {
      throw new Error(error.response?.data?.error || 'Could not read the photo. Please try again.')
    }
    throw error
  }
}

export const solveGrid = async (grid: Array<Array<number | null>>, algorithm: Algorithm) => {
  const { data } = await axios.post(`${client}/solve`, {
    algorithm,
    grid: grid.map(row => row.map(value => value ?? 0))
  })
  return { solved_grid: data.grid }
}
