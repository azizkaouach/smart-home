// Records the microphone. Used by the assistant and by the page /record.

const LONGEST = 10000; // milliseconds

export function createRecorder(onSound, onChange) {
  let recorder = null, timer = null, asking = false;

  async function start() {
    if (asking) return; // a second click while the browser still asks for permission
    asking = true;
    let stream = null;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      record(stream);
    } catch (error) {
      stream?.getTracks().forEach((track) => track.stop());
      recorder = null;
      throw error;
    } finally {
      asking = false;
    }
  }

  function record(stream) {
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
