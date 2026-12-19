import os
import platform
import subprocess


class TextToSpeech:

    def __init__(self, volume=80, rate=0):
        self.volume = volume
        self.rate = rate

    def speak(self, message):
        if not isinstance(message, str) or not message.strip():
            return

        print(f"IRIS: {message}", flush=True)

        if platform.system() == "Windows":
            self._speak_windows(message)
        else:
            raise NotImplementedError(
                "Text-to-speech is not configured for this platform yet."
            )

    def _speak_windows(self, message):
        script = """
        $ErrorActionPreference = 'Stop'

        Add-Type -AssemblyName System.Speech

        $speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer

        try {
            $speaker.SetOutputToDefaultAudioDevice()
            $speaker.Volume = [int]$env:IRIS_VOLUME
            $speaker.Rate = [int]$env:IRIS_RATE

            $voice = $speaker.GetInstalledVoices() |
                Where-Object {
                    $_.Enabled -and
                    $_.VoiceInfo.Gender -eq 'Female'
                } |
                Select-Object -First 1

            if ($voice) {
                $speaker.SelectVoice($voice.VoiceInfo.Name)
            }

            $speaker.Speak($env:IRIS_MESSAGE)
        }
        finally {
            $speaker.Dispose()
        }
        """

        env = os.environ.copy()
        env["IRIS_MESSAGE"] = message
        env["IRIS_VOLUME"] = str(self.volume)
        env["IRIS_RATE"] = str(self.rate)

        subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                script
            ],
            env=env,
            check=True
        )