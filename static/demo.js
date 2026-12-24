// The prepared examples for the presentation. Each one starts from a fresh house.

export const scenarios = [
  { title: "Indirect requests", say: ["It's freezing in here", "Can you open the window?"] },
  { title: "Same words, four dialogue acts", say: ["Can you open the window?", "Is the window open?", "The window won't open!", "Don't open the window"] },
  { title: "Negation (try it without the rules too)", say: ["Please never switch the oven on", "Under no circumstances open the window"] },
  { title: "One time phrase, two trees", say: ["Turn on the oven", "Turn off the oven and the lights in ten minutes", "The second one"] },
  { title: "Word order removes the ambiguity", say: ["Turn on the oven", "Turn the oven and the lights off in ten minutes"] },
  { title: "The house removes the ambiguity", say: ["Turn off the oven and the lights in the living room"] },
  { title: "What is \"it\"?", say: ["Is the oven on?", "Turn it on", "Is the door open?", "Turn it off"] },
  { title: "When \"it\" could be two things", say: ["Are the window and the door closed?", "Open it", "The door"] },
  { title: "A complaint and its follow-up", say: ["The lights keep turning off by themselves. This is annoying", "Turn them off"] },
  { title: "Irony and contrast", say: ["Oh great, the oven is off again", "The app is nice, but the heating is terrible"] },
];
