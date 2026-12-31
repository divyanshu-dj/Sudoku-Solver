import { useState } from 'react';
import { toast } from '@/hooks/use-toast';
import { predictGrid, solveGrid, type Algorithm, type Reader, type Reading } from '@/api/sudokuApi';

export type SudokuGrid = Array<Array<number | null>>;
const emptyGrid = (): SudokuGrid => Array.from({ length: 9 }, () => Array(9).fill(null));

export const useSudokuSolver = () => {
  const [algorithm, setAlgorithm] = useState<Algorithm>('bitmask');
  const [reader, setReader] = useState<Reader>('v2');
  const [reading, setReading] = useState<Reading | null>(null);
  const [grid, setGrid] = useState<SudokuGrid>(emptyGrid);
  const [originalGrid, setOriginalGrid] = useState<SudokuGrid>(emptyGrid);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSolving, setIsSolving] = useState(false);
  const [showGrid, setShowGrid] = useState(false);

  // A hint only applies to the exact board that produced it.
  const reviewing = reading && grid.every((row, r) =>
    row.every((value, c) => (value ?? 0) === reading.grid[r][c]));
  const review = reviewing ? reading : null;

  const processImage = async (file: File) => {
    try {
      setIsProcessing(true);
      const result = await predictGrid(file, reader);
      setReading(result);
      setGrid(result.grid);
      setOriginalGrid(result.grid);
      setShowGrid(true);
    } catch (error) {
      toast({
        title: 'Could not read the puzzle',
        description: error instanceof Error ? error.message : 'Try a clearer image.',
        variant: 'destructive',
      });
    } finally {
      setIsProcessing(false);
    }
  };

  const applySuggestions = () => {
    if (!review?.suggestions?.length) return;
    const corrected = grid.map(row => [...row]);
    for (const { row, col, digit } of review.suggestions) {
      corrected[row][col] = digit;
    }
    setGrid(corrected);
  };

  const solvePuzzle = async () => {
    try {
      setIsSolving(true);
      const response = await solveGrid(grid, algorithm);
      if (response.solved_grid) {
        if (grid.some(row => row.some(value => !value))) setOriginalGrid(grid);
        setGrid(response.solved_grid);
        toast({ title: 'Puzzle solved', description: 'Reset restores your clues.' });
      } else {
        toast({ title: 'No solution found', description: 'Check the digits and try again.', variant: 'destructive' });
      }
    } catch {
      toast({ title: 'Could not reach the solver', description: 'Please try again.', variant: 'destructive' });
    } finally {
      setIsSolving(false);
    }
  };

  const clearGrid = () => {
    setGrid(emptyGrid());
    setOriginalGrid(emptyGrid());
    setReading(null);
    setShowGrid(false);
  };

  return {
    algorithm, setAlgorithm, reader, setReader, reading, review, applySuggestions,
    grid, originalGrid, isProcessing, isSolving, showGrid, processImage, solvePuzzle, clearGrid,
    startManualEntry: () => setShowGrid(true),
    resetGrid: () => setGrid(originalGrid),
    updateGrid: setGrid,
  };
};
