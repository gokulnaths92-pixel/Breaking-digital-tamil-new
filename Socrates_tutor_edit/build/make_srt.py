"""SRT for the edited reel (output timeline, pause trims applied). Caption copy is
the user's transcript, cleaned: 'or free skill-la' -> 'oru free skill', light trims."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import socrates as S
# (sentence index, caption chunks); chunk timing is split by syllable share of the spoken sentence
CAP = [
 (0, ["Ippo ellam AI kitta questions ketta,", "udane answer koduthu", "namma brain-a lazy aakkiruthu."]),
 (1, ["Itha solve panna, world-oda top trading firm", "Jane Street oru FREE skill", "launch pannirukkanga."]),
 (2, ["Athoda peru: Socratic Tutor."]),
 (3, ["Socrates-oda teaching style konjam different."]),
 (4, ["Students-kku answer direct-a kodukkama,", "thirumba thirumba questions kettu,", "avangale yosikka vechu", "answer vara vaippaaru."]),
 (5, ["Ithe thaan intha skill-um pannum."]),
 (6, ["Claude-la intha skill-a call panni,", "\"Teach me about LLM\"-nu ketten."]),
 (7, ["Periya topic-a sub-topics-a pirichu,", "different questions kettu,", "en level-a purinjukkuchu."]),
 (8, ["Athu vechu, enakku etha maari", "puriya vechuchu."]),
 (9, ["Ovvoru level-layum scorecard koduthu,", "namma-a improve pannikitte irukkum."]),
 (10, ["GitHub repo venumna", "comment-la \"skill\"-nu podunga,", "direct-a DM panren."]),
 (11, ["Ithu maari useful AI tricks-ku", "intha page-a follow pannunga."]),
]
def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
out = []; n = 1
for si, chunks in CAP:
    a, b, _ = S.SENT[si]
    syl = [sum(S._syl(w) for w in c.split()) for c in chunks]; tot = sum(syl); cum = 0
    for c, k in zip(chunks, syl):
        t0 = S.out_t(a + (b - a) * cum / tot); cum += k; t1 = S.out_t(a + (b - a) * cum / tot)
        out.append(f"{n}\n{ts(t0)} --> {ts(t1)}\n{c}\n"); n += 1
open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Socrates_tutor_captions.srt"), "w").write("\n".join(out))
print("\n".join(out[:4]))
