import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
plt.rcParams.update({"font.size":9,"axes.spines.top":False,"axes.spines.right":False,"font.family":"DejaVu Sans"})
BL,OR,GR="#2a6fbb","#d9822b","#6b6b6b"
# (mean, lo, hi) from fair_comparison_summary.md Section 3
D={"good":{"D0":{"C*−P*":((19.89,-13.24,53.01),(25.91,-2.00,53.83)),
 "C*$_{Pth}$−P*":((8.97,-23.48,41.43),(9.81,-25.33,44.95)),
 "M*−P*":((-284.68,-327.67,-241.68),(-260.33,-314.95,-205.72)),
 "C$_{ovr}$−P*":((-406.75,-449.06,-364.44),(-465.13,-504.60,-425.66))},
 "D2":{"C*−P*":((-73.20,-125.93,-20.47),(-9.66,-53.28,33.97)),
 "C*$_{Pth}$−P*":((22.38,-23.93,68.68),(62.55,6.42,118.68)),
 "M*−P*":((-232.30,-300.39,-164.22),(-234.47,-318.24,-150.71)),
 "C$_{ovr}$−P*":((-336.10,-376.66,-295.54),(-377.05,-422.47,-331.62))}},
"failures":{"D0":{"C*−P*":((0.88,0.16,1.60),(0.59,-0.16,1.34)),
 "C*$_{Pth}$−P*":((-0.36,-0.97,0.26),(-0.51,-1.15,0.13)),
 "M*−P*":((2.87,2.08,3.66),(8.45,7.24,9.66)),
 "C$_{ovr}$−P*":((0.12,-0.50,0.75),(-0.72,-1.35,-0.10))},
 "D2":{"C*−P*":((2.84,1.62,4.06),(1.14,0.09,2.20)),
 "C*$_{Pth}$−P*":((-1.20,-2.20,-0.19),(-2.54,-3.68,-1.40)),
 "M*−P*":((0.78,-0.67,2.23),(7.06,5.26,8.87)),
 "C$_{ovr}$−P*":((-2.42,-3.52,-1.33),(-4.11,-5.13,-3.09))}}}
fig,ax=plt.subplots(2,2,figsize=(7.2,5.2),sharey=True)
for i,m in enumerate(["good","failures"]):
  for j,d in enumerate(["D0","D2"]):
    a=ax[i,j]; rows=list(D[m][d]); 
    for k,r in enumerate(rows):
      for off,(v,c,mk,lab) in zip((-0.15,0.15),zip(D[m][d][r],(BL,OR),("o","s"),("Synthetic N = 28","Practitioners N = 30"))):
        a.errorbar(v[0],k+off,xerr=[[v[0]-v[1]],[v[2]-v[0]]],fmt=mk,color=c,ms=5,capsize=2,lw=1.2,label=lab if (k==0) else None)
    a.axvline(0,color=GR,lw=.8); a.set_yticks(range(len(rows))); a.set_yticklabels(rows); a.invert_yaxis()
    a.set_title(("Good units" if m=="good" else "Failures")+" per 14 d, "+("normal (D0)" if d=="D0" else "strong shift (D2)"),fontsize=9)
    a.set_xlabel("Difference vs P* (95% interval across replications)",fontsize=8)
ax[0,0].legend(frameon=False,fontsize=8,loc="lower left")
fig.tight_layout(); fig.savefig("fig7_equal_budget_contrasts.png",dpi=300); fig.savefig("fig7_equal_budget_contrasts.pdf")
# Fig 8: lab
fig,ax=plt.subplots(1,2,figsize=(7.2,3.2))
modes=["P","C","M"]; col={"P":GR,"C":BL,"M":OR}; hat={"P":"","C":"//","M":".."}
cost={"normal":{"P":(45.0,0),"C":(46.2,6.9),"M":(34.8,10.6)},"shift":{"P":(62.5,0),"C":(78.6,17.4),"M":(76.6,31.2)}}
a=ax[0]
for ci,cd in enumerate(cost):
  for mi,m in enumerate(modes):
    x=ci+(mi-1)*0.26; v=cost[cd][m]
    a.bar(x,v[0],0.24,color=col[m],hatch=hat[m],edgecolor="white",label=m if ci==0 else None)
    a.errorbar(x,v[0],yerr=v[1],color="k",lw=.8,capsize=2)
a.set_xticks([0,1]); a.set_xticklabels(["Normal twin","Biased twin (shift)"]); a.set_ylabel("Downtime cost (min per decision)")
a.set_title("Behavioural cost (mean ± SD)",fontsize=9); a.legend(title="Mode",frameon=False,fontsize=8,loc="upper left")
sc={"Workload":{"P":(2.18,1.06),"C":(4.38,.73),"M":(4.82,.85)},"Agency":{"P":(2.02,.73),"C":(5.57,1.02),"M":(6.29,.63)},"Trust":{"P":(2.87,1.07),"C":(5.50,.94),"M":(4.85,1.33)}}
a=ax[1]
for ci,s in enumerate(sc):
  for mi,m in enumerate(modes):
    x=ci+(mi-1)*0.26; v=sc[s][m]
    a.bar(x,v[0],0.24,color=col[m],hatch=hat[m],edgecolor="white"); a.errorbar(x,v[0],yerr=v[1],color="k",lw=.8,capsize=2)
a.set_xticks(range(3)); a.set_xticklabels(list(sc)); a.set_ylim(1,7.6); a.set_ylabel("Rating (1–7)"); a.set_title("Subjective scales (mean ± SD)",fontsize=9)
fig.tight_layout(); fig.savefig("fig8_practitioner_lab.png",dpi=300); fig.savefig("fig8_practitioner_lab.pdf")
