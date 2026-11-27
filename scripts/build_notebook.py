"""Build and (separately) execute the project notebook."""
import nbformat as nbf
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
nb = nbf.v4.new_notebook()
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
               "language_info": {"name": "python", "version": "3.12"}}
md = lambda t: nb.cells.append(nbf.v4.new_markdown_cell(t))
code = lambda t: nb.cells.append(nbf.v4.new_code_cell(t))

md("# What a Candlestick Actually Knows\nMunzeleen Sarwar.\n\nThis notebook walks through all seven sections of the project in order. Seed 42 throughout, 78 intraday steps per day. All headline numbers match data/results.json, which the full run script (scripts/run_all.py) produced with larger trial counts.")
code("""import sys, os, json
sys.path.insert(0, os.path.abspath('..'))
import numpy as np, pandas as pd
from candlestick_vol import *
from candlestick_vol.estimators import close_to_close_var, all_variances
SEED = 42; M = 78; SQ = np.sqrt(252)
print('package loaded, seed', SEED)

def chain_series(rng, n, sigma_d, drift_d=0.0, gap_sigma=0.0):
    # Chain exact relative bars into one continuous price series.
    o, h, l, c = exact_bar(rng, sigma_d, m=M, drift=drift_d, n=n)
    O=np.zeros(n); H=np.zeros(n); L=np.zeros(n); C=np.zeros(n); level=0.0
    for i in range(n):
        start = level + (rng.normal(0, gap_sigma) if gap_sigma>0 else 0.0)
        O[i]=start; H[i]=start+h[i]; L[i]=start+l[i]; C[i]=start+c[i]; level=C[i]
    return tuple(np.exp(x) for x in (O,H,L,C))

def vols(O,H,L,C):
    return {k: round(float(np.sqrt(max(v,0)*252)*100),2) for k,v in all_variances(O,H,L,C).items()}""")

md("## Section 0 - The bar, the estimator, and what efficiency means\nClose-to-close uses two prices per day. The range uses the full travel. A deceptive day has zero recorded range but a real move, and range estimators see nothing on it.")
code("""O=np.array([100.,100.]); H=np.array([100.,108.]); L=np.array([100.,94.]); C=np.array([103.,101.])
print('day_range:', np.round(day_range(O,H,L,C),4))
print('open_close_var:', round(open_close_var(O,C),6))
print('deceptive_day_mask:', deceptive_day_mask(O,H,L,C))""")

md("## Section 1 - Simulating an honest price bar\nThe naive grid bar misses travel between grid points. The exact bar draws the Brownian bridge maximum and minimum for every step. Certification compares the mean squared range with the closed-form value 4 log(2) sigma^2.")
code("""rng = np.random.default_rng(SEED); sd = 0.20/SQ
o,h,l,c = exact_bar(rng, sd, m=M, n=20000)
theory = 4*np.log(2)*sd**2
print('exact: mean squared range', round(float(np.mean((h-l)**2)),6), 'theory', round(theory,6),
      'error %', round(100*(np.mean((h-l)**2)/theory-1),2))
rng = np.random.default_rng(SEED); rs=[]
for _ in range(5000):
    _,hh,ll,_ = naive_bar(rng, sd, m=M); rs.append(hh-ll)
print('naive grid: error %', round(100*(np.mean(np.array(rs)**2)/theory-1),2))
print('bridge_max example (0 to 0.01, sigma 0.005):', round(float(bridge_max(0.0,0.01,0.005,np.random.default_rng(SEED))),5))""")

md("## Section 2 - Four estimators and the assumption each one buys\nParkinson: range only, no drift or gaps. Garman-Klass: range plus body, same assumptions, more efficient. Rogers-Satchell: drift cancels. Yang-Zhang: adds the overnight move.")
code("""rng = np.random.default_rng(SEED); sd = 0.20/SQ
O,H,L,C = chain_series(rng, 250, sd)
v = vols(O,H,L,C)
print('250 clean days, true vol 20%:'); print(v)
print('parkinson_var (per day):', round(parkinson_var(O,H,L,C),6))""")

md("## Section 3 - Measure the efficiency yourself, then break it\n100 trials of 20 days here (300 in the full run). Efficiency is the variance of close-to-close divided by the variance of the estimator. Crossover days use the 200-day precision benchmark.")
code("""rng = np.random.default_rng(SEED); sd = 0.20/SQ
names = ['close_to_close','parkinson','garman_klass','rogers_satchell','yang_zhang']
trials = {k: [] for k in names}
for _ in range(100):
    O,H,L,C = chain_series(rng, 20, sd)
    vv = vols(O,H,L,C)
    for k in names: trials[k].append(vv[k])
stats = estimator_stats(trials, 20.0)
stats['crossover_days'] = crossover_days(stats['relative_efficiency'])
print(stats.round(2))
# Break it: overnight gaps. Total true vol rises to sqrt(20^2 + (0.7*20)^2) = 24.41%.
rng = np.random.default_rng(SEED)
O,H,L,C = chain_series(rng, 1000, sd, gap_sigma=0.7*sd)
print('with overnight gaps, true total vol 24.41%:'); print(vols(O,H,L,C))""")

md("## Section 4 - Efficiency is time\nVolatility steps from 15% to 30%. From the shift onward each estimator uses only new-regime days. The alarm fires at 21.21%, the geometric midpoint. The full run averages 200 paths: Garman-Klass fires after 1.29 days of new data on average, close-to-close after 3.19 days.")
code("""rng = np.random.default_rng(SEED)
O1,H1,L1,C1 = chain_series(rng, 40, 0.15/SQ)
o2,h2,l2,c2 = exact_bar(rng, 0.30/SQ, m=M, n=30)
level = np.log(C1[-1]); O2=np.zeros(30); H2=np.zeros(30); L2=np.zeros(30); C2=np.zeros(30); lv=level
for i in range(30):
    O2[i]=lv; H2[i]=lv+h2[i]; L2[i]=lv+l2[i]; C2[i]=lv+c2[i]; lv=C2[i]
O=np.concatenate([O1,np.exp(O2)]); H=np.concatenate([H1,np.exp(H2)])
L=np.concatenate([L1,np.exp(L2)]); C=np.concatenate([C1,np.exp(C2)])
# Expanding post-shift Parkinson and close-to-close estimates
lo,hi_,li,ci = np.log(O),np.log(H),np.log(L),np.log(C)
pk_day = (hi_-li)**2/(4*np.log(2)); prev = np.concatenate([[lo[0]],ci[:-1]]); cc_day=(ci-prev)**2
def expand_vol(arr, start=40):
    post = arr[start:]; return np.sqrt(np.cumsum(post)/np.arange(1,len(post)+1)*252)*100
series = {'close_to_close': np.concatenate([np.full(40,np.nan), expand_vol(cc_day)]),
          'parkinson': np.concatenate([np.full(40,np.nan), expand_vol(pk_day)])}
rep = detector_report(series, 40, 21.21)
print('single path detector report (days counted from the shift day):', rep)
print('full run (200 paths, data/results.json): GK mean 1.29 days, CC mean 3.19 days')""")

md("## Section 5 - The frontier: what a wick knows\nWicks are about half of the average range. A wick-only estimator still beats close-to-close, but wick balance does not predict the next day under the standard model.")
code("""rng = np.random.default_rng(SEED); sd = 0.20/SQ
o,h,l,c = exact_bar(rng, sd, m=M, n=20000)
O,H,L,C = np.exp(o),np.exp(h),np.exp(l),np.exp(c)
lam = wick_lambda(O,H,L,C)
wick_len = (h-l)-np.abs(c-o)
print('wick share of range %:', round(100*np.mean(wick_len)/np.mean(h-l),1))
print('wick_var vol %:', round(float(np.sqrt(wick_var(O,H,L,C)*252)*100),2), '(true 20%)')
print('lambda mean/std:', round(float(np.mean(lam)),3), round(float(np.std(lam)),3))
Oc,Hc,Lc,Cc = chain_series(np.random.default_rng(SEED), 20000, sd)
print('design_estimator vol % (chained series):', round(float(np.sqrt(design_estimator(Oc,Hc,Lc,Cc)*252)*100),2))
oj,hj,lj,cj = exact_bar_with_jump(np.random.default_rng(SEED), sd, jump_sigma=1.5*sd, jump_prob=0.3, n=5)
print('jump bars (log prices), first 5 closes:', np.round(cj,4))
rets = np.random.default_rng(SEED).normal(0, sd/np.sqrt(M), size=(500,M))
paths = np.concatenate([np.zeros((500,1)), np.cumsum(rets,axis=1)], axis=1)
off = np.concatenate([[0.], np.cumsum(paths[:-1,-1])]); paths = paths + off[:,None]
print(realized_estimates(np.exp(paths[:,0]), np.exp(paths.max(1)), np.exp(paths.min(1)), np.exp(paths[:,-1]), intraday_returns=rets))""")

md("## Section 6 - Build the volatility desk\nThe desk profiles a real asset and recommends one estimator with a reason. Applied here to the saved Yahoo Finance data for the six TSX REITs (755 days each, 30 Oct 2023 to 30 Oct 2026). Diagnostics only, not trading advice.")
code("""files = {'CAR.UN.TO':'CAR_UN_TO.csv','REI.UN.TO':'REI_UN_TO.csv','GRT.UN.TO':'GRT_UN_TO.csv',
 'AP.UN.TO':'AP_UN_TO.csv','CHP.UN.TO':'CHP_UN_TO.csv','SRU.UN.TO':'SRU_UN_TO.csv'}
rows=[]
for sym, fn in files.items():
    df = pd.read_csv(os.path.join('..','data',fn))
    prof = asset_profile(sym, df['Open'].to_numpy(), df['High'].to_numpy(), df['Low'].to_numpy(), df['Close'].to_numpy())
    name, reason = recommend_estimator(prof)
    rows.append({'symbol': sym, 'cc%': round(prof['vols_pct']['close_to_close'],2),
                 'gk%': round(prof['vols_pct']['garman_klass'],2), 'yz%': round(prof['vols_pct']['yang_zhang'],2),
                 'overnight%': round(prof['overnight_share']*100,1), 'recommended': name})
print(pd.DataFrame(rows).to_string(index=False))
res = json.load(open(os.path.join('..','data','results.json')))
print('alarms:', {s: res['reits'][s]['alarm_date'] for s in files})
bq = bar_quantities(*[pd.read_csv(os.path.join('..','data','CAR_UN_TO.csv'))[c].to_numpy() for c in ['Open','High','Low','Close']])
print('CAR.UN.TO bar quantities, first 3 days:'); print(bq.head(3).round(4))""")

md("## Conclusion\nThe high and low carry most of a day's volatility information: Garman-Klass is about 8 times as efficient as close-to-close on clean data and needs 25 days to do what close-to-close needs 200 days to do. The gain is conditional on the data matching the estimator's assumptions, which is why the desk profiles the data first. Full numbers, stress tests and limits are in reports/Candlestick_Volatility_Report.pdf.")
nbf.write(nb, str(ROOT / "notebooks" / "Candlestick_Volatility.ipynb"))
print("notebook written")
