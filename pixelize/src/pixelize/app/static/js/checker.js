let pattern = null;
let patternTheme = '';

function checkerPattern(context) {
  const tile = document.createElement('canvas');
  tile.width = tile.height = 16;
  const tileContext = tile.getContext('2d');
  const styles = getComputedStyle(document.documentElement);
  tileContext.fillStyle = styles.getPropertyValue('--checker-light');
  tileContext.fillRect(0, 0, 16, 16);
  tileContext.fillStyle = styles.getPropertyValue('--checker-dark');
  tileContext.fillRect(0, 0, 8, 8);
  tileContext.fillRect(8, 8, 8, 8);

  return context.createPattern(tile, 'repeat');
}

export function drawChecker(context, rect) {
  const { theme } = document.documentElement.dataset;
  if (patternTheme !== theme) {
    pattern = checkerPattern(context);
    patternTheme = theme;
  }

  context.fillStyle = pattern;
  context.fillRect(rect.x, rect.y, rect.width, rect.height);
}
