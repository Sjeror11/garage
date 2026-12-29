// The tools that the steps use. Common ones come from the list all cars share (cars/shared/tools.js): put their ids in `use`. Others go below.
import known from '../../shared/tools.js';

const use = ['ratchet', 'torqueFt', 'filterWrench', 'chocks', 'drainPan', 'funnel', 'flashlight', 'rags', 'gloves', 'glasses'];
export default {
  ...Object.fromEntries(use.map(id => [id, known[id]])),
  socket15: { name: '15 mm socket' },
  jackTruck: { name: 'Floor jack rated for the truck' },
  standsTruck: { name: '2 jack stands rated for the truck' },
};
