import { AS_IT_IS, openFiles } from './documents.js';
import { byId } from './dom.js';
import { state } from './store.js';

let opensAsItIs = false;

// Finished art, such as a sheet of effects, is opened with every pixel as it is.
export function chooseFiles(asItIs) {
  opensAsItIs = asItIs;
  byId('file').click();
}

export function listenToOpening(onError) {
  const stage = byId('stage');
  const open = (files, settings) => openFiles([...files].filter((file) => file.type.startsWith('image/')), onError, settings);

  byId('file').addEventListener('change', async ({ target }) => {
    await open(target.files, opensAsItIs ? { ...state.settings, width: AS_IT_IS } : undefined);
    target.value = '';
  });
  stage.addEventListener('dragover', (event) => {
    event.preventDefault();
    stage.dataset.dragging = 'true';
  });
  stage.addEventListener('dragleave', () => (stage.dataset.dragging = 'false'));
  stage.addEventListener('drop', (event) => {
    event.preventDefault();
    stage.dataset.dragging = 'false';
    open(event.dataTransfer.files);
  });
}
