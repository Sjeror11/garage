// The spare wheel and the car's own jack and lug wrench: in the trunk, and in use at the wheel
const J = { file: 'spare', spare: true };
const jack = E => { const n = `sill_jack_${E.toLowerCase()}_`, p = (id, name, node) => ({ ['sillJack' + E + id]: { name, nodes: [n + node], ...J } }); return {
  ...p('', 'Jack base', 'base'), ...p('LowerA', 'Jack, lower arm', 'lower_a'), ...p('LowerB', 'Jack, lower arm', 'lower_b'), ...p('UpperA', 'Jack, upper arm', 'upper_a'), ...p('UpperB', 'Jack, upper arm', 'upper_b'),
  ...p('Saddle', 'Jack head', 'saddle'), ...p('NutA', 'Jack joint', 'nut_a'), ...p('NutB', 'Jack nut', 'nut_b'), ...p('Screw', 'Jack screw', 'screw'), ...p('Handle', 'Jack handle', 'handle'),
}; };
const tireSpecs = [['Size', 'T105/70D15', 'check'], ['Pressure', '60 psi (420 kPa)'], ['Top speed', '50 mph (80 km/h)']];
const mounted = E => { const n = `spare_mounted_${E.toLowerCase()}`; return {
  ['spareMounted' + E]: { name: 'Spare wheel', nodes: [n], ...J },
  [`spareMounted${E}Tire`]: { name: 'Spare tire', nodes: [n + '_tire'], specs: tireSpecs, ...J },
  [`spareMounted${E}Valve`]: { name: 'Spare tire valve', nodes: [n + '_valve'], ...J },
  ['lugWrench' + E]: { name: 'Lug wrench', nodes: ['lug_wrench_' + E.toLowerCase()], ...J },
  ['diagonalChocks' + E]: { name: 'Wheel chocks', nodes: ['diagonal_chocks_' + E.toLowerCase()], specs: [['Quantity', '2']], ...J },
}; };
export default {
  spareWheel: { name: 'Spare wheel', file: 'spare', nodes: ['spare_wheel'] },
  spareTire: { name: 'Spare tire', file: 'spare', nodes: ['spare_tire'], specs: tireSpecs },
  spareValve: { name: 'Spare tire valve', file: 'spare', nodes: ['spare_valve'] },
  spareHoldDown: { name: 'Spare wheel hold-down bolt', file: 'spare', nodes: ['spare_hold_down'], axis: [0.009, 0.992, -0.129], specs: [['Torque', 'No value given']] },
  spareHoldWrench: { name: 'Lug wrench', nodes: ['spare_hold_wrench'], ...J },
  spareJack: { name: 'Jack', file: 'spare', nodes: ['spare_jack'] },
  spareJackWingBolt: { name: 'Jack wing bolt', file: 'spare', nodes: ['spare_jack_wing_bolt'], axis: [-0.016, 0.978, -0.208], specs: [['Torque', 'No value given. Snug, by hand']] },
  spareJackBracket: { name: 'Jack bracket', file: 'spare', nodes: ['spare_jack_bracket'] },
  spareJackHandle: { name: 'Jack handle', file: 'spare', nodes: ['spare_jack_handle'], specs: [['Place', 'Beside the jack', 'check']] },
  spareLugWrench: { name: 'Lug wrench', file: 'spare', nodes: ['spare_lug_wrench'], specs: [['Place', 'Driver’s side of the trunk', 'check']] },
  trunkMat: { name: 'Trunk mat', file: 'spare', nodes: ['spare_trunk_mat'] },
  ...mounted('Front'), ...mounted('Rear'), ...jack('Front'), ...jack('Rear'),
};
