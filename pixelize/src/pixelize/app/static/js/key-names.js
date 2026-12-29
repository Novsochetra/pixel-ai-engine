const isMac = /Mac|iPhone|iPad/.test(navigator.platform);

export const command = isMac ? '⌘' : 'Ctrl+';
export const shift = isMac ? '⇧' : 'Shift+';
export const option = isMac ? '⌥' : 'Alt+';
