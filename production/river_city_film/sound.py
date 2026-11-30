"""Sound editorial for the city film. Field masters remain in audio/sources."""
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "audio/river_city_film"
spec = importlib.util.spec_from_file_location("asia_field_audio", ROOT / "audio/v2/mix.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
R = v.RATE
T = v.T
MUSIC = "Scott_Buckley_Origami.mp3"
MARKET = OUT / "sources/Covered_Market_3346.wav"
FOREDECK = "Ferry_Foredeck.wav"
START_FRAMES = (1,73,138,184,301,376,466,553,697,790)
CUTS = tuple((f-1)/30 for f in START_FRAMES) + (30.,)
CLOCK_HIT = (138-1)/30 + .083
CREDIT = "'Origami' by Scott Buckley - released under CC-BY 4.0. www.scottbuckley.com.au. Edited for this film."


def bell(pan, rng):
    """A small civic tower bell with a split tierce and two quieter upper rings."""
    seconds = 6.7
    tt = np.arange(round(seconds*R))/R
    nominal = 523.25  # The glassy C5 strike pitch sits above the C-minor groove.
    partials = [
        (.251, .30, 4.9, .012, .7), (.504, .51, 4.1, .009, 1.4),
        (.601, .46, 3.3, .006, 1.7), (.749, .25, 2.1, .005, .4),
        (1., .72, 2.8, .003, 2.4), (1.351, .22, 1.1, .002, 1.7),
        (1.767, .14, .72, .002, 1.4), (2.146, .12, .46, .0016, .8),
        (2.778, .077, .30, .001, 1.4), (3.285, .054, .20, .001, .2),
    ]
    body = np.zeros_like(tt)
    for ratio, amplitude, ring60, attack, phase in partials:
        frequency = nominal*ratio
        split = .62*np.sin(2*np.pi*frequency*tt+phase)
        split += .38*np.sin(2*np.pi*(frequency+(1.2+.38*ratio))*tt+phase+.23)
        body += amplitude*split*np.exp(-6.91*tt/ring60)*(1-np.exp(-tt/attack))
    clapper = v.noise(len(tt), 470, 3100, rng)*np.exp(-tt/.017)*(1-np.exp(-tt/.0018))
    body += .20*clapper
    # Peak-normalise just the direct original. Façade and river reflections
    # will appear beneath and beyond it, with distinct arrival angles.
    body /= np.max(abs(body))
    live = v.panorama(body, pan)
    diffuse = v.er(live, .43, 1.74, .043, 2510,
                   [(.038,.19,.006),(.092,.145,-.019),(.177,.091,.028),(.288,.070,-.017)],rng)
    return live+.74*diffuse


def steps(length, pace, drift, loudness, rng):
    """One pedestrian's left and right soles on the covered stone pavement."""
    track = np.zeros((round(length*R),2))
    start = .25
    count = 0
    while start < length-.35:
        tt = np.arange(round(.31*R))/R
        # Heel loading is broad and damped, then a shorter, softer toe and
        # grit roll. Small changes in sole and pace avoid a repeated loop.
        alternate = 1 if count%2==0 else -1
        pitch = rng.uniform(63,93)
        heel = np.sin(2*np.pi*(pitch*tt+.18*(1-np.exp(-tt/.021))))*np.exp(-tt/.043)
        grit = v.noise(len(tt),450,3000,rng)*np.exp(-tt/.029)
        toe_time = rng.uniform(.084,.135)
        toe_t = np.maximum(0,tt-toe_time)
        toe = v.noise(len(tt),260,1900,rng)*np.exp(-toe_t/.037)*(1-np.exp(-toe_t/.009))
        foot = (.72*heel+.43*grit)*(1-np.exp(-tt/.004)) + .24*toe
        foot /= np.sqrt(np.mean(foot[:round(.08*R)]**2))
        p = np.interp(start,[0,length],drift)+alternate*.028
        near = np.sin(np.pi*start/length)**.60
        foot *= v.gain(loudness+rng.uniform(-1.6,1.2)) * (.25+.75*near)
        v.insert(track,v.panorama(foot,p),start)
        start += 1/pace + alternate*.013 + rng.uniform(-.020,.020)
        count += 1
    return track


def score_section():
    # The original breakdown trades full drums for muted keys, short bass
    # figures and small high percussion. Its cadential answer has the same
    # underlying pulse as the closing bars of the recorded arrangement.
    highpass = "highpass=f=31,equalizer=f=205:t=q:w=1.1:g=-1.1"
    source = v.decode(MUSIC, 68.38, 30, highpass)
    at = 22.28
    last = v.decode(MUSIC, 151.58+at, 30-at, highpass)
    n = round(at*R)
    blend = v.curve([(at,0),(22.42,1)])[n:,None]
    source[n:] = source[n:]*(1-blend) + last*blend
    return source


def field(name, source, length, lo, hi, loudness, pan, width):
    take = v.decode(name, source, length, f"highpass=f={lo},lowpass=f={hi}")
    return v.place_field(v.level(take,loudness),pan,width)


def place(target, clip, start, attack, release):
    length = len(clip)/R
    t = np.arange(len(clip))/R
    v.insert(target,clip*v.window(0,attack,length-release,length,t)[:,None],start)


def music():
    score = score_section()
    # The clock and the buildings open up in stereo as the camera pulls away.
    soften = v.curve([(0,.03),(2.30,.03),(2.82,.12),(4.40,.24),(4.65,.38),(6.24,0),
                      (12.16,0),(12.83,.12),(15.31,.12),(15.90,0),(18.27,0),(18.84,.07),(23.38,0)])
    score += (v.spectrum(score,0,1500)-score)*soften[:,None]
    score = v.stereo(score,v.curve([(0,.81),(2.52,.77),(4.69,.71),(6.60,.98),
                                     (12.46,.91),(12.87,.84),(15.31,.84),(15.96,1.0),(18.28,1.0),
                                     (18.73,.81),(23.30,.93),(26.8,1)]))
    gain = v.curve([(0,-44),(.12,-5.2),(1.65,-3.4),(2.42,-4.8),(3.70,-4.7),
                    (4.64,-7.2),(5.56,-6.0),(6.29,-3.15),(9.85,-2.85),(10.34,-4.4),
                    (12.37,-4.1),(12.92,-4.8),(15.28,-4.85),(15.93,-3.25),
                    (18.20,-3.10),(18.88,-5.25),(22.1,-4.3),
                    (23.43,-2.80),(26.10,-2.35),(28.35,-2.75),(29.30,-3.8),(30,-24)])
    return score*v.gain(gain)[:,None]


def boat_intro():
    length = 2.4
    close = field(FOREDECK,68.96,length,180,4800,-25.7,0.,.75)
    t = np.arange(len(close))/R
    pan = v.curve([(0,-.13),(.75,.02),(length,.30)],t)
    phase = 2*np.pi*np.cumsum(v.curve([(0,67),(.59,75.4),(1.42,69.5),(length,64)],t))/R
    tone = v.level(np.sin(phase)+.29*np.sin(phase*2+.17*np.sin(.27*phase)),-37.4)
    close = v.place_field(close,pan,.76) + v.panorama(tone,pan)
    distance = v.curve([(0,0),(.47,0),(1.39,.73),(2.11,.99),(length,1)],t)
    close += (v.spectrum(close,0,900)-close)*distance[:,None]
    close *= v.gain(-20.0*distance)[:,None]
    return close*v.window(0,.045,1.69,length,t)[:,None]


def river(boat):
    track = np.zeros((len(T),2))
    bank = field(v.WATER,47.72,3.25,74,5200,-26.1,.08,.83)
    place(track,bank,0,.035,.95)
    v.insert(track,boat,0)
    # Water travels across the entire stereo field beneath the distant skyline.
    basin = field(v.WATER,114.05,3.74,105,1650,-32.5,-.10,.95)
    place(track,basin,15.24,.67,.62)
    across = field(v.WATER,100.85,7.30,102,1150,-36,.14,.58)
    place(track,across,22.70,1.32,.69)
    park = field(v.WATER,64.4,3.85,140,2820,-31.8,-.30,.70)
    place(track,park,26.15,.62,.69)
    return track


def civic_tower(rng):
    track = np.zeros((len(T),2))
    # A single municipal chime is intelligible even at the foot of the tower.
    # The clock is grounded on the quay; the bell tail crosses into the aerial.
    v.insert(track,bell(.10,rng)*v.gain(-11.9),CLOCK_HIT)
    voices = field(v.PEOPLE,13.4,3.05,250,2480,-32.9,-.22,.63)
    place(track,voices,2.14,.47,.72)
    return track


def streets(rng):
    track = np.zeros((len(T),2))
    # Rolling transit comes from below the two-tower skybridge and opens
    # out between the tall street walls. Do not place a train on that bridge.
    rail = field(v.TRAM,1.23,7.20,65,1130,-31.8,0,.52)
    t = np.arange(len(rail))/R
    rail = v.place_field(rail,v.curve([(0,-.52),(2.2,-.37),(4.7,.02),(7.20,.30)],t),.61)
    rail += .68*v.er(rail,.34,1.34,.067,1850,[(.078,.23,-.011),(.151,.14,.023)],rng)
    place(track,rail,5.54,1.16,1.53)
    high_air = v.noise(len(T),120,820,rng)
    breeze = v.panorama(v.level(high_air,-40.0),-.12)
    track += breeze*v.window(5.91,6.81,9.78,10.48)[:,None]
    street = field(v.PEOPLE,32.53,3.37,155,2730,-32.9,.16,.70)
    street += .59*v.er(street,.21,.91,.048,2630,[(.051,.18,-.012),(.102,.14,.017)],rng)
    place(track,street,9.67,.58,.72)
    # At the cross-river cut, low traffic is detached from any one person
    # or street. The open shore has a shorter, softer horizon than the arcades.
    horizon = field(v.TRAM,6.03,3.45,62,360,-38.9,.11,.91)
    place(track,horizon,15.41,.66,.75)
    near = field(v.PEOPLE,4.68,5.25,145,2950,-30.8,.14,.90)
    # The original north-quay pedestrians cross on two pavements. Their pace
    # is about 1.6 footfalls per second. Shielded arcades give a short return.
    near += steps(5.25,1.61,(.37,.16),-29.7,rng)
    near += steps(5.25,1.52,(-.15,-.35),-32.9,rng)
    near += .55*v.er(near,.25,.66,.026,3650,[(.031,.21,-.007),(.061,.12,.014)],rng)
    place(track,near,18.29,.62,.83)
    distant = field(v.PEOPLE,27.12,7.30,230,1060,-36.1,-.15,.61)
    place(track,distant,22.70,1.27,.62)
    entrance = field(v.PEOPLE,40.33,3.96,260,2660,-34.1,.28,.7)
    place(track,entrance,26.04,.65,.75)
    return track


def market():
    # Through the market frontage, multiple distant groups blend into one
    # diffuse exterior bed. Remove the consonant range from each group.
    target = np.zeros((len(T),2))
    length = CUTS[6]-CUTS[5]
    murmur = field(MARKET,39.72,length,180,920,-39.0,-.32,0.)
    murmur += field(MARKET,54.03,length,195,760,-40.7,.21,0.)
    murmur += field(MARKET,82.86,length,170,820,-40.2,-.02,0.)
    murmur = v.level(v.spectrum(murmur,150,880),-35.5)
    place(target,murmur,CUTS[5],.50,.68)
    return target


def save(name, samples):
    command = ["ffmpeg","-v","error","-y","-f","s32le","-ar",str(R),"-ac","2","-i","-",
               "-metadata","title=亚洲一号 · 绿荫两岸 / "+name]
    if name in ("mix","music"):
        command += ["-metadata","comment="+CREDIT]
    with TemporaryDirectory(dir=OUT) as tmp:
        pending = Path(tmp)/(name+".wav")
        v.run(command+["-c:a","pcm_s24le",str(pending)],
              (samples.astype(np.int32)<<8).astype("<i4").tobytes())
        pending.replace(OUT/pending.name)


def rebuild():
    OUT.mkdir(parents=True,exist_ok=True)
    rng = np.random.default_rng(1726481)
    boat = boat_intro()
    tracks = {"music":music(),"river":river(boat),"clock":civic_tower(rng),
              "streets":streets(rng),"market":market()}
    clean = v.window(0,.020,29.66,29.9998)
    for s in tracks.values():
        s *= clean[:,None]
    pre = v.scan(sum(tracks.values()))
    gain = v.gain(min(-17.1-pre["LUFS-I"],-1.75-pre["dBTP"]))
    total = np.zeros((len(T),2),np.int64)
    for name,track in tracks.items():
        samples = np.rint(track*gain*v.LIMIT).astype(np.int64)
        save(name,samples)
        total += samples
    if abs(total).max()>=v.LIMIT:
        raise RuntimeError("24-bit master would clip")
    save("mix",total)
    v.HERE = OUT
    stored = v.stored("mix").astype(np.int64)
    restored = sum(v.stored(name).astype(np.int64) for name in tracks)
    if not np.array_equal(stored,restored):
        raise RuntimeError("Stored tracks do not rebuild the stereo master")
    signal = stored.astype(float)/v.LIMIT
    report = v.scan(signal)
    report.update(sample_frames=len(stored),rate=R,channels=2,stem_error_lsb=0,
                  title="亚洲一号 · 绿荫两岸",shot_starts_frames=START_FRAMES,
                  clock_strike_seconds=round(CLOCK_HIT,6),boat_audio_end_seconds=len(boat)/R,
                  channel_correlation=round(float(np.corrcoef(signal.T)[0,1]),5))
    report["shot_rms_dBFS"] = {f"{a:g}-{b:g}": round(v.db_rms(signal[round(a*R):round(b*R)]),3)
                               for a,b in zip(CUTS,CUTS[1:])}
    report["boat_rms_dBFS"] = {f"{a:g}-{b:g}":round(v.db_rms(boat[round(a*R):round(b*R)]*gain),3)
                               for a,b in ((.15,.55),(1.35,1.75),(2.0,2.4))}
    market_pcm = v.stored("market").astype(float)/v.LIMIT
    street, skyline = (round(x*R) for x in CUTS[5:7])
    passage = market_pcm[street:skyline]
    energy = abs(np.fft.rfft(passage*np.hanning(len(passage))[:,None],axis=0))**2
    hz = np.fft.rfftfreq(len(passage),1/R)
    report["market_exterior"] = dict(street_rms_dBFS=round(v.db_rms(passage),3),
        band_2_to_6_kHz_relative_dB=round(float(10*np.log10(energy[(hz>=2000)&(hz<=6000)].sum()/energy.sum())),2),
        samples_outside_shot=int(np.count_nonzero(market_pcm[:street])+np.count_nonzero(market_pcm[skyline:])))
    if report["market_exterior"]["samples_outside_shot"]:
        raise ValueError("Market audio extends beyond the exterior street shot")
    files = [v.SOURCES/name for name in (MUSIC,FOREDECK,v.WATER,v.TRAM,v.PEOPLE)]+[MARKET]
    report["source_sha256"] = {path.relative_to(ROOT).as_posix():hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    report["mix_sha256"] = hashlib.sha256((OUT/"mix.wav").read_bytes()).hexdigest()
    with TemporaryDirectory() as temp:
        test = Path(temp)/"viewing.m4a"
        v.run(["ffmpeg","-v","error","-i",str(OUT/"mix.wav"),"-c:a","aac","-b:a","320k",str(test)])
        pcm = v.run(["ffmpeg","-v","error","-i",str(test),"-t","30","-f","f32le","-"]).stdout
        decoded = np.frombuffer(pcm,"<f4").reshape(-1,2)
        report["aac_320k"] = dict(v.scan(decoded),sample_frames=len(decoded))
    (OUT/"measurements.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    rebuild()
