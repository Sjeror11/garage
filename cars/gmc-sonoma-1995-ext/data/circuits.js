// Complete 3D-routed, factory-verified wiring circuits for the 1995 GMC Sonoma Extended Cab (4.3L VIN Z, 4L60-E).
// Every stop highlights real 3D wires, connectors, modules and grounds from Mitchell 1995 GMC Sonoma diagrams.
export { colors } from '../../shared/wiring.js';

export default {
  powerDistribution: {
    name: 'Power distribution & fusible links (Fig. 43)',
    system: 'Power & grounds',
    look: [0.9, 1.0, 0.7],
    does: 'Battery positive feeds the alternator through fusible link G (12 ga rust) and the engine-bay junction block through fusible link F (12 ga blue). Five 16-ga black fusible links (A–E) at the junction block feed the interior fuse block and ignition switch.',
    legs: [
      {
        name: 'Battery -> Alternator -> Junction Block',
        path: [
          'battery',
          'battery_pos_cable',
          'wire_bat_to_alt',
          'alternator',
          'wire_alt_to_jb',
          'junction_block',
        ],
      },
      {
        name: 'Fusible links D & E -> Interior fuse block (always hot)',
        branch: true,
        path: [
          'junction_block',
          'conn_c100',
          'wire_jb_to_fuse',
          { node: 'fuse_block', name: 'Fuses 1 (STOP-HAZ), 2 (HORN-DIM), 3 (T/L-CTSY), 7 (PWR AUX), 9 (ECM BATT), 13 (RDO/BATT)' },
        ],
      },
      {
        name: 'Fusible links B & C -> Ignition switch -> RUN/ACC fuses',
        branch: true,
        path: [
          'junction_block',
          'conn_c100',
          'wire_jb_to_ign',
          'conn_c206',
          { node: 'steering_column', name: 'Ignition switch (ACC / RUN / START)' },
          { node: 'fuse_block', name: 'Fuses 4 (GAUGES), 5 (ENG1), 10 (ECM IGN), 11 (RADIO), 16 (TURN-B/U), 17 (WIPER), 18 (BRAKE), 22 (AIR BAG), 23 (TRANS)' },
        ],
      },
    ],
  },

  groundDistribution: {
    name: 'Master ground points G108–G402 (Figs. 31–32)',
    system: 'Power & grounds',
    look: [0.8, 0.9, 0.6],
    does: 'Battery negative grounds at G119 (lower right engine) and G103. G117 (rear of right cylinder head) carries the entire dash ground bus, wiper motor, cluster, and PCM reference. G402 (left rear frame) grounds all rear lamps.',
    legs: [
      {
        name: 'Battery negative -> G119 engine block',
        path: ['battery', 'battery_neg_cable', 'ground_g119'],
      },
      {
        name: 'G117 — rear of right cylinder head (dash bus, wiper, PCM)',
        path: ['fuse_block', 'wiper_motor', 'pcm_module', 'wire_ground_bus', 'ground_g117'],
      },
      {
        name: 'G114 — rear of left cylinder head (PCM grounds A1/A2)',
        branch: true,
        path: ['pcm_module', 'wire_ground_bus', 'ground_g114'],
      },
      {
        name: 'G108 & G109 — front radiator support (horns, lamps, ABS)',
        branch: true,
        path: ['horn', 'wire_ground_bus', 'ground_g108', 'ground_g109'],
      },
      {
        name: 'G402 — left rear frame rail (all rear exterior lamps)',
        path: ['taillight', 'wire_rear_frame', 'ground_g402'],
      },
    ],
  },

  startingCharging: {
    name: 'Starting & charging circuits (Figs. 54–55)',
    system: 'Power & grounds',
    look: [-0.8, 0.9, 0.7],
    does: 'Heavy battery cable feeds starter B directly. Key START sends 12 V (YEL) through the 4L60-E Park/Neutral switch (PPL) to starter solenoid S. Charging excites alternator L (BRN) via Fuse 4 GAUGES and the cluster BATTERY lamp.',
    legs: [
      {
        name: 'Heavy cranking power (Battery -> Starter B)',
        path: ['battery', 'wire_bat_to_starter', 'starter_motor'],
      },
      {
        name: 'Crank command (Key START -> 4L60-E P/N switch -> Starter S)',
        path: ['steering_column', 'conn_c206', 'wire_start_pnp', 'trans_4l60e', 'starter_motor'],
      },
      {
        name: 'Charging field & cluster BATTERY lamp',
        path: ['fuse_block', 'instrument_cluster', 'wire_charge_lamp', 'conn_c100', 'alternator', 'wire_bat_to_alt', 'battery'],
      },
    ],
  },

  brakeWarning: {
    name: 'Red BRAKE warning lamp circuit (Fig. 39, W/ PCM)',
    system: 'Brakes & safety',
    look: [0.9, 0.85, -0.6],
    does: 'The cluster BRAKE lamp (TAN/WHT) passes through the Left I/P Diode Module above the fuse block. Three inputs can ground it: the parking brake pedal switch, the hydraulic Brake Pressure Warning Switch (left rear engine bay), or the ABS BPMV (pin H).',
    legs: [
      {
        name: 'Cluster -> Diode Module -> Parking brake switch & DRL',
        path: ['instrument_cluster', 'wire_brake_warn', 'diode_module', 'drl_module', 'parking_brake_pedal'],
      },
      {
        name: 'Hydraulic pressure switch & ABS BPMV branch',
        branch: true,
        path: ['diode_module', 'conn_c100', 'wire_brake_warn', 'abs_bpmv', 'master_cylinder'],
      },
    ],
  },

  hornCircuit: {
    name: 'Horn power, relay and ground (Fig. 38)',
    system: 'Horn',
    look: [1.0, 0.9, 0.8],
    does: 'Fuse 2 (HORN-DIM 20 A) sends ORG power through S210 to Relay Center pins C3/C4 behind the glove box. Pressing the horn button grounds pin A3 via C206 A11, sending DK GRN power from pin A4 through C200 and C100 to both horns and grounds G108/G109.',
    legs: [
      {
        name: 'Always-hot supply (Fuse 2 -> S210 -> Relay Center C3/C4)',
        path: ['battery', 'junction_block', 'wire_jb_to_fuse', 'fuse_block', 'wire_horn_feed', 'relay_center'],
      },
      {
        name: 'Steering wheel ground trigger (A3 -> C200 -> C206 A11)',
        branch: true,
        path: ['relay_center', 'conn_c200', 'wire_horn_trigger', 'conn_c206', 'steering_wheel'],
      },
      {
        name: 'Relay output to horns & radiator grounds (A4 -> DK GRN -> G108/G109)',
        branch: true,
        path: ['relay_center', 'conn_c200', 'conn_c100', 'wire_horn_out', 'horn', 'wire_ground_bus', 'ground_g108', 'ground_g109'],
      },
    ],
  },

  turnSignals: {
    name: 'Turn signals & backup light feed (Fig. 30)',
    system: 'Lights',
    look: [0.8, 0.8, -0.7],
    does: 'Fuse 16 (TURN-B/U 15 A, hot in RUN) feeds both the backup lights and the turn flasher on the convenience center (pin E PNK -> pin D PPL -> column C206 A2). If backup lights work, Fuse 16 is good.',
    legs: [
      {
        name: 'Fuse 16 -> Convenience Center flasher -> Column C206 A2',
        path: ['fuse_block', 'wire_turn_flash', 'convenience_center', 'conn_c206', 'multifunction_switch'],
      },
      {
        name: 'Rear turn & backup harness along left frame rail',
        branch: true,
        path: ['conn_c100', 'wire_rear_frame', 'taillight', 'ground_g402'],
      },
    ],
  },

  wiperCircuit: {
    name: 'Windshield wiper motor & module (Fig. 64)',
    system: 'Wipers',
    look: [0.6, 1.0, 0.4],
    does: 'Fuse 17 (WIPER 25 A, hot in ACC/RUN) feeds the column switch and firewall wiper pulse module pin C on yellow. Module pin B grounds directly at G117 on the rear of the right cylinder head.',
    legs: [
      {
        name: 'Fuse 17 -> Column switch -> Firewall wiper module -> G117',
        path: ['fuse_block', 'conn_c206', 'multifunction_switch', 'wire_wiper_feed', 'wiper_motor', 'wire_ground_bus', 'ground_g117'],
      },
    ],
  },

  courtesyDome: {
    name: 'Dome, sun visors & rearview mirror courtesy circuit (Fig. 41)',
    system: 'Interior',
    look: [0.9, 0.9, -0.6],
    does: 'Fuse 2 (HORN-DIM 20 A) feeds ORG constant 12 V through C208 up the left A-pillar to the dome lamp, both sun visor vanity mirrors, and inside rearview mirror pin C. Both visors share their BLK ground with rearview mirror pin B, while door jamb switches & dimmer ground WHT.',
    legs: [
      {
        name: 'Fuse 2 -> C208 (left A-pillar) -> Overhead dome lamp',
        path: ['fuse_block', 'conn_c208', 'wire_dome_power', 'dome_lamp', 'wire_ground_bus', 'ground_g117'],
      },
      {
        name: 'Left & right sun visor vanity lamps (Pin A ORG / Pin B BLK)',
        branch: true,
        path: ['conn_c208', 'wire_sun_visor', 'sun_visor'],
      },
      {
        name: 'Inside rearview mirror map lamps & auto-dim (ORG/YEL/WHT/BLK)',
        branch: true,
        path: ['conn_c208', 'wire_rearview_mirror', 'rearview_mirror'],
      },
    ],
  },

  visorAndMirror: {
    name: 'Sun visors & auto-dim rearview mirror harness (Fig. 41)',
    system: 'Interior',
    look: [0.5, 0.95, -0.9],
    does: 'Overhead windshield-header harness: sun visors get ORG (Fuse 2) & BLK ground; the inside rearview mirror gets ORG (pin C, Fuse 2), YEL (pin D, Fuse 11 ACC/RUN for auto-dim), WHT (pin A, courtesy ground trigger), and BLK (pin B, shared ground with visors). If interior lights glow weakly only when bridging the driver visor wires, inspect C208 and the shared BLK ground splice.',
    legs: [
      {
        name: 'Sun visor vanity mirror feeds (Pin A ORG / Pin B BLK)',
        path: ['fuse_block', 'conn_c208', 'wire_sun_visor', 'sun_visor'],
      },
      {
        name: 'Inside rearview mirror 4-wire feed (C ORG, D YEL, A WHT, B BLK)',
        branch: true,
        path: ['fuse_block', 'conn_c208', 'wire_rearview_mirror', 'rearview_mirror'],
      },
    ],
  },

  engineTbiPcm: {
    name: '4.3L VIN Z TBI fuel, spark & PCM (Figs. 26–27)',
    system: 'Engine & 4L60-E',
    look: [0.5, 1.0, 0.6],
    does: 'PCM behind right dash commands the Fuel Pump Relay (Fuse 9 ORG -> GRY along left frame to tank) and fires dual TBI injectors (Fuse 10) and rear distributor timing.',
    legs: [
      {
        name: 'Fuel pump relay -> Left frame rail -> 20-gal fuel tank',
        path: ['fuse_block', 'fuel_pump_relay', 'pcm_module', 'wire_fuel_pump', 'fuel_tank'],
      },
      {
        name: 'PCM -> Dual TBI injectors & rear distributor',
        path: ['pcm_module', 'wire_tbi_pcm', 'tbi_unit', 'distributor'],
      },
      {
        name: 'PCM dual grounds (G114 left head & G117 right head)',
        branch: true,
        path: ['pcm_module', 'wire_ground_bus', 'ground_g114', 'ground_g117'],
      },
    ],
  },

  trans4l60eCircuit: {
    name: '4L60-E automatic transmission controls (Fig. 61)',
    system: 'Engine & 4L60-E',
    look: [0.7, 0.5, -0.8],
    does: 'Fuse 23 (TRANS 10 A, PNK) supplies 12 V to all 4L60-E shift, TCC, and pressure solenoids while the PCM behind the right dash grounds each solenoid. Fuse 18 BRAKE unlocks TCC on braking.',
    legs: [
      {
        name: 'Fuse 23 TRANS & PCM -> 4L60-E case connector',
        path: ['fuse_block', 'pcm_module', 'wire_trans_4l60e', 'trans_4l60e'],
      },
    ],
  },

  aldlDiagnostic: {
    name: 'OBD1 ALDL 16-pin diagnostic connector (A217)',
    system: 'Diagnostics',
    look: [1.0, 0.7, -0.8],
    does: 'Under-dash 16-pin DLC carrying 8192-baud GM ALDL serial data (TAN ckt 800 from PCM F9) on pin 9, flash-code enable (WHT/BLK from PCM A14) on pin 6, ground on pin 5, and always-hot +12 V from Fuse 7 on pin 16.',
    legs: [
      {
        name: 'Fuse 7 (+12 V pin 16) & PCM F9/A14 -> 16-pin ALDL DLC',
        path: ['fuse_block', 'wire_aldl_data', 'aldl_dlc', 'pcm_module', 'ground_g114'],
      },
    ],
  },

  kenwoodAudio: {
    name: 'Kenwood DPX502BT 6-speaker wiring (Fig. 53 + Metra 70-1858)',
    system: 'Audio',
    look: [0.6, 0.85, -1.0],
    does: 'Factory C1 carries Fuse 11 YEL (key ON), Fuse 13 ORG (constant), BLK ground. Metra 70-1858 adapts to Kenwood colors with zero cut truck wires; front channels feed both door boots (C209/C214). Dash corner speakers are not on the truck yet; job 5 adds them through staggered T-taps, each with a capacitor.',
    legs: [
      {
        name: 'Power & ground (Fuses 11/13 -> Metra 70-1858 -> Kenwood)',
        path: ['fuse_block', 'wire_radio_power', 'radio_harness', 'radio_unit'],
      },
      {
        name: 'Front doors (C209/C214)',
        branch: true,
        path: ['radio_unit', 'radio_harness', 'wire_audio_front', 'conn_c209', 'door_speaker'],
      },
      {
        name: 'Dash corner speakers, once added (T-taps, capacitor on each +)',
        branch: true,
        path: ['radio_unit', 'radio_harness', 'wire_audio_dash', 'dash_speaker'],
      },
      {
        name: 'Rear extended-cab pillar speakers (Fig. 53: LH YEL/BRN, RH LT BLU/DK BLU)',
        branch: true,
        path: ['radio_unit', 'radio_harness', 'wire_audio_rear', 'rear_speaker'],
      },
    ],
  },

  headlightsDrl: {
    name: 'Headlights low/high beam & DRL (Figs. 35–37)',
    system: 'Lights',
    look: [0.7, 0.9, 0.8],
    does: 'Headlamp switch and column dimmer feed TAN (low beam) and LT GRN (high beam) through C100 along the left inner fender and across the upper radiator core support to both headlamps and grounds G108/G109.',
    legs: [
      {
        name: 'Headlamp switch & DRL -> C100 -> Left & right headlamps -> G108/G109',
        path: ['fuse_block', 'headlamp_switch', 'drl_module', 'conn_c100', 'wire_headlights', 'headlight', 'wire_ground_bus', 'ground_g108', 'ground_g109'],
      },
    ],
  },

  exteriorTailStop: {
    name: 'Park, tail, stop & backup lamps (Fig. 30)',
    system: 'Lights',
    look: [0.8, 0.7, -0.9],
    does: 'Rear lighting feeds drop out of firewall connector C100 into the corrugated loom inside the left boxed frame rail, branching across the rear crossmember to both taillights and ground G402.',
    legs: [
      {
        name: 'Headlamp switch -> C100 -> Left frame rail -> Taillights -> G402',
        path: ['headlamp_switch', 'conn_c100', 'wire_rear_frame', 'taillight', 'ground_g402'],
      },
    ],
  },

  hvacBlowerAc: {
    name: 'HVAC blower motor, resistor & A/C clutch (Figs. 5 & 7)',
    system: 'HVAC',
    look: [-0.8, 0.9, 0.6],
    does: 'Dash blower switch routes power through the passenger firewall grommet to the cowl resistor pack, blower motor, accumulator pressure cycling switch, and the 2-wire A/C compressor clutch plug on the passenger side of the 4.3L V6.',
    legs: [
      {
        name: 'Fuse block -> Dash trunk -> Right firewall -> Blower, accumulator switch & A/C clutch',
        path: ['fuse_block', 'wire_hvac_blower', 'hvac_blower', 'ac_accumulator', 'ac_clutch_socket', 'ac_compressor', 'wire_ground_bus', 'ground_g117'],
      },
    ],
  },

  abs4wal: {
    name: '4WAL ABS BPMV & wheel speed sensors (Fig. 11)',
    system: 'Brakes & safety',
    look: [0.8, 0.85, 0.7],
    does: 'The 4-wheel ABS Brake Pressure Modulator Valve on the left inner fender reads both front magnetic wheel speed sensors and feeds the cluster BRAKE warning lamp on pin H.',
    legs: [
      {
        name: 'ABS BPMV -> Left & right front wheel speed sensors',
        path: ['abs_bpmv', 'wire_abs_sensors', 'abs_wheel_sensor'],
      },
      {
        name: 'ABS BPMV pin H -> Diode module -> Cluster BRAKE lamp',
        branch: true,
        path: ['abs_bpmv', 'wire_brake_warn', 'diode_module', 'instrument_cluster'],
      },
    ],
  },

  sirAirbag: {
    name: 'SIR driver airbag & DERM yellow conduit (Fig. 56)',
    system: 'Brakes & safety',
    look: [0.8, 0.8, -0.8],
    does: 'Fuse 22 (AIR BAG 10 A) powers the floor-mounted SIR DERM, which connects through dedicated yellow safety conduit and the yellow CPA plug at the base of the steering column to the driver airbag coil. Pull Fuse 22 and wait 10 min before unplugging.',
    legs: [
      {
        name: 'SIR DERM -> Yellow conduit -> Column CPA -> Driver airbag',
        path: ['fuse_block', 'sir_derm', 'wire_sir_airbag', 'airbag_cpa_connector', 'steering_column', 'steering_wheel'],
      },
    ],
  },

  clusterIllum: {
    name: 'Instrument cluster & dash illumination (Figs. 40 & 42)',
    system: 'Interior',
    look: [0.6, 0.85, -1.0],
    does: 'Fuse 4 (GAUGES 20 A) feeds cluster gauges and warning lamps while the headlamp dimmer outputs dimmed gray illumination to the cluster and center dash.',
    legs: [
      {
        name: 'Headlamp dimmer & Fuse 4 -> Cluster & center dash -> G117',
        path: ['fuse_block', 'headlamp_switch', 'wire_cluster_illum', 'instrument_cluster', 'radio_unit', 'wire_ground_bus', 'ground_g117'],
      },
    ],
  },
};
