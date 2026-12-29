import numpy as np, librosa, soundfile as sf, os, shutil, json, subprocess
exec(open('tighten_test.py').read().split('for f,w in')[0])
os.makedirs('superseded',exist_ok=True)
def tighten_long(inp,outp,keep,min_long=0.45):
    y,_=librosa.load(inp,sr=SR)
    runs=[(s,e) for s,e in silences(y) if (e-s)/SR>=min_long]
    parts=[]; last=0; info=[]
    for s,e in runs:
        L=e-s; k=int(keep*SR)
        if L<=k: continue
        a=s+k//2; b=e-(k-k//2)
        parts.append(y[last:a]); last=b; info.append((round(L/SR,3),keep))
    parts.append(y[last:])
    sf.write(outp,np.concatenate(parts),SR)
    return info
log={}
# L14: re-synth rate +40, atempo 1.10, internal sentence pause -> 0.35s
shutil.copy("lines/L14_Seg5_nova.wav","superseded/L14_Seg5_nova_rate18_atempo110_wps1.90.wav")
shutil.copy("lines/L14_Seg5_nova.mp3","superseded/L14_Seg5_nova_rate18_atempo110_wps1.90.mp3")
bv['apply_atempo']("trials/L14_r40.wav","trials/L14_r40_a1.1.wav",1.10)
log['L14']=tighten_long("trials/L14_r40_a1.1.wav","lines/L14_Seg5_nova.wav",0.35)
# L15, L17: keep existing synthesis, shorten long internal sentence pauses
for lid,f,keep in [("L15","lines/L15_Seg6_nova.wav",0.40),("L17","lines/L17_Seg6_nova.wav",0.55)]:
    shutil.copy(f,f"superseded/{os.path.basename(f)}")
    shutil.copy(f[:-4]+".mp3",f"superseded/{os.path.basename(f)[:-4]}.mp3")
    tmp=f"trials/{lid}_tight.wav"
    log[lid]=tighten_long(f,tmp,keep)
    shutil.move(tmp,f)
for lid,seg in [("L14","Seg5"),("L15","Seg6"),("L17","Seg6")]:
    w=f"lines/{lid}_{seg}_nova.wav"
    subprocess.run(["ffmpeg","-y","-v","error","-i",w,"-c:a","libmp3lame","-b:a","192k",w[:-4]+".mp3"],check=True)
print(log)
