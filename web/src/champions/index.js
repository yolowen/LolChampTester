// The roster. A champion is one folder with an index.js; list it here and it appears in the picker.
export const CHAMPIONS = {
  kit: { name: 'Kit', load: () => import('./kit/index.js') },
  blockout: { name: 'Blockout (template)', load: () => import('./blockout/index.js') },
};
