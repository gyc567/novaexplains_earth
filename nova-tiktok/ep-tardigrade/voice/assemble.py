import numpy as np, librosa, soundfile as sf, os, json, subprocess
bv={}; exec(open('build_voice.py').read().split('asyncio.run(main())')[0], bv)
OUT="/workspace/tardigrade/voice"; SR=24000; PAUSE=0.30
old=json.load(open('manifest.json'))
params={r['id']:r for r in old['lines']}
params['L14'].update(tts_rate_pct=40, atempo=1.10, pitch_shift_st=0.0)
fix={"L14":"regenerated: edge-tts rate +40%, atempo 1.10, internal sentence pause after 'Partly.' shortened 0.66s->0.35s (first pass rate +18%/atempo 1.10 = 1.90 wps)",
     "L15":"internal sentence pause shortened 0.765s->0.40s; synthesis unchanged (rate +18%, atempo 1.10); first pass 2.55 wps",
     "L17":"two internal sentence pauses shortened 0.745/0.74s->0.55s each; synthesis unchanged (rate +18%, atempo 1.10); first pass 2.54 wps"}
res=[]
for lid,seg,spk,text in bv['LINES']:
    p=params[lid]
    wav=f"{OUT}/lines/{lid}_{seg}_{spk.lower()}.wav"; mp3=wav[:-4]+".mp3"
    d,fp,fa=bv['measure_audio'](wav)
    ff=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",wav],text=True))
    words=bv['count_words'](text)
    voice="en-US-JennyNeural" if spk=="Nova" else "en-US-AriaNeural"
    e={"id":lid,"seg":seg,"speaker":spk,"voice":voice,"text":text,"words":words,
       "duration_s":round(ff,3),"wps":round(words/ff,2),"f0_pyin_hz":round(fp,1),"f0_ac_hz":round(fa,1),
       "tts_rate_pct":p['tts_rate_pct'],"atempo":p['atempo'],
       "pitch_shift_st":0.0 if spk=="Heroine" else p['pitch_shift_st'],
       "wav":wav,"mp3":mp3}
    if spk=="Heroine": e["heroine_voice_note"]="locked Aria original, no pitch shift"
    if lid in fix: e["regeneration_note"]=fix[lid]
    e["wps_gate_pass"]=2.6<=e["wps"]<=3.1
    if spk=="Nova": e["f0_gate_pass"]=180<=fp<=198
    res.append(e)
chunks=[]; cur=0.0; gaps=[]
for i,r in enumerate(res):
    y,_=librosa.load(r['wav'],sr=SR)
    r['start_s']=round(cur,3); r['end_s']=round(cur+len(y)/SR,3)
    chunks.append(y); cur+=len(y)/SR
    if i<len(res)-1:
        chunks.append(np.zeros(int(PAUSE*SR),dtype=np.float32)); gaps.append(PAUSE); cur+=PAUSE
full=np.concatenate(chunks); peak=np.max(np.abs(full))
if peak>0: full=full*(0.89/peak)
sf.write(f"{OUT}/tardigrade-dry-voice-full.wav",full,SR)
subprocess.run(["ffmpeg","-y","-v","error","-i",f"{OUT}/tardigrade-dry-voice-full.wav","-c:a","libmp3lame","-b:a","192k",f"{OUT}/tardigrade-dry-voice-full.mp3"],check=True)
def med(spk):
    y=np.concatenate([librosa.load(r['wav'],sr=16000)[0] for r in res if r['speaker']==spk])
    f0,vf,_=librosa.pyin(y,fmin=70,fmax=400,sr=16000); v=f0[vf&~np.isnan(f0)]; return round(float(np.median(v)),1)
ffull=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=noprint_wrappers=1:nokey=1",f"{OUT}/tardigrade-dry-voice-full.wav"],text=True))
summary={"episode":"ep-tardigrade","script":"script-draft.md confirmed by Eric 2026-12-24 10:43 (Asia/Shanghai)",
 "heroine_voice":"en-US-AriaNeural (edge-tts), original, no pitch shift; locked heroine voice since 2026-12-24, not a placeholder",
 "nova_voice":"en-US-JennyNeural (edge-tts) female base, pitch calibration only when median F0 outside 180-198 Hz; no echo, no electronic processing",
 "bgm":False,"subtitles":False,"male_voice":False,
 "total_duration_s":round(ffull,3),"pause_between_lines_s":PAUSE,
 "nova_overall_median_f0_hz":med("Nova"),"heroine_overall_median_f0_hz":med("Heroine"),
 "lines":res}
json.dump(summary,open(f"{OUT}/manifest.json","w"),ensure_ascii=False,indent=2)
for r in res: print(r['id'],r['speaker'],r['start_s'],r['end_s'],r['words'],r['duration_s'],r['wps'],r['f0_pyin_hz'],r['f0_ac_hz'],r['tts_rate_pct'],r['atempo'],r['pitch_shift_st'])
print(summary['total_duration_s'],summary['nova_overall_median_f0_hz'],summary['heroine_overall_median_f0_hz'])
