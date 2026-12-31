import { useState } from 'react';
import Header from '@/components/Header';
import ImageUploader from '@/components/ImageUploader';
import PhotoReview from '@/components/PhotoReview';
import SudokuGrid from '@/components/SudokuGrid';
import { useSudokuSolver } from '@/hooks/useSudokuSolver';
import { Button } from '@/components/ui/button';
import { Play, RefreshCw, RotateCw, ScanLine, X } from 'lucide-react';

const Index = () => {
  const [uploadedImage, setUploadedImage] = useState<File | null>(null);
  const {
    algorithm, setAlgorithm, reader, setReader, reading, review, applySuggestions,
    grid, originalGrid, isProcessing, isSolving, showGrid, startManualEntry,
    processImage, solvePuzzle, resetGrid, clearGrid, updateGrid,
  } = useSudokuSolver();
  const busy = isProcessing || isSolving;
  const comparing = showGrid && uploadedImage;
  const repeat = reading?.version !== reader;

  return (
    <div className="min-h-screen bg-background text-foreground">
      <div className="container mx-auto max-w-5xl px-4 pb-10">
        <Header />
        <main className={comparing ? 'grid gap-8 md:grid-cols-2 md:gap-10' : 'mx-auto max-w-xl'}>
          {(!showGrid || uploadedImage) && (
            <fieldset disabled={busy} className="min-w-0 space-y-5">
              <legend className="sr-only">Photo reader</legend>
              <div className="mx-auto flex max-w-md items-center justify-between gap-2">
                <span className="text-sm font-semibold">Photo reader</span>
                <div className="flex gap-1 rounded-lg bg-muted p-1" role="group" aria-label="Photo reader">
                  {(['v2', 'v1'] as const).map(version => (
                    <button
                      type="button"
                      key={version}
                      aria-pressed={reader === version}
                      onClick={() => setReader(version)}
                      className="rounded-md px-3 py-2 text-sm font-medium text-muted-foreground aria-pressed:bg-background aria-pressed:text-foreground aria-pressed:shadow-sm"
                    >
                      {version === 'v2' ? 'V2 · New' : 'V1 · Original'}
                    </button>
                  ))}
                </div>
              </div>
              <ImageUploader
                rotation={reading?.rotation ?? 0}
                onImageUpload={file => {
                  setUploadedImage(file);
                  if (file && showGrid) clearGrid();
                }}
              />

              {uploadedImage && (!reading || repeat) && (
                <div className="space-y-2 text-center">
                  <Button onClick={() => processImage(uploadedImage)}>
                    {isProcessing ? <RotateCw className="animate-spin" /> : <ScanLine />}
                    {isProcessing ? 'Reading puzzle…' : reading ? `Read with ${reader.toUpperCase()}` : 'Process Image'}
                  </Button>
                  {reading && <p className="text-xs text-muted-foreground">Reading again replaces the current grid.</p>}
                </div>
              )}
              {!showGrid && (
                <div className="text-center">
                  <Button variant="outline" onClick={startManualEntry}>Enter puzzle manually</Button>
                </div>
              )}
            </fieldset>
          )}

          {showGrid && (
            <section className="mx-auto w-full min-w-0 max-w-md animate-fade-in space-y-4" aria-label="Sudoku puzzle">
              <div className="text-center text-sm text-muted-foreground" aria-live="polite">
                {reading && (
                  <p className="mb-1 font-semibold text-foreground">
                    {reading.version.toUpperCase()} read {reading.grid.flat().filter(Boolean).length} clues
                    {!!reading.rotation && ` · Rotated ${reading.rotation}° counterclockwise`}
                  </p>
                )}
                Select a cell to edit it. Leave unknown cells blank.
              </div>
              {review && <PhotoReview review={review} onApply={applySuggestions} disabled={busy} />}
              <SudokuGrid
                grid={grid}
                originalGrid={originalGrid}
                isLoading={busy}
                lowConfidenceCells={review?.lowConfidenceCells}
                onGridChange={updateGrid}
              />
              <label className="flex items-center justify-center gap-3 text-sm font-medium">
                Algorithm
                <select
                  className="h-10 min-w-0 rounded-md border border-input bg-background px-3"
                  value={algorithm}
                  disabled={busy}
                  onChange={event => setAlgorithm(event.target.value as typeof algorithm)}
                >
                  <option value="bitmask">Optimized bitmasking</option>
                  <option value="mrv">Bitmasking + MRV</option>
                  <option value="dlx">Dancing Links</option>
                </select>
              </label>
              <div className="flex flex-wrap justify-center gap-2">
                <Button onClick={solvePuzzle} disabled={busy}>
                  {isSolving ? <RotateCw className="animate-spin" /> : <Play />}
                  {isSolving ? 'Solving…' : 'Solve Puzzle'}
                </Button>
                <Button variant="secondary" onClick={resetGrid} disabled={busy}>
                  <RefreshCw /> Reset
                </Button>
                <Button variant="outline" onClick={clearGrid} disabled={busy}><X /> Clear</Button>
              </div>
              <p className="text-center text-xs text-muted-foreground">
                Use the arrow keys to move and Backspace to clear a cell.
              </p>
            </section>
          )}
        </main>
      </div>
    </div>
  );
};

export default Index;
