"""Rebuild the 30 s river journey printmaster and four in-sync 48 kHz stems.

Uses the field and measurement utilities shipped with the previous film.
Run with Python 3, NumPy, ffmpeg and ffprobe from any directory.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np
from seakeeping import wave_sample


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "audio/river_film"
spec = importlib.util.spec_from_file_location("asia_sound", ROOT / "audio/v2/mix.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
T = v.T
R = v.RATE
MUSIC = "Scott_Buckley_Origami.mp3"
FOREDECK = "Ferry_Foredeck.wav"
SPLASH = "Rowing_Quickly.wav"
CREDIT = "'Origami' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au. Edited for this film."
SHOTS = [(0, 7.2), (7.2, 12.2), (12.2, 18.4), (18.4, 23.2), (23.2, 30)]


def fader(signal, points):
    return signal * v.gain(v.curve(points))[:, None]


def music():
    # The source's first real bass downbeat at 22.78 s lands on the emergence.
    highpass = "highpass=f=27,equalizer=f=184:t=q:w=1.1:g=-1.0"
    score = v.decode(MUSIC, 4.38, 30, highpass)
    ending_at = 23.85
    end = v.decode(MUSIC, 152.78 + ending_at, 30 - ending_at, highpass)
    start = round(ending_at * R)
    blend = v.curve([(23.85, 0), (24.035, 1)])[start:]
    score[start:] = score[start:] * (1 - blend[:, None]) + end * blend[:, None]
    # As the tracking camera goes beneath the span, leave room for the short
    # near-field slap and damp the tick of the percussion. Reopen on the cut.
    covered = v.curve([(0, 0), (14.1, 0), (16.35, .56), (17.85, .65), (18.40, 0)])
    shaded = v.spectrum(score, 0, 1100)
    score += (shaded - score) * covered[:, None]
    score = v.stereo(score, v.curve([(0, .86), (7.2, .93), (14.1, .85),
                                     (16.3, .66), (17.9, .66), (18.5, 1), (30, .91)]))
    sub = v.spectrum(score, 0, 100)
    score += v.stereo(sub, .44) - sub
    return fader(score, [(0, -66), (.095, -3.0), (2.4, -1.4), (7.1, -.6),
                         (12.1, -.65), (14.4, -1.25), (16.6, -2.6), (17.8, -2.6),
                         (18.39, -1.0), (19.6, -2.3), (23.0, -2.6),
                         (24.2, -1.65), (26.7, -.9), (29.15, -1.6), (30, -40)])


def drive(rng):
    # Blade-pass, structural vibration and inverter harmonics share load but
    # only the higher partials carry the slow Doppler drift in the shore cuts.
    revs = v.curve([(0, 22.8), (2.2, 24.9), (5.16, 25.15), (7.9, 24.3),
                    (10.75, 24.2), (13.9, 25.6), (16.8, 25.35), (19, 24.6),
                    (24.0, 24.45), (29.9, 23.2)])
    revs += .085 * np.sin(2.2*T) + .06 * np.sin(3.77*T)
    phase = 2*np.pi*np.cumsum(revs)/R
    rotor = .57*np.sin(phase*3) + .33*np.sin(phase*6 + .19*np.sin(phase))
    rotor += .15*np.sin(phase*9 + 1.8) + .075*np.sin(phase*12 + .13*np.sin(phase*3))
    gears = .43*np.sin(phase*19.31 + .31*np.sin(phase)) + .13*np.sin(phase*28.97)
    vibration = v.noise(len(T), 63, 310, rng) * (.8+.18*np.sin(phase*3))
    motor = v.level(rotor, -23.4) + v.level(gears, -40.5) + v.level(vibration, -33)
    pos = v.curve([(0, -.14), (3.4, .15), (7.2, .03), (7.65, -.30), (11.8, .23),
                   (12.4, .03), (17.9, -.025), (18.65, .23), (22, -.18),
                   (23.25, .09), (30, -.2)])
    dry = v.panorama(motor, pos)
    # Real ferry bow wash supplies the uneven air/water interface around the
    # travelling hull. Keep its infrasonic wind and engine out of the new boat.
    wash = v.decode(FOREDECK, 39.4, 30, "highpass=f=440,lowpass=f=7900")
    turbulent = v.level(wash, -24.8)
    bow = v.decode(v.WATER, 83.78, 30, "highpass=f=360,lowpass=f=6300")
    turbulent += v.level(bow, -30.9)
    dry += v.place_field(turbulent, pos*.64, .77)
    distance = v.curve([(0, .81), (4.7, .95), (7.14, .97), (7.41, .17),
                        (11.96, .25), (12.41, 1), (17.99, .92), (18.57, .27),
                        (22.99, .25), (23.36, .41), (29.9, .12)])
    treble = dry - v.spectrum(dry, 0, 1750)
    dry -= treble * (.84*(1-distance))[:, None]
    return dry * distance[:, None]


def opening_pass(craft, score, direction):
    """Bring the photographed side of the hydraulic jet across the opening arc."""
    duration = 3.3
    tt = np.arange(round(duration*R))/R
    pan = direction * v.curve([(0, -.36), (.18, -.31), (.56, .04), (1.05, .33),
                               (2.1, .16), (duration, .08)], tt)
    surge = v.decode(FOREDECK, 102.32, duration, "highpass=f=390,lowpass=f=8300")
    surge = v.place_field(v.level(surge, -23), pan, .82)
    surge *= v.curve([(0, 0), (.010, .62), (.09, 1.2), (.26, 1), (.65, .95),
                      (1.06, .44), (1.62, .71), (2.2, .42), (duration, 0)], tt)[:, None]
    rps = v.curve([(0, 24.3), (.28, 25.7), (.82, 26.5), (1.42, 25.9),
                   (2.64, 25.1), (duration, 25.15)], tt)
    phase = np.cumsum(rps)*2*np.pi/R
    jet = .72*np.cos(4*phase) + .34*np.sin(8*phase+.13*np.sin(phase)) + .17*np.sin(12*phase+.3)
    jet = v.panorama(v.level(jet, -22.3), pan*.62)
    jet *= v.curve([(0, 0), (.018, .67), (.17, .80), (.7, .89), (1.18, .66),
                    (1.58, .53), (2.7, .27), (duration, 0)], tt)[:, None]
    n = len(tt)
    craft[:n] *= v.gain(v.curve([(0, 3.3), (.64, 3.1), (1.4, 1.5), (2.95, 0)], tt))[:, None]
    craft[:n] += surge+jet
    # Both real water takes contain a crest around 1.9 s. Ride the effects
    # bus locally, preserving headroom without changing the rest of the film.
    craft[:n] *= v.gain(v.curve([(0, -.25), (.25, -.25), (.50, 0), (1.69, 0),
                                  (1.84, -1.1), (1.98, -1.1), (2.20, 0)], tt))[:, None]
    score[:n] *= v.gain(v.curve([(0, -3.9), (.48, -3.9), (1.4, -2.1), (2.54, 0)], tt))[:, None]


def chine_contacts(craft):
    # Frame, struck chine, camera range, projected screen position and source
    # transient. The last event has a long propagation path to the far camera.
    marks = [(77, -1, 27.08, .265, 7.38), (422, -1, 38.87, .410, 24.86),
             (476, -1, 39.39, .403, 5.21), (731, 1, 171.70, -.304, 17.56)]
    events = []
    lead = .11
    duration = .71
    dt = np.arange(round(R*duration))/R - lead
    for frame, side, distance, pan, crest in marks:
        emitted = (frame-1)/30
        arrival = emitted + distance/343
        # Each take is an isolated real stroke of a wooden board in water.
        # Keep the high-frequency air spray close to the camera, the broader
        # body of the splash and damped hull sound survive the long crossing.
        cutoff = round(6000/(1+distance/110))
        wet = v.decode(SPLASH, crest-lead, duration, f"highpass=f=115,lowpass=f={cutoff}").mean(axis=1)
        envelope = v.window(-lead, -.046, .34, dt[-1], dt)
        ticks = np.linspace(-lead, duration-lead, 88)
        pressure = np.array([wave_sample(emitted+x, side)[1] for x in ticks])
        load = np.interp(dt, ticks, pressure)
        wet *= (.48+.52*load) * envelope
        wet *= v.gain(-21.9-v.db_rms(wet[(dt>-.024)&(dt<.18)]))
        # Water drives the nearby hull panel briefly. Its ring-down follows
        # contact, while the irregular splash tail remains above the surface.
        elapsed = np.clip(dt, 0, None)
        panel = np.exp(-elapsed/.055)*(1-np.exp(-elapsed/.009))
        mode = np.sin(2*np.pi*81*elapsed) + .31*np.sin(2*np.pi*217*elapsed+.35)
        wet += .19*panel*mode
        peak = wave_sample(emitted, side)[1]
        range_gain = 30/distance
        level = range_gain*peak
        out = v.panorama(wet*level, pan)
        v.insert(craft, out, arrival-lead)
        events.append(dict(picture_frame=frame, side="port" if side==1 else "starboard",
                           range_m=distance, camera_pan=pan, arrival_seconds=round(arrival,4),
                           contact_load=round(peak,4), field_source_peak_seconds=crest))
    return events


def quay():
    # Different takes on each bank locate an actual waterfront around the
    # craft. Source width and gain follow the listener instead of the boat.
    ripples = v.decode(v.WATER, 10.27, 30, "highpass=f=64,lowpass=f=5800")
    bed = fader(v.level(ripples, -31.1), [(0, -3), (7.05, -3), (7.54, 2),
                (11.98, 2), (12.55, -5), (16.0, -10), (18.19, -10),
                (18.64, 2), (23.0, 2), (23.55, 0), (30, -4)])
    people = np.zeros_like(bed)
    for at, source, length, panning, loudness, high in [
        (1.83, 17.92, 5.2, -.36, -37., 1350),
        (6.91, 5.41, 5.7, .27, -31.9, 3320),
        (18.06, 25.34, 6.10, -.38, -29.7, 3800),
        (23.26, 12.65, 6.74, .34, -34.3, 2430),
    ]:
        group = v.decode(v.PEOPLE, source, length, f"highpass=f=240,lowpass=f={high}")
        local = np.arange(len(group))/R
        group = v.place_field(v.level(group, loudness), panning, .71)
        group *= v.window(0, .53, length-.79, length, local)[:, None]
        v.insert(people, group, at)
    # Wheel-on-rail texture above the arch, heard ahead of the structure and
    # hidden again by its underside. Source motion and its early image are alike.
    wheels = v.decode(v.TRAM, 2.43, 6.85, "highpass=f=100,lowpass=f=1810")
    wt = np.arange(len(wheels))/R
    passage = v.place_field(v.level(wheels, -31.9),
                            v.curve([(0, .52), (3.46, .14), (6.85, -.39)], wt), .52)
    v.insert(bed, passage * v.window(0, 1.02, 4.20, 6.85, wt)[:, None], 10.71)
    return bed + people


def bridge(drive_stem, bank_stem, rng):
    # The bow enters at 14.1, followed by the microphone at 16.1. The two
    # send envelopes prevent the whole soundstage entering a reverb preset.
    boat_send = v.window(13.97, 14.94, 16.8, 17.85)
    listen_send = v.window(15.10, 16.16, 17.97, 18.43)
    feed = drive_stem * (.60*boat_send+.58*listen_send)[:, None]
    feed += bank_stem * (.42*listen_send)[:, None]
    feed = v.spectrum(feed, 74, 4600)
    return v.er(feed, .57, .91, .017, 3100,
                [(.0187, .48, .0023), (.0415, .33, -.0074),
                 (.0778, .22, .014), (.138, .13, -.016)], rng)


def write_pcm(output, name, samples):
    title = f"Asia One / River Film / {name}"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "s32le", "-ar", str(R), "-ac", "2",
           "-i", "-", "-map_metadata", "-1", "-metadata", f"title={title}"]
    if name in ("mix", "music"):
        cmd += ["-metadata", "comment=" + CREDIT]
    v.run(cmd + ["-c:a", "pcm_s24le", str(output / (name + ".wav"))],
          (samples.astype(np.int32) << 8).astype("<i4").tobytes())


def rebuild(output, opening):
    output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(61702026)
    craft = drive(rng)
    shore = quay()
    score = music()
    if opening != "steady":
        opening_pass(craft, score, 1 if opening == "left-to-right" else -1)
    contacts = chine_contacts(craft)
    stems = {"music": score, "waterjet": craft, "quays": shore,
             "underbridge": bridge(craft, shore, rng)}
    edge = v.window(0, .042, 29.66, 29.9998)
    for signal in stems.values():
        signal *= edge[:, None]
    # A single gain adjustment keeps the soundstage and stem ratios intact.
    # True-peak guard leaves room for AAC reconstruction without a limiter.
    levels = v.scan(sum(stems.values()))
    gain_db = min(-16.5 - levels["LUFS-I"], -1.75 - levels["dBTP"])
    accum = np.zeros((len(T), 2), dtype=np.int64)
    for name, signal in stems.items():
        pcm = np.rint(signal * v.gain(gain_db) * v.LIMIT).astype(np.int64)
        write_pcm(output, name, pcm)
        accum += pcm
    if abs(accum).max() >= v.LIMIT:
        raise ValueError("Printmaster would clip")
    write_pcm(output, "mix", accum)
    v.HERE = output
    stored = v.stored("mix").astype(np.int64)
    restored = sum(v.stored(name).astype(np.int64) for name in stems)
    if not np.array_equal(stored, restored):
        raise ValueError("Disk stems differ from the disk printmaster")
    mix = stored.astype(float)/v.LIMIT
    report = v.scan(mix)
    report.update(sample_frames=len(stored), sample_rate=R, fps=30, picture_frames=900,
                  opening=opening, chine_contacts=contacts,
                  stem_error_lsb=int(abs(stored-restored).max()),
                  channel_correlation=float(np.corrcoef(mix.T)[0, 1]))
    report["shot_rms_dBFS"] = {f"{start:g}-{end:g}": round(v.db_rms(mix[round(start*R):round(end*R)]), 2)
                                for start, end in SHOTS}
    report["source_sha256"] = {name: hashlib.sha256((v.SOURCES/name).read_bytes()).hexdigest()
                               for name in (MUSIC, FOREDECK, SPLASH, v.WATER, v.PEOPLE, v.TRAM)}
    (output/"measurements.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--opening", choices=("left-to-right", "right-to-left", "steady"), default="left-to-right")
    options = parser.parse_args()
    rebuild(options.output, options.opening)
