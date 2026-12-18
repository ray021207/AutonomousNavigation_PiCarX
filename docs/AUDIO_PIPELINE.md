# Audio pipeline

The HAT's speaker worked after initialization through the official Music class, which enables the speaker amplifier. Direct ALSA speaker-test played to the DAC but was inaudible.

USB PnP Sound Device was capture card 3/device 0 during testing. Card indices can change; check first:
```bash
arecord -l
aplay -l
amixer -c 3 scontents
```

Hardware microphone gain reported 100% (+23.81 dB), capture on and AGC on. Five-second recording:
```bash
arecord -D plughw:3,0 -f S16_LE -r 16000 -c 1 -d 5 ~/mic_test.wav
ffmpeg -hide_banner -i ~/mic_test.wav -af volumedetect -f null - 2>&1
```
Measured mean = -36.8 dBFS; peak = -20.2 dBFS. Tested +15 dB and +18 dB enhancements, then selected version 3 after the user reported the playback was perfect:
```bash
ffmpeg -y -hide_banner -i ~/mic_test.wav -af "highpass=f=100,lowpass=f=7000,afftdn=nf=-40,volume=18dB,acompressor=threshold=0.125:ratio=3:attack=5:release=150:makeup=2.5,alimiter=limit=0.95:level=0" ~/mic_enhanced_v3.wav
sudo python3 -c "from picarx.music import Music; music = Music(); music.sound_play('/home/pi/mic_enhanced_v3.wav', volume=100)"
```

The filter chain applies band-limiting, spectral denoising, amplification, compression, makeup gain and limiting. It preserves the original input file. Use a comfortable playback volume; the tested 100% value may not be suitable for other recordings. Future pipeline will integrate these operations before speech recognition and test real-time performance and motor noise. No audio recordings are included.

