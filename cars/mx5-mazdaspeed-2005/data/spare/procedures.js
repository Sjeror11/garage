// Swap a flat tire for the spare wheel. Order, torque and limits follow the owner's manual and the service manual.
// Written for the driver's side. `side: 'both'` marks what there is once on the car.
import poses from './poses.js';
import { lidOpen } from '../trunk/procedures.js';

const once = { side: 'both' };
const car = { from: [25, 1.5, 15], at: [0, -4.5, -10.5], wide: true };
const matView = { from: [-3.4, 9.5, -39.5], at: [0, -2.4, -28] };
const spareView = { from: [-4, 16, -39], at: [0.2, -0.5, -29.6] };
const trunk = { from: [-2.2, 6.4, -33.6], at: [0.2, -2.8, -28.6] }, jackPlace = { from: [-0.2, 2.6, -31.4], at: [-2.7, -3.0, -28.9] }, wrenchPlace = { from: [0.6, 3.6, -31.6], at: [5.8, -3.1, -29.6] }, boltPlace = { from: [1.6, 2.4, -32.2], at: [0.5, -2.9, -28.9] };
const out = { mat: [[0, 0.8, -0.3], [0, 4.5, -7]], handle: [[0, 0.5, 0], [0, 3.6, -2.4]], jack: [[0, 0.7, 0], [0.4, 3.8, -2.4]], wrench: [[0, 0.4, 0.6], [-2.8, 3.8, 1.6]], spare: [[0, 3.4, 0.2], [0, 5.4, -5]] };
const nuts = [['Quantity', '4']], torque = ['Torque', '66–86 ft-lb (89–117 N·m)'], spareAir = ['Spare tire', '60 psi (420 kPa)'];

const spots = { Front: { y: -4.53, z: -1.77, sill: -9.5 }, Rear: { y: -4.53, z: -24.42, sill: -19.39 } };
const jackIds = E => ['', 'LowerA', 'LowerB', 'UpperA', 'UpperB', 'Saddle', 'NutA', 'NutB', 'Screw', 'Handle'].map(k => 'sillJack' + E + k);
const wheel = E => ['wheel', 'tire', 'valve', 'wheelCap'].map(k => k + E), spare = E => ['', 'Tire', 'Valve'].map(k => 'spareMounted' + E + k);
const away = [[0.8, 0, 0], [2.6, 0, 0]], off = [[1, 0, 0], [3.4, 0, 0]];
const views = E => { const { z, sill } = spots[E], k = E === 'Front' ? 1 : -1; return {
  wheel: { from: [17.5, -2.6, z + 5 * k], at: [7.4, -4.6, z] },
  nuts: { from: [13.6, -3.4, z + 2.2 * k], at: [7.8, -4.5, z] },
  jack: { from: [16.5, -4.6, sill + 5.5 * k], at: [7.6, -6.4, sill] },
  point: { from: [11.6, -7.0, sill + 2.6 * k], at: [6.95, -6.3, sill] },
  chocks: { from: [-17.5, -3.2, (E === 'Front' ? spots.Rear.z - 6.5 : spots.Front.z + 6.5)], at: [-7.2, -6.0, E === 'Front' ? spots.Rear.z : spots.Front.z] },
}; };
// the spare wheel is thinner at the hub, so the nuts sit deeper
const deeper = E => ({ parts: ['lugNuts' + E, 'lugWrench' + E], move: [-0.04, 0, 0] });

const raise = E => { const v = views(E), other = E === 'Front' ? 'Rear' : 'Front', p = poses[E], base = 'sillJack' + E, rest = jackIds(E).slice(1); return {
  name: 'Raise the car', safety: ['roadside', 'nobodyInside', 'tireJack'],
  steps: [
    { part: 'diagonalChocks' + other, do: `Block the ${other.toLowerCase()} wheel on the other side of the car, in front and behind.`, tools: ['chocks2'], stuck: ['Large stones or pieces of wood work too.', 'It is the wheel diagonally opposite the flat tire.'], view: v.chocks, fits: ['diagonalChocks' + other], was: { diagonalChocksRear: [-7.2, -6.75, -24.42], diagonalChocksFront: [-7.08, -6.75, -1.77] } },
    { part: 'lugNuts' + E, with: ['lugWrench' + E], do: 'Loosen each lug nut one turn. Leave the nuts on.', tools: ['lugWrench'], specs: [...nuts, ['Turn', 'One turn counterclockwise']], stuck: ['The tire must still touch the ground, or the wheel turns with the wrench.', 'If a nut needs a key, it is a wheel lock. Loosen it first, with the key pushed on squarely.', 'If a nut is tight, push down on the end of the wrench with your weight.'], view: v.nuts, fits: ['lugWrench' + E], removes: ['lugWrench' + E], was: { lugNutsFront: [7.74, -4.53, -1.77], lugNutsRear: [7.87, -4.53, -24.42] } },
    { part: base, with: rest, do: `Set the jack under the side sill, ${E === 'Front' ? 'behind the front wheel' : 'in front of the rear wheel'}.`, tools: ['carJack'], specs: [['Jack at', 'Seam under the sill, between the two notches']], stuck: ['Set it on firm, level ground, with nothing under it.', 'If it is too tall, turn the screw counterclockwise.'], view: v.jack, pose: p.low, fits: jackIds(E), motion: { kind: 'fit', out: [[2.5, 0, 0], [6, 0, 0]] }, was: { sillJackFront: [6.91, -7.27, -9.5], sillJackRear: [6.91, -7.27, -19.39] } },
    { part: base + 'Saddle', with: jackIds(E).filter(k => k !== base + 'Saddle'), do: 'Turn the handle clockwise until the jack head touches the sill.', tools: ['carJack'], specs: [['Handle', 'Hooked into the eye of the screw'], ['Seam', 'In the slot of the jack head']], stuck: ['The seam must sit in the slot between the two notches.', 'The jack must stand upright.'], view: v.point, pose: p.home, was: { sillJackFrontSaddle: [6.95, -6.18, -9.5], sillJackRearSaddle: [6.95, -6.18, -19.39] } },
    { part: base, with: rest, do: 'Raise the car until the tire is clear of the ground.', tools: ['carJack'], specs: [['Height', 'Enough room for the full spare tire']], stuck: ['The spare has air in it, so it needs more room than the flat one.', 'If the jack leans, lower the car and set it again.', 'Never put any part of your body under the car.'], view: v.jack, pose: p.up, was: { sillJackFront: [6.91, -7.27, -9.5], sillJackRear: [6.91, -7.27, -19.39] } },
  ],
}; };

const swap = E => { const v = views(E), front = E === 'Front'; return {
  name: 'Swap the wheel', safety: ['tireJack'],
  steps: [
    { part: 'lugNuts' + E, do: 'Check that the car is steady. Then remove the lug nuts.', tools: ['lugWrench'], specs: nuts, stuck: ['Put the nuts where they stay clean and can’t roll away.', 'Hold the wheel as the last nut comes off.'], view: v.nuts, motion: { kind: 'pull', out: away }, removes: ['lugNuts' + E], was: { lugNutsFront: [7.74, -4.53, -1.77], lugNutsRear: [7.87, -4.53, -24.42] } },
    { part: 'wheel' + E, with: wheel(E).slice(1), do: 'Pull the wheel off.', tools: ['workGloves'], stuck: ['If it is stuck, push on the tire at the left and right in turn. Don’t shake the car.', 'Lay it flat, outer side up, so that it can’t roll away or get scratched.'], view: v.wheel, motion: { kind: 'pull', out: off }, removes: wheel(E), was: { wheelFront: [7.08, -4.53, -1.77], wheelRear: [7.2, -4.53, -24.42] } },
    { part: front ? 'frontWheelStuds' : 'rearWheelStuds', do: 'Wipe the studs and the faces where the wheel sits.', tools: ['rags'], specs: [['Oil or grease', 'None on studs and nuts']], stuck: ['Dirt there lets the nuts come loose later.', 'The brake disc can be hot.'], view: v.nuts, was: { frontWheelStuds: [7.52, -4.53, -1.77], rearWheelStuds: [7.66, -4.53, -24.42] } },
    { part: 'spareMounted' + E, with: spare(E).slice(1), do: 'Put the spare wheel on the studs.', tools: [], specs: [['Valve', 'Faces out']], stuck: ['Lift it with your foot under the tire.', ...(front ? [] : ['On snow or ice, use the spare on a front wheel only. Move that front wheel to the rear.'])], view: v.wheel, motion: { kind: 'fit', out: off }, fits: spare(E), was: { spareMountedFront: [7.49, -4.53, -1.77], spareMountedRear: [7.61, -4.53, -24.42] } },
    { part: 'lugNuts' + E, do: 'Screw the lug nuts on by hand until the wheel sits flat.', tools: [], specs: [...nuts, ['Beveled end', 'Toward the wheel']], stuck: ['Hold the wheel against the hub as you turn the nuts.', 'If a nut doesn’t turn easily, take it off and start again.'], view: v.nuts, pose: deeper(E), motion: { kind: 'fit', out: away }, fits: ['lugNuts' + E], was: { lugNutsFront: [7.74, -4.53, -1.77], lugNutsRear: [7.87, -4.53, -24.42] } },
    { part: 'sillJack' + E, with: jackIds(E).slice(1), do: 'Turn the handle counterclockwise until the car is down.', tools: ['carJack'], stuck: ['Keep feet and hands clear of the wheel.'], view: v.jack, pose: poses[E].home, was: { sillJackFront: [6.91, -7.27, -9.5], sillJackRear: [6.91, -7.27, -19.39] } },
    { part: 'lugNuts' + E, with: ['lugWrench' + E], do: 'Tighten the lug nuts crosswise, in two or three rounds.', tools: ['lugWrench'], specs: [torque, ['Order', 'Upper right, lower left, upper left, lower right']], stuck: ['Without a torque wrench, push hard on the end of the lug wrench. Check the torque as soon as you can.', 'Tighten a wheel lock last.', 'Don’t stand or jump on the wrench. That is too tight.'], view: v.nuts, fits: ['lugWrench' + E], removes: ['lugWrench' + E], was: { lugNutsFront: [7.74, -4.53, -1.77], lugNutsRear: [7.87, -4.53, -24.42] } },
    { part: 'sillJack' + E, with: jackIds(E).slice(1), do: 'Lower the jack fully and take it out.', tools: ['carJack'], view: v.jack, pose: poses[E].low, motion: { kind: 'pull', out: [[2.5, 0, 0], [6, 0, 0]] }, removes: jackIds(E), was: { sillJackFront: [6.91, -7.27, -9.5], sillJackRear: [6.91, -7.27, -19.39] } },
    { part: 'diagonalChocks' + (front ? 'Rear' : 'Front'), do: 'Take the chocks away from the other wheel.', tools: [], specs: [['Parking brake', 'Leave it on']], view: v.chocks, removes: ['diagonalChocks' + (front ? 'Rear' : 'Front')], motion: { kind: 'pull', out: [[-0.6, 0, 0], [-3, 0, 0]] }, was: { diagonalChocksRear: [-7.2, -6.75, -24.42], diagonalChocksFront: [-7.08, -6.75, -1.77] } },
  ],
}; };

export default {
  parkWithFlat: {
    name: 'Park the car', safety: ['roadside', 'nobodyInside'],
    steps: [
      { do: 'Drive slowly to firm, level ground, well off the road.', specs: [['Hazard lights', 'On']], stuck: ['Hold the steering wheel firmly and brake gently. A flat tire pulls to one side.', 'If there is no safe place, call for help.'], view: car, ...once },
      { part: 'parkingBrakeLever', do: 'Pull the parking brake up firmly.', tools: [], stuck: ['It only holds the rear wheels.'], view: { from: [3.4, 2.6, -17.6], at: [0.4, -2.4, -14.4] }, seeThrough: ['softTop', 'softTopWindow'], ...once, was: { parkingBrakeLever: [1.45, -3.28, -14.9] } },
      { do: 'Switch the engine off and put it in first gear or reverse.', specs: [['Everyone', 'Out of the car, away from traffic']], view: car, ...once },
    ],
  },
  removeTrunkMat: {
    name: 'Take the trunk mat out', needs: ['openTrunk'],
    steps: [{ part: 'trunkMat', do: 'Empty the trunk and lift the mat out.', tools: [], view: matView, pose: lidOpen, motion: { kind: 'pull', out: out.mat }, removes: ['trunkMat'], ...once, was: { trunkMat: [0, -2.49, -27.48] } }],
  },
  fitTrunkMat: {
    name: 'Put the trunk mat back',
    steps: [{ part: 'trunkMat', do: 'Lay the mat back in the trunk.', tools: [], view: matView, motion: { kind: 'fit', out: out.mat }, fits: ['trunkMat'], ...once, was: { trunkMat: [0, -2.49, -27.48] } }],
  },
  takeOutSpare: {
    name: 'Take out the spare wheel and the tools', needs: ['openTrunk', 'removeTrunkMat'],
    steps: [
      { part: 'spareLugWrench', do: 'Take out the lug wrench.', tools: [], stuck: ['If the car has wheel locks, find their key too. It is often in the glove box or the center console.'], view: wrenchPlace, motion: { kind: 'pull', out: out.wrench }, removes: ['spareLugWrench'], ...once, was: { spareLugWrench: [5.8, -3.1, -29.6] } },
      { part: 'spareJackHandle', do: 'Take out the jack handle.', tools: [], view: jackPlace, motion: { kind: 'pull', out: out.handle }, removes: ['spareJackHandle'], ...once, was: { spareJackHandle: [-2.59, -2.79, -28.71] } },
      { part: 'spareJackWingBolt', do: 'Turn the wing bolt counterclockwise until the jack is free.', tools: [], view: jackPlace, motion: { kind: 'turn', deg: 360, lift: 0.4 }, removes: ['spareJackWingBolt'], ...once, was: { spareJackWingBolt: [-2.53, -3.04, -29.05] } },
      { part: 'spareJack', do: 'Lift the jack out.', tools: [], stuck: ['Keep it away from the battery posts.'], view: jackPlace, motion: { kind: 'pull', out: out.jack }, removes: ['spareJack'], ...once, was: { spareJack: [-2.87, -3.05, -28.99] } },
      { part: 'spareHoldDown', with: ['spareHoldWrench'], do: 'Turn the hold-down bolt counterclockwise until it is loose.', tools: ['lugWrench'], view: boltPlace, fits: ['spareHoldWrench'], removes: ['spareHoldWrench'], ...once, was: { spareHoldDown: [0.26, -3.29, -28.82] } },
      { part: 'spareHoldDown', do: 'Unscrew the hold-down bolt by hand.', tools: [], view: boltPlace, motion: { kind: 'turn', deg: 360, lift: 1.2 }, removes: ['spareHoldDown'], ...once, was: { spareHoldDown: [0.26, -3.29, -28.82] } },
      { part: 'spareTire', with: ['spareWheel', 'spareValve'], do: 'Lift the spare wheel out.', tools: ['workGloves'], stuck: ['Lift the rear edge first, then pull it toward you.'], view: spareView, motion: { kind: 'pull', out: out.spare }, removes: ['spareTire', 'spareWheel', 'spareValve'], ...once, was: { spareTire: [0.26, -3.17, -28.84] } },
      { do: 'Check the pressure of the spare tire.', tools: ['tireGauge'], specs: [spareAir], stuck: ['If it is low, drive slowly to the nearest air pump. If it is flat, don’t use it.', 'Don’t use it if it is cracked or damaged.'], view: trunk, ...once },
    ],
  },
  raiseFlatFront: raise('Front'), raiseFlatRear: raise('Rear'),
  swapWheelFront: swap('Front'), swapWheelRear: swap('Rear'),
  packFlat: {
    name: 'Put the tools away',
    steps: [
      { part: 'spareJack', do: 'Set the jack in its bracket.', tools: [], view: jackPlace, motion: { kind: 'fit', out: out.jack }, fits: ['spareJack'], ...once, was: { spareJack: [-2.87, -3.05, -28.99] } },
      { part: 'spareJackWingBolt', do: 'Tighten the wing bolt clockwise, by hand.', tools: [], specs: [['Torque', 'No value given. Snug, by hand']], stuck: ['The jack must not rattle.'], view: jackPlace, motion: { kind: 'turn', deg: -360, lift: 0.4, fit: true }, fits: ['spareJackWingBolt'], ...once, was: { spareJackWingBolt: [-2.53, -3.04, -29.05] } },
      { part: 'spareJackHandle', do: 'Put the jack handle back.', tools: [], view: jackPlace, motion: { kind: 'fit', out: out.handle }, fits: ['spareJackHandle'], ...once, was: { spareJackHandle: [-2.59, -2.79, -28.71] } },
      { part: 'spareLugWrench', do: 'Put the lug wrench back.', tools: [], view: wrenchPlace, motion: { kind: 'fit', out: out.wrench }, fits: ['spareLugWrench'], ...once, was: { spareLugWrench: [5.8, -3.1, -29.6] } },
      { part: 'spareHoldDown', do: 'Screw the hold-down bolt back in by hand.', tools: [], stuck: ['The flat tire is too wide for the place of the spare. The bolt would get lost.'], view: boltPlace, motion: { kind: 'turn', deg: -360, lift: 1.2, fit: true }, fits: ['spareHoldDown'], ...once, was: { spareHoldDown: [0.26, -3.29, -28.82] } },
    ],
  },
  loadFlat: {
    name: 'Load the flat tire',
    steps: [{ do: 'Lay the flat tire in the trunk and tie it down.', specs: [['Place', 'On top of the mat', 'check']], stuck: ['If the lid doesn’t close over it, lay it on the passenger’s side of the cabin and tie it down.', 'Keep it off the battery.'], view: matView, ...once }],
  },
  driveOnSpare: {
    name: 'Drive to a tire shop',
    steps: [
      { do: 'Drive slowly to a tire shop, by the shortest way.', specs: [['Top speed', '50 mph (80 km/h)'], spareAir, ['Ground clearance', 'About 1 in less']], stuck: ['Avoid potholes, curbs and automatic car washes.', 'Brake early. The spare grips less than a normal tire.', 'Don’t put a tire chain on the spare, and never use two spares.', 'On a rear wheel, replace it as soon as you can. The limited-slip differential wears while the two rear tires differ in size.'], view: car, ...once },
      { do: 'Check the torque of the lug nuts with a torque wrench.', tools: ['socket21?', 'torqueFt'], manual: [5042], specs: [torque], stuck: ['Do it as soon as you have the wrench, and again when the repaired wheel is back on.', 'The repaired wheel goes on the same way. Then put the spare back in the trunk.'], view: car, ...once },
    ],
  },
};
