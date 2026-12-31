import { AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import type { Reading } from '@/api/sudokuApi';

interface Props {
  review: Reading;
  onApply: () => void;
  disabled: boolean;
}

export default function PhotoReview({ review, onApply, disabled }: Props) {
  const hints = review.suggestions ?? [];
  const count = review.lowConfidenceCells?.length ?? 0;
  if (!count && review.consistent !== false) return null;

  return (
    <div role="status" className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950">
      <p className="flex items-center gap-2 font-semibold">
        <AlertCircle className="size-4 shrink-0" />
        {review.consistent === false
          ? 'These clues have no solution.'
          : 'Check the highlighted cells against the photo.'}
      </p>
      {hints.length ? (
        <>
          <p className="mt-2">Compare the suggested changes with the photo before applying them.</p>
          <ul className="my-3 space-y-1">
            {hints.map(({ row, col, previous, digit }) => (
              <li key={row * 9 + col} className="flex items-center justify-between">
                <span>Row {row + 1}, column {col + 1}</span>
                <strong>{previous} → {digit}</strong>
              </li>
            ))}
          </ul>
          <Button type="button" size="sm" onClick={onApply} disabled={disabled}>
            {hints.length === 1 ? 'Apply suggestion' : 'Apply both suggestions'}
          </Button>
        </>
      ) : review.consistent === false && (
        <p className="mt-2">
          {count ? 'Start with the highlighted cells.' : 'Check each digit against the photo.'}
          {' '}Select a cell to edit it.
        </p>
      )}
    </div>
  );
}
