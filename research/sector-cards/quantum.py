from engine import *
S={"Platform":BLUE,"Pure play":PURP,"Enabler":TEAL,"Security":GOLD}
def p(t,r,b=False): return (t,r,b)
L=[
dict(n="SUPERCONDUCTING",s="Chips colder than space",st="Platform",hot=True,short="Qubits on chips cooled near absolute zero. IBM and Google lead.",
 what="Qubits built on chips and cooled to near absolute zero. The most mature approach: IBM and Google lead, Rigetti is the pure play.",
 how=["Qubits are tiny superconducting circuits","Dilution fridges cool them below -273C","Fast gates, but errors need correcting"],
 solid=[p("IBM","IBM: largest quantum roadmap"),p("GOOGL","Alphabet: Willow chip, error correction")],spec=[p("RGTI","Rigetti: superconducting pure play")],
 cat=["Error-correction milestones","Late Jan earnings"],risk=["Fault-tolerant machines are years away","RGTI -52% YTD"],
 read="IBM is 12% over its 50-day. RGTI is 8% under.",next="Late Jan: IBM (est.)  |  Early Feb: GOOGL (est.)  |  Late Feb: RGTI (est.)"),
dict(n="TRAPPED ION",s="Atoms held by lasers",st="Pure play",hot=True,short="Charged atoms held and controlled with lasers. Highest accuracy.",
 what="Charged atoms trapped and controlled with lasers. Slower than superconducting, but the most accurate qubits built so far.",
 how=["Ions are held in electromagnetic traps","Lasers set and read each qubit","Identical atoms mean fewer errors"],
 solid=[p("HON","Honeywell: majority owner of Quantinuum")],spec=[p("QNT","Quantinuum: IPO'd June at $60"),p("IONQ","IonQ: revenue +336%, $1.2B backlog")],
 cat=["IonQ UK and Utah deals (Dec 5-7)","QNT raised its outlook"],risk=["QNT +60% in a month, stretched","Pre-profit, rich valuations"],
 read="QNT is 30% over its 50-day after +15% in a month. IONQ is 7% under.",next="Late Jan: HON (est.)  |  Late Feb: IONQ (est.)  |  Mar: QNT (est.)"),
dict(n="NEUTRAL ATOM + PHOTONIC",s="Atoms and light",st="Pure play",short="Qubits from neutral atoms or particles of light.",
 what="Two newer approaches: neutral atoms held by laser tweezers, and photonic qubits made of light that can run at room temperature.",
 how=["Neutral atoms scale to thousands of qubits","Photonic qubits travel over fiber","Both are earlier stage than ions or chips"],
 solid=[],spec=[p("INFQ","Infleqtion: neutral atom, IPO'd Feb"),p("XNDU","Xanadu: photonic, -76% YTD"),p("QUBT","Quantum Computing Inc: photonic chips")],none_note="All recent listings or pre-scale. No steady name.",
 cat=["Qubit-count milestones","Government contracts"],risk=["Share overhang (XNDU registered 294M for resale)","Cash burn"],
 read="XNDU is -78% YTD on share supply. INFQ sits 6% under its 50-day.",next="Mar: INFQ, XNDU, QUBT (est.)"),
dict(n="OTHER APPROACHES",s="Big bets, long odds",st="Platform",hot=True,short="Topological, cat qubits and annealing.",
 what="Big-tech moonshots (Microsoft's topological qubits, Amazon's cat qubits) and annealing, which solves optimization problems today.",
 how=["Topological qubits promise built-in stability","Cat qubits cut error-correction overhead","Annealers solve optimization now"],
 solid=[p("MSFT","Microsoft: Majorana topological chip"),p("AMZN","Amazon: Ocelot cat-qubit chip")],spec=[p("QBTS","D-Wave: annealing + gate model")],
 cat=["Big-tech research papers","Annealing customer wins"],risk=["Quantum is a small slice of MSFT and AMZN","QBTS -63% YTD"],
 read="AMZN is 2% under its 50-day. MSFT is 14% under, QBTS 19% under.",next="Late Jan: MSFT (est.)  |  Early Feb: AMZN (est.)  |  Late Feb: QBTS (est.)"),
dict(n="SOFTWARE + HYBRID",s="Linking quantum to GPUs",st="Enabler",short="Software that programs quantum machines and links them to GPUs.",
 what="Software to program quantum computers and run them alongside GPUs. Error correction needs fast classical computing next to the qubits.",
 how=["Write programs once, run on any hardware","GPUs decode errors in real time","Cloud access to many machines"],
 solid=[p("NVDA","Nvidia: CUDA-Q, NVQLink")],spec=[p("HQ","Horizon Quantum: software, IPO'd March")],
 cat=["GPU-quantum integration (QNT decoding milestone)","Cloud quantum access"],risk=["NVDA's own selloff","Small software market today"],
 read="Hybrid is the near-term path. NVDA is 31% under its 50-day.",next="Late Feb: NVDA (est.)"),
dict(n="ENABLERS",s="Lasers, fridges, test",st="Enabler",short="Lasers, cryogenics and test gear every quantum lab buys.",
 what="The lasers, optics, cryogenic probes and control electronics every quantum lab needs, whichever approach wins.",
 how=["Lasers control ions and atoms","Cryogenic probes test chips cold","Control electronics drive each qubit"],
 solid=[p("KEYS","Keysight: quantum control + test"),p("COHR","Coherent: lasers and optics")],spec=[p("FORM","FormFactor: cryogenic probing")],
 cat=["Lab build-outs","Government quantum funding"],risk=["Quantum is a small part of revenue","Semis cycle"],
 read="Paid whoever wins. COHR is 7% over its 50-day.",next="Early Feb: COHR (est.)  |  Late Feb: KEYS (est.)"),
dict(n="POST-QUANTUM SECURITY",s="Quantum-safe",st="Security",hot=True,short="New encryption built to survive quantum computers.",
 what="New encryption designed to resist quantum attacks. On Dec 2 the NSA told national security systems to speed up the switch.",
 how=["Replace RSA and ECC with new algorithms","Upgrade chips, networks and software","Government deadlines force spending"],
 solid=[p("PANW","Palo Alto: quantum-safe network security")],spec=[p("LAES","SEALSQ: post-quantum chips"),p("ARQQ","Arqit: quantum-safe encryption"),p("BTQ","BTQ: post-quantum security")],
 cat=["NSA push (Dec 2)","Big tech backing the transition"],risk=["Stretched after the spike","Tiny revenue (LAES, ARQQ, BTQ)"],
 read="The hot layer: LAES +122% in a month. Late to chase.",next="Ongoing: NSA and NIST migration deadlines"),
]
cfg=dict(layers=L,styles=S,series="QUANTUM COMPUTING MAP",map_title="QUANTUM COMPUTING",flag=("Catalyst within 60 days",GOLD),
 map_foot1="Rebounding on the NSA's Dec 2 post-quantum push. QNT and the security names lead.",map_foot2="Platform = big tech  |  Pure play = high risk  |  Enabler = picks + shovels")
if __name__=="__main__":
    import os; os.makedirs("quantum",exist_ok=True)
    build_map(cfg,"quantum/Quantum_Map.png")
    for i,d in enumerate(L): build_layer(cfg,i,f"quantum/Quantum_Layer_{i+1:02d}_{slug(d['n'])}.png")
    print("done")
