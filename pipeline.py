import json, re, duckdb, numpy as np, pandas as pd
from scipy import stats

db = duckdb.connect()
db.execute(open('sql/clean.sql').read())
q = lambda s: db.sql(s).df()
one = lambda s: db.execute(s).fetchall()[0][0]

# Sanity checks: fail loudly rather than publish a wrong number
assert one("select count(*)-count(distinct order_id) from orders") == 0
assert one("select count(*) from typed where city is null or ts is null") == 0
assert one("select count(*) from refunds anti join base using(order_id)") == 0, "orphan refund"
assert abs(one("select sum(gmv-refund) from orders") - one("select sum(gmv) from real_rows where status in ('DELIVERED','REFUNDED') and (status='REFUNDED' or order_id in (select order_id from base))")) < 1
stores = one("select count(*) from read_csv('data/raw/stores.csv') where night_enabled")
assert abs(one("select sum(store_cost) from orders") - 2300 * stores * 56) < 1, "a store-week has no night orders"

answers = {}
for block in re.split(r'^-- (?=Q\d)', open('sql/questions.sql').read(), flags=re.M)[1:]:
    head, sql = block.split('\n', 1)
    key, title = head.split(': ', 1)
    answers[key] = dict(title=title, sql=sql.strip(), rows=q(sql).to_dict('records'))

n = lambda t: one(f"select count(*) from {t}")
dup, test = n('typed') - n('dedup'), n('dedup') - n('real_rows')
funnel = [('Raw rows', 0, n('typed')), ('Duplicates (key: order_id + status)', dup, n('dedup')),
          ('Test / internal rows', test, n('real_rows'))]
left = n('real_rows')
for s in ['CANCELLED', 'REFUNDED']:
    c = one(f"select count(*) from real_rows where status='{s}'"); left -= c
    funnel.append((f'{s.title()} rows' + (' (netted onto orders)' if s == 'REFUNDED' else ''), c, left))
assert left == n('orders')
facts = dict(funnel=funnel,
    exact_dups=one("select count(*)-(select count(*) from (select distinct * from read_csv('data/raw/orders.csv', types={'created_at':'VARCHAR'}))) from typed"),
    city_variants_fixed=one("select count(*) from read_csv('data/raw/orders.csv') where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')"),
    missing_minutes=one("select count(*) from orders where delivered_minutes is null"),
    store_city_mismatch=one("select count(*) from orders o join read_csv('data/raw/stores.csv') s using(store_id) where o.city<>s.city"),
    night_non_enabled=one("select count(*) from orders o join read_csv('data/raw/stores.csv') s using(store_id) where is_night and post and not night_enabled"),
    night_pre_launch=one("select count(*) from orders where is_night and not post"),
    last_ts=str(one("select max(ts) from orders")))

# ---- experiment: one row per assigned user, zeros included ----
u = q("""select e.customer_id, e.experiment_group grp, c.city, date_diff('day', c.signup_date, date '2026-09-28') tenure,
 count(*) filter (not post) pre_orders, count(*) filter (post and is_night) night_orders,
 count(*) filter (post and not is_night) day_orders,
 avg(gmv) filter (post and is_night) aov,
 coalesce(sum(var_cm) filter (post and is_night),0) night_cm,
 coalesce(sum(var_cm-store_cost) filter (post),0) total_cm
 from read_csv('data/raw/experiment_assignment.csv') e
 join read_csv('data/raw/customers.csv') c using(customer_id)
 left join orders o using(customer_id) group by all""")
u['converted'] = (u.night_orders > 0).astype(float)
t, c = u[u.grp == 'free_delivery'], u[u.grp == 'control']

def compare(name, a, b):
    a, b = a.dropna(), b.dropna()
    diff = a.mean() - b.mean(); se = np.sqrt(a.var()/len(a) + b.var()/len(b))
    return dict(metric=name, free=a.mean(), control=b.mean(), diff=diff, lo=diff-1.96*se, hi=diff+1.96*se,
                p=stats.ttest_ind(a, b, equal_var=False).pvalue)
metrics = [('Night conversion (share of users)', 'converted'), ('Night orders per user', 'night_orders'),
           ('Night AOV per orderer (INR)', 'aov'), ('Night variable margin per user (INR)', 'night_cm'),
           ('Day orders per user', 'day_orders'), ('Total margin per user (INR)', 'total_cm'),
           ('Balance: pre-launch orders', 'pre_orders'), ('Balance: tenure days', 'tenure')]
exp = pd.DataFrame([compare(m, t[k], c[k]) for m, k in metrics])
po = q("select grp, var_cm from orders where post and is_night")
exp.loc[len(exp)] = compare('Night variable margin per order (INR)', po[po.grp == 'free_delivery'].var_cm, po[po.grp == 'control'].var_cm)
facts['srm_p'] = stats.chisquare([len(t), len(c)]).pvalue
facts['city_balance_p'] = stats.chi2_contingency(pd.crosstab(u.city, u.grp))[1]
# difference-in-differences on day orders: per-week rate, post minus pre (both 8 weeks)
pre_day = q("select customer_id, count(*) filter (not post and not is_night) pre_day from orders group by 1")
u = u.merge(pre_day, how='left').fillna({'pre_day': 0})
u['day_delta'] = (u.day_orders - u.pre_day) / 8
u['night_user'] = u.converted == 1
facts['halo'] = u.groupby(['grp', 'night_user'])[['pre_day', 'day_orders', 'day_delta']].mean().reset_index().to_dict('records')
facts['halo_did'] = compare('Day orders/week change, free vs control', u[u.grp == 'free_delivery'].day_delta, u[u.grp == 'control'].day_delta)

weekly = []
for w in range(9, 17):
    x = q(f"select customer_id, count(*) k from orders where is_night and week={w} group by 1").set_index('customer_id').k
    r = compare(f'W{w-8}', t.customer_id.map(x).fillna(0), c.customer_id.map(x).fillna(0))
    r['lift_pct'] = 100*r['diff']/r['control']; weekly.append(r)
weekly = pd.DataFrame(weekly)
fit = stats.linregress(range(1, 9), weekly.lift_pct)
facts['novelty'] = dict(slope=fit.slope, p=fit.pvalue)

# 4-week forecast: straight-line trend on 8 weekly totals, 95% prediction interval
y = q("select week, count(*) n from orders where is_night and post group by 1 order by 1")
x = y.week.values; f = stats.linregress(x, y.n)
s = np.sqrt(((y.n - f.intercept - f.slope*x)**2).sum()/(len(x)-2))
fx = np.arange(17, 21)
half = stats.t.ppf(.975, len(x)-2)*s*np.sqrt(1+1/len(x)+(fx-x.mean())**2/((x-x.mean())**2).sum())
fc = pd.DataFrame(dict(week=fx, forecast=f.intercept+f.slope*fx)); fc['lo'] = fc.forecast-half; fc['hi'] = fc.forecast+half

water = q("""select city, if(is_night,'night','day') band, count(*) orders, avg(gmv) gmv, avg(discount) discount,
 avg(refund) refund, avg(net_rev) net_rev, avg(rider_cost) rider, avg(packaging) packaging, avg(store_cost) store,
 avg(var_cm-store_cost) cm from orders where post group by grouping sets ((city,is_night),(is_night))""").fillna({'city': 'All'})

# Fee restored: control-arm volume scaled to all users; 224 store-nights per city
scen = q("""select city, avg(var_cm) var_cm, count(*)*(42000.0/20902) orders_8w,
 avg(var_cm) - 2300*224/(count(*)*(42000.0/20902)) cm_per_order, avg(var_cm) - 2300*224/(count(*)*(42000.0/20902)) - avg(refund) cm_after_refunds
 from orders where post and is_night and grp='control' group by 1 order by 1""")
scen.to_csv('data/cleaned/fee_scenario.csv', index=False); print(scen)
db.execute("copy (select * from orders) to 'data/cleaned/orders_clean.parquet'")
for name, df in dict(experiment=exp, weekly=weekly, forecast=fc, unit_economics=water).items():
    df.to_csv(f'data/cleaned/{name}.csv', index=False)
json.dump(dict(answers=answers, facts=facts), open('data/cleaned/results.json', 'w'), default=float, indent=1)

for k, v in answers.items(): print(k, v['rows'])
print({k: v for k, v in facts.items()})
for df in (exp, weekly[['metric', 'free', 'control', 'lift_pct', 'lo', 'hi', 'p']], water, fc, y): print(df.round(4).to_string(index=False))
print(q("""select is_night, avg(refund) r, avg(var_cm-store_cost-refund) cm_after_refund, avg(var_cm) var_cm, avg(delivery_fee) fee from orders where post group by 1"""))
print(q("select city, count(*)/56.0/4 per_store_night from orders where is_night and post group by 1"))
