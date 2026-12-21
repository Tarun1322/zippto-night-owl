# Zippto Night Owl: technical report

## M1. Cleaning log
| Step | Removed | Left |
|---|---|---|
| Raw rows | 0 | 340249 |
| Duplicates (key: order_id + status) | 3702 | 336547 |
| Test / internal rows | 900 | 335647 |
| Cancelled rows | 8661 | 326986 |
| Refunded rows (netted onto orders) | 10005 | 316981 |

- **Duplicates:** key is `order_id + status`, keeping the app row. Only 1,133 are identical rows. The rest are one order logged by both systems, with a different timezone or city spelling. After conversion, every pair has the same timestamp.
- **Time zones:** `legacy_pos` rows end in Z (UTC): 102,224 raw rows, shifted +5:30 before night is defined.
- **City:** 13 spellings mapped to 4; 102,359 raw rows changed.
- **Refunds:** `<order_id>-R` negative rows, summed onto the original and dated to it. No orphans.
- **Test orders:** `is_test` / test customer IDs removed. **Cancelled:** removed.
- **Checked, nothing to fix:** delivered orders have delivery times of 4 to 27 minutes, none missing; no store/city mismatches; no night orders before launch or at non-night stores. Large baskets (max about ₹4,088) look plausible and stay.

## M2. Unit economics, since launch (₹ per order)
Net revenue = 22% x (GMV - discount) + delivery fee. Less rider (by IST hour), ₹7 packaging and ₹2,300 per night store per night (16 stores x 56 nights, empty nights included).

| city | band | orders | gmv | discount | refund | net_rev | rider | packaging | store | cm |
|---|---|---|---|---|---|---|---|---|---|---|
| Bengaluru | day | 48679 | 574.4223 | 11.7001 | 10.5046 | 138.7989 | 34.8146 | 7.0 | 0.0 | 96.9842 |
| Bengaluru | night | 10070 | 477.3214 | 10.7423 | 13.2875 | 114.3927 | 58.0 | 7.0 | 51.1619 | -1.7692 |
| Gurugram | day | 25770 | 577.4951 | 11.8779 | 10.3543 | 139.4358 | 34.8106 | 7.0 | 0.0 | 97.6252 |
| Gurugram | night | 5239 | 471.3912 | 10.9199 | 12.8772 | 112.6847 | 58.0 | 7.0 | 98.3394 | -50.6547 |
| Hyderabad | day | 25581 | 575.1453 | 11.8005 | 10.1234 | 138.9359 | 34.7993 | 7.0 | 0.0 | 97.1365 |
| Hyderabad | night | 5061 | 478.2116 | 11.0753 | 11.4999 | 114.655 | 58.0 | 7.0 | 101.7981 | -52.1431 |
| Mumbai | day | 44353 | 575.0797 | 11.6248 | 10.5209 | 138.9601 | 34.8174 | 7.0 | 0.0 | 97.1426 |
| Mumbai | night | 8973 | 472.9389 | 10.7704 | 13.3209 | 113.0083 | 58.0 | 7.0 | 57.4167 | -9.4084 |
| All | day | 144383 | 575.3008 | 11.7265 | 10.4152 | 138.9863 | 34.8121 | 7.0 | 0.0 | 97.1743 |
| All | night | 29343 | 475.076 | 10.84 | 12.9161 | 113.7096 | 58.0 | 7.0 | 70.2314 | -21.5218 |

Night is margin-negative overall and in all four cities, though Bengaluru is close to break-even. Hourly margin from 00:00 to 03:00 is flat at about -₹21 to -₹22, because store cost is spread over the store-week.

The `refund` column is not in `cm`: the cost sheet doesn't say how to treat refunds. Charging them in full gives night -₹34.44 and day +₹86.76.

**Fee-restored scenario** (control-arm orders scaled to all 42,000 users). A model, not a test of pulling the fee.

| city | var_cm | orders_8w | cm_per_order | cm_after_refunds |
|---|---|---|---|---|
| Bengaluru | 61.8 | 9506.4 | 7.6 | -6.1 |
| Gurugram | 61.1 | 4792.4 | -46.4 | -60.2 |
| Hyderabad | 63.3 | 4834.6 | -43.3 | -53.2 |
| Mumbai | 61.9 | 8172.1 | -1.1 | -14.6 |

## M3. Answers
Run `sql/clean.sql`, then these queries.

| Q | Answer |
|---|---|
| 1 | 316,981 delivered orders |
| 2 | Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853 |
| 3 | 16.89% |
| 4 | Night ₹475.08; day ₹575.30 |
| 5 | Night 80.31%; day 66.58% |
| 6 | Night -₹21.52; day ₹97.17 |
| 7 | Hyderabad, -₹52.14 |
| 8 | 85.72% of 8,968 night customers |
| 9 | Night 2.72%; day 1.81% |
| 10 | 3,702 |
| 11 | 102,224 |
| 12 | Free 0.7467, control 0.6501, lift 14.85% |

### Q1. Delivered orders, all 16 weeks

| delivered_orders |
|---|
| 316981 |

```sql
SELECT count(*) delivered_orders FROM orders;
```

### Q2. Net GMV by city since launch

| city | net_gmv |
|---|---|
| Bengaluru | 32123771.74 |
| Mumbai | 29164027.49 |
| Gurugram | 17017372.66 |
| Hyderabad | 16815852.52 |

```sql
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
```

### Q3. Night share of orders since launch (%)

| night_share_pct |
|---|
| 16.89 |

```sql
SELECT round(100.0*avg(is_night::INT),2) night_share_pct FROM orders WHERE post;
```

### Q4. AOV since launch

| band | aov |
|---|---|
| night | 475.08 |
| day | 575.3 |

```sql
SELECT if(is_night,'night','day') band, round(avg(gmv),2) aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

### Q5. On-time % since launch (rows with no delivery time are left out)

| band | on_time_pct |
|---|---|
| night | 80.31 |
| day | 66.58 |

```sql
SELECT if(is_night,'night','day') band, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM orders WHERE post AND delivered_minutes IS NOT NULL GROUP BY 1 ORDER BY 1 DESC;
```

### Q6. Contribution margin per order since launch

| band | cm_per_order |
|---|---|
| night | -21.52 |
| day | 97.17 |

```sql
SELECT if(is_night,'night','day') band, round(avg(var_cm-store_cost),2) cm_per_order FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

### Q7. Night contribution margin per order by city (first row is worst)

| city | night_cm_per_order |
|---|---|
| Hyderabad | -52.14 |
| Gurugram | -50.65 |
| Mumbai | -9.41 |
| Bengaluru | -1.77 |

```sql
SELECT city, round(avg(var_cm-store_cost),2) night_cm_per_order FROM orders WHERE post AND is_night GROUP BY 1 ORDER BY 2;
```

### Q8. Night repeat rate (%)

| repeat_pct | night_customers |
|---|---|
| 85.72 | 8968 |

```sql
SELECT round(100.0*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM (SELECT customer_id, count(*) n FROM orders WHERE post AND is_night GROUP BY 1);
```

### Q9. Refunded GMV as % of GMV

| band | refund_rate_pct |
|---|---|
| night | 2.72 |
| day | 1.81 |

```sql
SELECT if(is_night,'night','day') band, round(100.0*sum(refund)/sum(gmv),2) refund_rate_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
```

### Q10. Duplicate rows removed

| duplicates_removed |
|---|
| 3702 |

```sql
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicates_removed;
```

### Q11. Raw rows stamped in UTC

| utc_rows |
|---|
| 102224 |

```sql
SELECT count(*) utc_rows FROM typed WHERE was_utc;
```

### Q12. Night orders per assigned user since launch

| grp | night_orders_per_user | lift_pct |
|---|---|---|
| control | 0.6501 | 0.0 |
| free_delivery | 0.7467 | 14.85 |

```sql
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/raw/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp, count(*) night_orders FROM orders WHERE post AND is_night GROUP BY 1),
t AS (SELECT grp, night_orders::DOUBLE/users per_user FROM a JOIN n USING(grp))
SELECT grp, round(per_user,4) night_orders_per_user, round(100*(per_user/(SELECT per_user FROM t WHERE grp='control')-1),2) lift_pct FROM t ORDER BY grp;
```


## M4. Free delivery experiment
Unit is the assigned user, zero-order users included. Split 21,098 / 20,902 (chi-square, p = 0.34). City is balanced (chi-square, p = 0.49) and so are pre-launch orders. Tenure differs by 3 days on about 255 (p = 0.009): small, but not adjusted for.

| metric | free | control | diff | lo | hi | p |
|---|---|---|---|---|---|---|
| Night conversion (share of users) | 0.2153 | 0.2118 | 0.0035 | -0.0043 | 0.0114 | 0.3773 |
| Night orders per user | 0.7467 | 0.6501 | 0.0966 | 0.067 | 0.1262 | 0.0 |
| Night AOV per orderer (INR) | 473.893 | 474.338 | -0.445 | -6.4473 | 5.5572 | 0.8845 |
| Night variable margin per user (INR) | 27.8211 | 40.2984 | -12.4774 | -14.1554 | -10.7993 | 0.0 |
| Day orders per user | 3.4539 | 3.4213 | 0.0326 | -0.026 | 0.0912 | 0.2752 |
| Total margin per user (INR) | 312.0441 | 326.0594 | -14.0153 | -20.2408 | -7.7897 | 0.0 |
| Balance: pre-launch orders | 3.4076 | 3.4141 | -0.0065 | -0.0648 | 0.0517 | 0.8257 |
| Balance: tenure days | 253.6172 | 256.5688 | -2.9516 | -5.1614 | -0.7419 | 0.0088 |
| Night variable margin per order (INR) | 37.2584 | 61.9853 | -24.7269 | -25.8627 | -23.5911 | 0.0 |

Welch t-tests with normal 95% intervals: unequal variances are allowed and samples are large enough for skewed counts. For the 0/1 conversion metric this is practically a two-proportion z-test. AOV and margin per order are conditional on ordering, so read them as descriptive; order-level tests also ignore repeat orders by the same user. Experiment margins exclude fixed store cost except "total margin per user", which uses allocated cost.

**Read:** the fee waiver did not bring in more night users. Existing ones ordered more, at much lower margin.

**Novelty**
| metric | free | control | lift_pct | p |
|---|---|---|---|---|
| W1 | 0.1084 | 0.0794 | 36.5735 | 0.0 |
| W2 | 0.1003 | 0.0789 | 27.1882 | 0.0 |
| W3 | 0.0954 | 0.0851 | 12.0466 | 0.0023 |
| W4 | 0.0904 | 0.079 | 14.4234 | 0.0004 |
| W5 | 0.0883 | 0.0801 | 10.1906 | 0.0112 |
| W6 | 0.0917 | 0.0815 | 12.5093 | 0.0017 |
| W7 | 0.088 | 0.0819 | 7.4668 | 0.062 |
| W8 | 0.0842 | 0.0843 | -0.0289 | 0.994 |

A straight line through weekly lift falls 4.3 points a week (p = 0.002). Week 8 alone has a wide interval, so "zero" means "too small to see".

**Limits**
- Arms share riders and stores, so free users could affect control delivery times.
- Control users may know others got free delivery.
- 8 weeks, including festive season, may not represent a normal quarter.
- Several metrics were tested with no multiple-testing correction.

**Halo / cannibalisation:** day orders per week, post minus pre, differ by +0.005 per user between arms (p = 0.13). No clear effect. Comparing night users with others is self-selected, so I don't treat it as causal.

**4-week forecast** (night orders per week; straight line on 8 points, rough)
| week | forecast | lo | hi |
|---|---|---|---|
| 17 | 3436.0 | 3162.0 | 3710.0 |
| 18 | 3384.0 | 3091.0 | 3678.0 |
| 19 | 3332.0 | 3017.0 | 3648.0 |
| 20 | 3281.0 | 2942.0 | 3620.0 |

## M7. How AI was used and checked
AI wrote the first draft of the SQL, pipeline, dashboard and text.

Checks run: the pipeline asserts unique order IDs, no unmapped city or time, no orphan refunds, net GMV reconciliation and a fixed store cost of 2,300 x 16 x 56. The funnel adds up from 340,249 to 316,981 rows. UTC conversion was tested by confirming that cross-system duplicates land on the same IST time.

Where a naive approach fails: removing only identical rows drops 1,133 duplicates, not 3,702. The rest would inflate orders and GMV. Classifying night before converting UTC would put 15,484 delivered orders in the wrong band.

Empty store-nights: an average over order rows would miss their cost. This data has none (all 896 store-nights had a delivered order), and the pipeline still checks that the full cost is charged.
