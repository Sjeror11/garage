// Console lid lock job. Goes into data/parts.js
export default {
  conlock_lid_outer: { name: 'Console lid', file: 'conlock', nodes: ['conlock_lid_outer'], number: 'NC72-64-450E-02', specs: [['Sold as', 'Whole lid'], ['Color code', '02, black']], anchor: [0.2, -1.99, -17.2], was: { conlock_lid_outer: [0, -2.18, -17.7] } },
  conlock_lid_inner: { name: 'Lid inner panel', file: 'conlock', nodes: ['conlock_lid_inner'], specs: [['Held by', '9 clips', 'check']], anchor: [-0.2, -2.25, -17.4], was: { conlock_lid_inner: [-0.01, -2.22, -17.67] } },
  conlock_cushions: { name: 'Lid cushions', file: 'conlock', nodes: ['conlock_cushions'], number: 'B092-64-046', specs: [['Count', '2']] },
  conlock_hinge_pin: { name: 'Lid hinge pin', file: 'conlock', nodes: ['conlock_hinge_pin'], specs: [['Location', 'Rear end of the lid', 'check']], axis: [0, 0, -1] },
  conlock_latch: { name: 'Finger latch', file: 'conlock', nodes: ['conlock_latch'], number: 'NC72-64-453B-02', specs: [['From Mazda', 'Discontinued', 'check'], ['Print material', 'ABS'], ['Location', 'Driver’s side edge of the lid', 'check']] },
  conlock_latch_base: { name: 'Finger latch plate', file: 'conlock', nodes: ['conlock_latch_base'], specs: [['Fastened by', '1 screw']] },
  conlock_latch_spring: { name: 'Finger latch spring', file: 'conlock', nodes: ['conlock_latch_spring'], specs: [['Count', '1', 'check']] },
  conlock_latch_screw: { name: 'Finger latch screw', file: 'conlock', nodes: ['conlock_latch_screw'], specs: [['Screws', '1'], ['Tool', 'Phillips screwdriver'], ['Torque', 'No value given. Snug, by hand']], axis: [0, -1, 0], manual: [4527] },
  conlock_stay: { name: 'Lid catch', file: 'conlock', nodes: ['conlock_stay'], number: 'N066-64-452-02', specs: [['Also called', 'Console lid stopper'], ['From Mazda', 'Discontinued', 'check'], ['Print material', 'ABS'], ['Pocket', 'Opens to the rear', 'check']], anchor: [-0.07, -2.45, -18.65], was: { conlock_stay: [-0.3, -2.49, -18.68] } },
  conlock_stay_screws: { name: 'Lid catch screws', file: 'conlock', nodes: ['conlock_stay_screws'], specs: [['Screws', '2'], ['Tool', 'Phillips screwdriver'], ['Torque', 'No value given. Snug, by hand']], anchor: [0.13, -2.33, -18.67], axis: [0, -1, 0], manual: [4527], was: { conlock_stay_screws: [-0.06, -2.26, -18.67] } },
  conlock_lock_body: { name: 'Lid lock', file: 'conlock', nodes: ['conlock_lock_body'], number: 'N1Y1-76-2B0', specs: [['Sold as', 'Lock with key'], ['Fastened by', '2 screws from below']], anchor: [-0.13, -2.4, -19.05], was: { conlock_lock_body: [-0.09, -2.27, -19.04] } },
  conlock_lock_barrel: { name: 'Key cylinder', file: 'conlock', nodes: ['conlock_lock_barrel'], specs: [['Turn to lock', 'A quarter turn', 'check']], anchor: [-0.13, -2.03, -19.04], axis: [0, 1, 0], was: { conlock_lock_barrel: [-0.13, -2.24, -19.04] } },
  conlock_lock_pin: { name: 'Lock pin', file: 'conlock', nodes: ['conlock_lock_pin'], specs: [['Moves', 'About 1 cm', 'check']], anchor: [-0.06, -2.42, -18.83], was: { conlock_lock_pin: [-0.06, -2.42, -18.98] } },
  conlock_lock_screws: { name: 'Lid lock screws', file: 'conlock', nodes: ['conlock_lock_screws'], specs: [['Screws', '2'], ['Tool', 'Phillips screwdriver'], ['Torque', 'No value given. Snug, by hand']], anchor: [0.07, -2.25, -19], axis: [0, -1, 0], manual: [4527], was: { conlock_lock_screws: [-0.09, -2.19, -19.05] } },
  conlock_key: { name: 'Key', file: 'conlock', nodes: ['conlock_key'], spare: true, anchor: [-0.13, -1.85, -19.04], axis: [0, 1, 0], was: { conlock_key: [-0.13, -2, -19.04] } },
};
