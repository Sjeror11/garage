export default {
  "can": {
    "start": "wake",
    "safety": [],
    "steps": {
      "wake": {
        "part": "ebcm",
        "do": "Review the symptoms at ignition on. Do not drive with a steering or brake fault.",
        "tools": [],
        "ask": "Did multiple warnings, loss of steering assist and communication faults appear together?",
        "answers": [
          [
            "Yes",
            "term"
          ],
          [
            "No or unknown",
            "none"
          ]
        ]
      },
      "term": {
        "part": "ebcm",
        "do": "Review the resistance record only for a de-energized bus. Never use resistance mode on a live circuit.",
        "tools": [],
        "ask": "Is the result consistent with the specified termination?",
        "answers": [
          [
            "Yes",
            "scope"
          ],
          [
            "No",
            "wiring"
          ],
          [
            "No valid reading",
            "none"
          ]
        ]
      },
      "scope": {
        "part": "ebcm",
        "do": "Review the CAN-H and CAN-L scope traces at wake-up. Normal static resistance does not prove signal integrity.",
        "tools": [],
        "ask": "Were the traces distorted?",
        "answers": [
          [
            "Yes",
            "isolate"
          ],
          [
            "No or unknown",
            "none"
          ]
        ]
      },
      "isolate": {
        "part": "ebcm",
        "do": "Review the workshop isolation test. Only compare results with bus continuity and termination preserved per vehicle documentation.",
        "tools": [],
        "ask": "Which isolation step improved the waveform and restored network communication?",
        "answers": [
          [
            "EBCM isolation",
            "confirm"
          ],
          [
            "Other or unclear",
            "none"
          ]
        ]
      },
      "confirm": {
        "part": "ebcm",
        "do": "Review the repair report with the brake system fully connected.",
        "tools": [],
        "ask": "Did communication and steering assist return after EBCM repair?",
        "answers": [
          [
            "Yes",
            "restored"
          ],
          [
            "No or unverified",
            "suspect"
          ]
        ]
      }
    },
    "ends": {
      "none": {
        "name": "Insufficient evidence",
        "advice": [
          "Keep the scan and scope records. Have a technician verify power, grounds and the network against the correct diagram."
        ]
      },
      "wiring": {
        "name": "Termination mismatch",
        "advice": [
          "Have the wiring and termination checked before attributing the fault to a module."
        ]
      },
      "suspect": {
        "name": "EBCM branch needs confirmation",
        "advice": [
          "Have the connector, supply, grounds and wiring verified before condemning the EBCM."
        ]
      },
      "restored": {
        "ok": true,
        "name": "Network recovered after EBCM repair",
        "why": "In this case communication and steering assist returned. Verify all safety systems separately before use."
      }
    },
    "undo": {}
  }
};
