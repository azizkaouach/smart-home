# Makes test recordings with the three English voices of Windows, to try measure_noise.py
# before we have recorded our own voices. Synthetic speech is clearer than real speech.
#   powershell -ExecutionPolicy Bypass -File synthetic_voices.ps1
#   .venv\Scripts\python measure_noise.py synthetic
Add-Type -AssemblyName System.Speech
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, "Sixteen", "Mono")
foreach ($name in "Hazel", "David", "Zira") {
    $voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $voice.SelectVoice("Microsoft $name Desktop")
    $folder = New-Item -ItemType Directory -Force "$PSScriptRoot\synthetic\$name"
    foreach ($row in Import-Csv "$PSScriptRoot\data\minimal_pairs.csv") {
        foreach ($side in "a", "b") {
            $voice.SetOutputToWaveFile("$folder\$($row.id)$side.wav", $format)
            $voice.Speak($row."sentence_$side")
        }
    }
    $voice.Dispose()
}
