import { registerHooks } from 'node:module';

const STATIC = new URL('../../src/pixelize/app/static/', import.meta.url);

// The reviewer's modules name the editor's by their address on the server.
registerHooks({
  resolve: (name, context, next) => next(name.startsWith('/js/') ? new URL(name.slice(1), STATIC).href : name, context),
});

// Deleting the reviewer must not break the other tests.
export const reviewerModule = (name) =>
  import(`../../src/pixelize/reviewer/static/${name}.js`).catch((error) => {
    if (error.code === 'ERR_MODULE_NOT_FOUND') {
      return null;
    }

    throw error;
  });
