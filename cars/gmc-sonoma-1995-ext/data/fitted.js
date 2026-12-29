// Optional equipment toggles shown under "My car" for the 1995 GMC Sonoma Extended Cab.
export default {
  canopy: {
    name: 'Bed canopy',
    now: 'LEER canopy',
    options: { open: 'Open bed' },
    takesOff: { open: ['leerCanopy'] },
  },
  dashSpeakers: { name: 'Dash corner speakers', now: 'None', options: { added: 'Added, wired with the doors' } },
};
