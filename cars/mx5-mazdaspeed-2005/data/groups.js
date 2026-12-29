// Parts that belong together in the view.
// the hood and what swings up with it. `pose`: how it opens, around its hinges and with them (`was`, see js/places.js)
export const hood = { file: 'exterior', parts: ['hood', 'hoodHinges', 'hoodHingeBolts', 'hoodStriker', 'hoodStrikerBolts', 'hoodStops', 'washerNozzles'], pose: { pivot: [0, 0.2, -7.28], axis: [1, 0, 0], deg: -52 }, part: 'hoodHinges', was: { hoodHinges: [0, 0.31, -6.77] } };
// if one of these is in the way of a job on something else, all of them go see-through
export const together = [['clusterSteeringWheel', 'clusterColumn', 'clusterCoverUpper', 'clusterCoverLower', 'clusterStalkLights', 'clusterStalkWiper']];
export { isWiring } from '../../shared/wiring.js';
