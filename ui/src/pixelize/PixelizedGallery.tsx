import type { UseQueryResult } from '@tanstack/react-query';
import { EmptyState } from '@/components/empty-state/EmptyState';
import { Progress } from '@/components/progress/Progress';
import type { LibraryItem } from '@/library/library-view';
import type { MadeTarget } from '@/made/made-client';
import { MadeGrid, MadeTile } from '@/made/MadeTile';
import { ViewsArt } from '@/made/TileArt';
import type { Pixelized } from './pixelize-client';
import { pixelizedItem, tileText } from './pixelized-view';

type PixelizedQuery = UseQueryResult<{ pixelized: Pixelized[] }>;

// Slow enough to compare: a second on the pixel art, a second on the original.
const COMPARE_FPS = 1;

interface TileProps {
  made: Pixelized;
  onOpen: (item: LibraryItem) => void;
  onDelete: (target: MadeTarget) => void;
}

// Under the pointer the tile flips between the pixel art and the picture it came from.
function PixelizedTile({ made, onOpen, onDelete }: TileProps) {
  const item = pixelizedItem(made);

  return (
    <MadeTile
      title={item.title}
      subtitle={tileText(made)}
      target={item.made!}
      fps={COMPARE_FPS}
      art={(frame, onCount) => (
        <ViewsArt title={item.title} views={made.pictures} frame={frame} onCount={onCount} />
      )}
      onOpen={() => onOpen(item)}
      onDelete={onDelete}
    />
  );
}

function GalleryError({ query }: { query: PixelizedQuery }) {
  const retry = (
    <button
      className="pill-button pill-button--glass"
      type="button"
      onClick={() => query.refetch()}
    >
      Try again
    </button>
  );

  return (
    <EmptyState icon="warning" title="The pixelized pictures did not load" action={retry}>
      {query.error?.message} Check that the server runs, then try again.
    </EmptyState>
  );
}

interface GalleryProps {
  query: PixelizedQuery;
  onOpen: (item: LibraryItem) => void;
  onDelete: (target: MadeTarget) => void;
}

// Every picture made into pixel art, as a grid, newest first.
export function PixelizedGallery({ query, onOpen, onDelete }: GalleryProps) {
  if (query.isError) {
    return <GalleryError query={query} />;
  }

  if (!query.data) {
    return (
      <div className="create-loading">
        <Progress value={null} label="Loading the pixelized pictures" />
      </div>
    );
  }

  if (!query.data.pixelized.length) {
    return (
      <EmptyState icon="pixelize" title="Nothing pixelized yet">
        Add a picture in the inspector, then Pixelize.
      </EmptyState>
    );
  }

  return (
    <MadeGrid label="Pixelized pictures">
      {query.data.pixelized.map((made) => (
        <PixelizedTile key={made.folder} made={made} onOpen={onOpen} onDelete={onDelete} />
      ))}
    </MadeGrid>
  );
}
