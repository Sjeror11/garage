// Wiring, the same for every car.
// wire colors by the code in the diagrams. Check the codes against your car's diagrams
export const colors = { B: ['black', '#1b1c1d'], BR: ['brown', '#6b4327'], G: ['green', '#1c7f3c'], GY: ['gray', '#8b9093'], L: ['blue', '#2156b5'], LG: ['light green', '#7cc53f'], O: ['orange', '#e87a1d'], P: ['pink', '#e58aa6'], R: ['red', '#c42a24'], V: ['violet', '#6b479c'], W: ['white', '#f3f3ef'], Y: ['yellow', '#efc31c'] };
// what belongs to the car's wiring: wires, harnesses and the connectors on them, not the brackets that hold them
export const isWiring = p => !!p && (!!p.colors || /\b(wires?|wiring|harness|connectors?|lead)\b|(actuator|switch|module|relay) plug|(battery|mirror|transceiver|switch|starter|alternator) cable/i.test(p.name) && !/bracket|bolt|screw|grommet|nut\b/i.test(p.name));
