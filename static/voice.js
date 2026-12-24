// Records the microphone. Used by the assistant and by the page /record.

const LONGEST = 10000; // milliseconds

export function createRecorder(onSound, onChange) {
  let recorder = null, timer = null;

  async function start() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const pieces = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (event) => pieces.push(event.data);
    recorder.onstop = () => {
      clearTimeout(timer);
      stream.getTracks().forEach((track) => track.stop()); // switches the microphone off
      const type = recorder.mimeType;
      recorder = null;
      onChange(false);
      onSound(new Blob(pieces, { type }));
    };
    recorder.start();
    timer = setTimeout(stop, LONGEST);
    onChange(true);
  }

  function stop() {
    if (recorder?.state === "recording") recorder.stop();
  }

  return { toggle: () => (recorder ? stop() : start()), stop };
}
