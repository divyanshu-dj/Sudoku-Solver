import { useState } from 'react';
import { toast } from '@/hooks/use-toast';
import { predictGrid, solveGrid, type Algorithm } from '@/api/sudokuApi';

export type SudokuGrid = Array<Array<number | null>>;

export const useSudokuSolver = () => {
  const [algorithm, setAlgorithm] = useState<Algorithm>('bitmask');
  const [grid, setGrid] = useState<SudokuGrid>(
    Array(9).fill(null).map(() => Array(9).fill(null))
  );
  
  // Original grid as processed from the image (used to mark original cells)
  const [originalGrid, setOriginalGrid] = useState<SudokuGrid>(
    Array(9).fill(null).map(() => Array(9).fill(null))
  );
  
  // Loading states
  const [isProcessing, setIsProcessing] = useState(false);
  const [isSolving, setIsSolving] = useState(false);
  
  // Cells with low confidence from the ML model
  const [lowConfidenceCells, setLowConfidenceCells] = useState<Array<[number, number]>>([]);
  
  // The grid can come from an image or be entered manually.
  const [showGrid, setShowGrid] = useState(false);
  
  // Function to process an uploaded image
  const processImage = async (file: File) => {
    try {
      setIsProcessing(true);
      
      // Call the predict function directly
      const response = await predictGrid(file);
      
      const processedGrid = response.grid;
      const uncertainCells = response.lowConfidenceCells || [];
      
      setGrid(processedGrid);
      setOriginalGrid(processedGrid.map(row => [...row]));
      setLowConfidenceCells(uncertainCells);
      setShowGrid(true);
      
      toast({
        title: "Success",
        description: "Sudoku puzzle processed successfully",
        variant: "default",
      });
    } catch (error) {
      console.error('Error processing image:', error);
      toast({
        title: "Error",
        description: "Failed to process the image. Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsProcessing(false);
    }
  };
  
  // Function to solve the current grid
  const solvePuzzle = async () => {
    try {
      setIsSolving(true);
      
      // Call the solve function directly with the grid
      const response = await solveGrid(grid, algorithm);
      
      if (response.solved_grid) {
        // Keep the submitted clues so Reset also works after manual corrections.
        if (grid.some(row => row.some(value => !value))) {
          setOriginalGrid(grid.map(row => [...row]));
        }
        setGrid(response.solved_grid);
        toast({
          title: "Success",
          description: "Puzzle solved successfully!",
          variant: "default",
        });
      } else {
        toast({
          title: "Error",
          description: "No solution found. Check the digits and try again.",
          variant: "destructive",
        });
      }
    } catch (error) {
      console.error('Error solving puzzle:', error);
      toast({
        title: "Error",
        description: "Failed to solve the puzzle. Please try again.",
        variant: "destructive",
      });
    } finally {
      setIsSolving(false);
    }
  };
  
  // Function to reset the grid to the original state
  const resetGrid = () => {
    setGrid(originalGrid.map(row => [...row]));
    toast({
      title: "Info",
      description: "Grid reset to original state",
      variant: "default",
    });
  };
  
  // Function to clear the grid entirely
  const clearGrid = () => {
    setGrid(Array(9).fill(null).map(() => Array(9).fill(null)));
    setOriginalGrid(Array(9).fill(null).map(() => Array(9).fill(null)));
    setLowConfidenceCells([]);
    setShowGrid(false);
    toast({
      title: "Info",
      description: "Grid cleared",
      variant: "default",
    });
  };
  
  return {
    algorithm,
    setAlgorithm,
    grid,
    originalGrid,
    lowConfidenceCells,
    isProcessing,
    isSolving,
    showGrid,
    startManualEntry: () => setShowGrid(true),
    processImage,
    solvePuzzle,
    resetGrid,
    clearGrid,
    updateGrid: setGrid
  };
};