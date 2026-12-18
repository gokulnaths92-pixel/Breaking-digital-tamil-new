import numpy as np,subprocess,re,json
from scipy.signal import butter,sosfilt,find_peaks
a=np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i","voice16k.wav","-f","s16le","-"],capture_output=True).stdout,np.int16).astype(float)
sos=butter(4,[300,2500],btype='band',fs=16000,output='sos'); b=sosfilt(sos,a)
w=160; e=np.sqrt((b[:len(b)//w*w].reshape(-1,w)**2).mean(1)); db=20*np.log10(e+1)
k=np.hanning(7);k/=k.sum(); sm=np.convolve(db,k,'same')
pk,_=find_peaks(sm,prominence=3,distance=7,height=np.percentile(sm,40))
nuc=pk/100
S=["Ippo ellam AI kitta questions ketta, athu udane answer koduthu namma brain-a romba lazy aakkiruthu.",
"Itha solve pandrathukku world-oda one of the top trading firm Jane Street or free skill-la launch pannirukkanga.",
"Athoda peru thaan Socratic Tutor.",
"Socrates-oda teaching style-e konjam different-a irukkum.",
"Eppavume students-kku answer direct-a kodukkama, avanga kitta thirumba thirumba questions kettu, avangale yosikka vechu answer varavapparu.",
"Ippo ithe thaan intha skill-ume pannum.",
"Itha test pandrakkandi Claude-la intha skill-a call pannittu, Teach me about LLM-nu ketten.",
"Ippo antha periya topic-a multiple sub-topic-a pirichittu, athula different questions kettu enoda level-a understand panni vechukkuchu.",
"Ippo atha vechukkittu antha topic-a enakku etha maari puriya vechuchu.",
"Ippo namma learn panra ovvoru level-layum scorecard koduthu namma-a aduthaduthu improve pannikkitte irukkum.",
"Intha skill-oda GitHub repo venumna comment-la skill-nu podunga, ungalukku direct-a send panniduren.",
"Intha maari useful-ana AI tricks therinjukkura-kku intha page-a follow panni vechukkonga."]
def syl(wd):
    wd=wd.lower().replace("llm","elelem").replace("ai","ei") if wd.lower() in("ai","llm") else wd.lower()
    n=len(re.findall(r"[aeiouy]+",wd)); return max(1,n)
words=[];
for si,s in enumerate(S):
    for wd in s.split(): words.append((si,wd,syl(wd)))
tot=sum(x[2] for x in words); print("syllables",tot,"nuclei",len(nuc))
# map cumulative syllable fraction -> nucleus index
cum=0;res=[]
for si,wd,n in words:
    i0=int(round(cum/tot*(len(nuc)-1))); cum+=n; i1=int(round(cum/tot*(len(nuc)-1)))
    res.append(dict(s=si,w=wd,t0=float(nuc[i0]),t1=float(nuc[max(i0,i1-1)])+0.12))
json.dump(res,open("words_est.json","w"),indent=0)
for si in range(len(S)):
    ws=[r for r in res if r["s"]==si]; print(f"{ws[0]['t0']:6.2f}-{ws[-1]['t1']:6.2f}  {S[si][:70]}")
