export default {
  underTray: { name: 'Undertray', number: 'N115-56-111A', file: 'undertray', nodes: ['tray_cover', 'tray_trap_door', 'tray_trap_bolt', 'tray_trap_nut'], spare: 'undertray', anchor: [-0.9, -6.5, 2.38], specs: [['Fasteners', '9 bolts, 2 nuts', 'check'], ['Regular Miata', 'NA01-56-111F, needs trimming']], was: { underTray: [0, -5.2, 2.34] } },
  trayRegular: { name: 'Undertray, regular Miata', number: 'NA01-56-111F', file: 'undertray', nodes: ['tray_cover'], hidden: true, spare: 'undertray' },
  trayFrontBolts: { name: 'Front edge bolts', number: '9084-50-616', file: 'undertray', nodes: ['tray_bolts_front'], spare: 'undertray', axis: [0, -1, 0], anchor: [0, -6.42, 4.3], specs: [['Quantity', '3', 'check'], ['Tool', '10 mm socket', 'check'], ['Torque', 'No value given. Snug, by hand']], was: { trayFrontBolts: [-0.35, -6.31, 4.3] } },
  trayCornerNuts: { name: 'Front corner nuts', number: '9994-00-603B', file: 'undertray', nodes: ['tray_nuts_corner'], spare: 'undertray', axis: [0, -1, 0], anchor: [4.24, -4.4, 4.58], specs: [['Quantity', '2', 'check'], ['Tool', '10 mm socket', 'check'], ['Torque', 'No value given. Snug, by hand']], was: { trayCornerNuts: [0, -4.36, 4.58] } },
  traySideBolts: { name: 'Side bolts', number: '9078-60-616', file: 'undertray', nodes: ['tray_bolts_side_d', 'tray_bolts_side_p'], spare: 'undertray', axis: [0, -1, 0], anchor: [4.34, -3.8, 3.03], specs: [['Quantity', '4, two on each side', 'check'], ['Tool', '10 mm socket', 'check'], ['Torque', 'No value given. Snug, by hand']], was: { traySideBolts: [0, -3.67, 2.34] } },
  trayRearBolts: { name: 'Rear bolts', number: '9078-60-616', file: 'undertray', nodes: ['tray_bolts_rear'], spare: 'undertray', axis: [0, -1, 0], anchor: [2.42, -6.0, -0.16], specs: [['Quantity', '2', 'check'], ['Tool', '10 mm socket', 'check'], ['Torque', 'No value given. Snug, by hand']], was: { trayRearBolts: [0, -5.97, -0.16] } },
  trayDoor: { name: 'Undertray access door', file: 'undertray', nodes: ['tray_trap_door', 'tray_trap_bolt'], hidden: true, spare: 'undertray', anchor: [2.82, -6.6, 1.88], was: { trayDoor: [2.82, -6.6, 1.86] } },
  trayAirGuide: { name: 'Front lower panel', file: 'undertray', nodes: ['tray_air_guide'], spare: 'undertray', anchor: [-1.3, -6.0, 5.13], was: { trayAirGuide: [0, -5.92, 5.02] } },
  trayPanelBolts: { name: 'Front lower panel bolts', file: 'undertray', nodes: ['tray_panel_bolts'], spare: 'undertray', axis: [0, -1, 0], anchor: [0, -5.75, 5.59], specs: [['Quantity', '3', 'check'], ['Tool', '10 mm socket', 'check'], ['Torque', 'No value given. Snug, by hand']], was: { trayPanelBolts: [0, -5.62, 5.59] } },
  trayRearNuts: { name: 'Rear weld nuts', file: 'undertray', nodes: ['tray_rear_nuts'], spare: 'undertray', specs: [['Torque', 'No value given. Snug, by hand']] },
  // only for trimming a regular tray
  trayOffcutD: { name: 'Driver’s side cutout', file: 'undertray', nodes: ['tray_offcut_d'], spare: true },
  trayOffcutP: { name: 'Passenger’s side cutout', file: 'undertray', nodes: ['tray_offcut_p'], spare: true },
  trayCutLines: { name: 'Cut lines', file: 'undertray', nodes: ['tray_cut_lines'], spare: true },
};
