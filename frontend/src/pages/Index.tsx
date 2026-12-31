
import { useState } from 'react';
import Header from '@/components/Header';
import ImageUploader from '@/components/ImageUploader';
import SudokuGrid from '@/components/SudokuGrid';
import { useSudokuSolver } from '@/hooks/useSudokuSolver';
import { Button } from '@/components/ui/button';
import { RotateCw, Play, RefreshCw, X } from 'lucide-react';

const Index = () => {
  const [uploadedImage, setUploadedImage] = useState<File | null>(null);
  
  const {
    algorithm,
    setAlgorithm,
    grid,
    originalGrid,
    lowConfidenceCells,
    isProcessing,
    isSolving,
    showGrid,
    startManualEntry,
    processImage,
    solvePuzzle,
    resetGrid,
    clearGrid,
    updateGrid
  } = useSudokuSolver();

  const handleProcessImage = () => {
    if (uploadedImage) {
      processImage(uploadedImage);
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="container px-4 py-8 max-w-4xl mx-auto">
        <Header />
        
        <main className="space-y-8">
          {(!showGrid || uploadedImage) && (
            <fieldset disabled={isProcessing || isSolving}>
              <ImageUploader onImageUpload={file => {
                setUploadedImage(file);
                if (file && showGrid) clearGrid();
              }} />
            </fieldset>
          )}
          
          {uploadedImage && !showGrid && (
            <div className="flex justify-center animate-fade-in">
              <Button
                className="button-primary"
                onClick={handleProcessImage}
                disabled={isProcessing}
              >
                {isProcessing ? (
                  <>
                    <RotateCw className="mr-2 h-4 w-4 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>Process Image</>
                )}
              </Button>
            </div>
          )}
          
          {!showGrid && (
            <div className="flex justify-center">
              <Button variant="outline" disabled={isProcessing} onClick={startManualEntry}>
                Enter puzzle manually
              </Button>
            </div>
          )}

          {showGrid && (
            <div className="space-y-6 animate-fade-in">
              <p className="text-center text-sm text-muted-foreground">
                Check the digits before solving. Leave unknown cells blank.
              </p>
              <SudokuGrid
                grid={grid}
                originalGrid={originalGrid}
                isLoading={isSolving}
                lowConfidenceCells={lowConfidenceCells}
                onGridChange={updateGrid}
              />
              
              <label className="flex items-center justify-center gap-3 text-sm font-medium">
                Algorithm
                <select
                  className="h-10 rounded-md border border-input bg-background px-3"
                  value={algorithm}
                  disabled={isSolving}
                  onChange={event => setAlgorithm(event.target.value as typeof algorithm)}
                >
                  <option value="bitmask">Optimized bitmasking</option>
                  <option value="mrv">Bitmasking + MRV</option>
                  <option value="dlx">Dancing Links</option>
                </select>
              </label>

              <div className="flex flex-wrap gap-3 justify-center">
                <Button
                  variant="default"
                  className="flex items-center gap-2"
                  onClick={solvePuzzle}
                  disabled={isSolving}
                >
                  {isSolving ? (
                    <>
                      <RotateCw className="h-4 w-4 animate-spin" />
                      Solving...
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4" />
                      Solve Puzzle
                    </>
                  )}
                </Button>
                
                <Button
                  variant="secondary"
                  className="flex items-center gap-2"
                  onClick={resetGrid}
                  disabled={isSolving}
                >
                  <RefreshCw className="h-4 w-4" />
                  Reset
                </Button>
                
                <Button
                  variant="outline"
                  className="flex items-center gap-2"
                  onClick={clearGrid}
                  disabled={isSolving}
                >
                  <X className="h-4 w-4" />
                  Clear
                </Button>
              </div>
              
              {lowConfidenceCells.length > 0 && (
                <div className="text-sm text-muted-foreground text-center">
                  <p>
                    Highlighted cells have low confidence. Please verify and correct if needed.
                  </p>
                </div>
              )}
            </div>
          )}
        </main>
        
        <footer className="mt-16 text-center text-sm text-muted-foreground">
          <p>
            Use the keyboard to navigate the grid. Arrow keys to move between cells.
          </p>
        </footer>
      </div>
    </div>
  );
};

export default Index;
