// Safety notes that procedures name in `safety`. Those that are true for any car come from cars/shared/safety.js.
import known from '../../shared/safety.js';

export default {
  ...known,
  wheels: 'Block the rear wheels before you jack up the front.',
  onlyStands: 'Never go under a truck that only a jack holds up. It can slip or fall and kill you.',
  jackPoints: 'Jack the front only at the frame rail pads. Set stands only under the frame.',
};
