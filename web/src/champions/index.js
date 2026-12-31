// The roster. A champion is one folder with an index.js; list it here and it appears in the picker.
export const CHAMPIONS = {
  kit: { name: 'Borea', load: () => import('./kit/index.js') },
  hadal: { name: 'Hadal (in progress)', load: () => import('./hadal/index.js') },
  blockout: { name: 'Blockout (template)', load: () => import('./blockout/index.js') },
};
/** Who the computer can play in a match; the first is the default. */
export const OPPONENTS = {
  guardian: { name: 'Stone Guardian', load: () => import('./guardian/index.js') },
  hadal: { name: 'Hadal', load: CHAMPIONS.hadal.load },
};
/** A saved or typed choice, or the default if there is no such opponent. */
export const opponent = id => Object.hasOwn(OPPONENTS, id ?? '') ? id : Object.keys(OPPONENTS)[0];
/** The Controls panel's lines for the ability keys: a champion's own (`controls`), or the plain rule. */
export const abilityHelp = def => def.controls ?? [['Q W E R', 'Abilities, toward the cursor']];
