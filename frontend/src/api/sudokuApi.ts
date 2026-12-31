import axios from 'axios'

const client = (import.meta.env.VITE_BACKEND_URL || 'https://sudoku-solver-egtr.onrender.com').replace(/\/+$/, '')

export type Algorithm = 'bitmask' | 'mrv' | 'dlx'

export const predictGrid = async (file: File) => {
  try {
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await axios(`${client}/predict`, {
      method: 'POST',
      headers: {
        'Content-Type': 'multipart/form-data'
      },
      data: formData
    });
    
    const data = response.data;
    if (!Array.isArray(data?.grid)) {
      console.error('Invalid API response:', data);
      throw new Error('Invalid API response');
    }

    return { 
      grid: data.grid,
      lowConfidenceCells: data.lowConfidenceCells || []
    }
  } catch (error) {
    console.error('Error in prediction:', error);
    throw error;
  }
};

export const solveGrid = async (grid: Array<Array<number | null>>, algorithm: Algorithm) => {
  try {
    const response = await axios(`${client}/solve`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      data: {
        algorithm,
        grid: grid.map(row => row.map(value => value ?? 0))
      }
    });
    
    const data = response.data;
    if (!data) {
      console.error('Invalid API response:', data);
      throw new Error('Invalid API response');
    }

    return { 
      solved_grid: data.grid
    }
  } catch (error) {
    console.error('Error in solving:', error);
    throw error;
  }
};
