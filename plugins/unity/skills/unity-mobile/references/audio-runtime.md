# Audio memory, loading, DSP and mixer cost (Unity 6)

Import buckets live in SKILL.md and `MobileAudio`; this file covers what they imply at runtime.
`[added]` = inference; `unverified` = not confirmed in docs or a run.

## Stereo on 3D sources

- A fully 3D source (`spatialBlend` 1) with `spread` 0 (the default) puts every channel at one
  speaker position, so it sounds mono (AudioSource.spread), while both channels are still stored
  and decoded [added]: Force To Mono. Keep stereo for 2D music and ambience, or a deliberate
  `spread` > 0.
- Force To Mono downmixes, then peak-normalizes by default (Normalize); the result is typically
  quieter, so recheck `volume` (AudioClip manual).

## PCM size math

- Decoded bytes = `samples x channels x 2` (16-bit; `AudioClip.samples` is per channel) [added:
  estimate, confirm in the Memory Profiler on device].
- Per second: 44.1 kHz stereo 176.4 KB (about 10.6 MB per minute); 22,050 Hz mono 44.1 KB.
- ADPCM is about 3.5 times smaller than PCM. Decompress On Load costs about 10 times (Vorbis) or
  3.5 times (ADPCM) the memory of Compressed In Memory (AudioClip manual).

## Load Type and loading flags

| Setting                  | Consequence (AudioClip manual)                                                                         |
| ------------------------ | ------------------------------------------------------------------------------------------------------ |
| Decompress On Load       | decode cost at load, whole PCM resident, cheapest to play                                              |
| Compressed In Memory     | decoded while playing on the mixer thread: watch DSP CPU in the Audio Profiler                         |
| Streaming                | about 200 KB overhead per clip, separate streaming thread (Streaming CPU)                              |
| Load In Background off   | default: clips are fully loaded when the scene starts, on the main thread                              |
| Load In Background on    | no main-thread stall; play requests are deferred until loaded, so early cues start late: poll `loadState` |
| Preload Audio Data off   | first `Play` / `PlayOneShot` loads on demand (hitch or delay): call `LoadAudioData` ahead, `UnloadAudioData` after |

`AudioClip.loadInBackground` is read-only at runtime; set it on the importer. The default of Preload
Audio Data depends on the platform settings.

## DSP buffer size

- Project Settings > Audio > DSP Buffer Size: Default, Best Latency, Good Latency, Best
  Performance. Smaller buffers react faster and cost more CPU; larger ones delay sound.
- One buffer lasts `bufferLength / sampleRate` s (1024 at 48 kHz = 21 ms); total output latency
  also depends on buffer count and device [added].
- Runtime: `AudioSettings.GetConfiguration()`, set `dspBufferSize`, `AudioSettings.Reset(config)`.
  The result is only the closest supported value; `OnAudioConfigurationChanged(deviceWasChanged)`
  also fires on device changes. Apply at boot and restart sources that must keep playing.
- Crackling on low-end Android: try a larger buffer first [added]; latency-critical games test
  Best Latency on the min-spec device.

## AudioMixer cost

- Auto Mixer Suspend (mixer asset Inspector) stops all processing after the last source ends, a one
  second wait, then output below Threshold Volume (default -80 dB). A higher threshold suspends
  sooner; reverb and echo tails hold it awake (Mixer Inspector manual). Enable it for mixers used
  only in some scenes.
- Each effect unit processes its own group, so the same reverb or filter copied onto several groups
  is paid for each time [added]. Keep one on a return group and feed it with Send > Receive, or move
  it to a shared parent group. Measure with the AudioGroup CPU usage toggle (needs Preferences >
  Diagnostics > Audio > Enable FMOD Profiling).

Sources (docs.unity.com/en-us/engine/6000.3/...): `manual/audio/reference/class-audio-clip`,
`manual/audio/mixer/inspectors`, `manual/unity-editor/editor-settings-reference/comp-manager-group/class-audio-manager`,
`script-reference/unityengine/audiosource/spread`, `.../audioclip/loadinbackground`,
`.../audiosettings/reset`.
