# Zippto Night Owl: technical report

## M1. Cleaning log
{{FUNNEL}}

- **Duplicates:** key is `order_id + status`, keeping the app row. Only 1,133 are identical rows. The rest are one order logged by both systems, with a different timezone or city spelling. After conversion, every pair has the same timestamp.
- **Time zones:** `legacy_pos` rows end in Z (UTC): 102,224 raw rows, shifted +5:30 before night is defined.
- **City:** 13 spellings mapped to 4; 102,359 raw rows changed.
- **Refunds:** `<order_id>-R` negative rows, summed onto the original and dated to it. No orphans.
- **Test orders:** `is_test` / test customer IDs removed. **Cancelled:** removed.
- **Checked, nothing to fix:** delivered orders have delivery times of 4 to 27 minutes, none missing; no store/city mismatches; no night orders before launch or at non-night stores. Large baskets (max about ₹4,088) look plausible and stay.

## M2. Unit economics, since launch (₹ per order)
Net revenue = 22% x (GMV - discount) + delivery fee. Less rider (by IST hour), ₹7 packaging and ₹2,300 per night store per night (16 stores x 56 nights, empty nights included).

{{ECON}}

Night is margin-negative overall and in all four cities, though Bengaluru is close to break-even. Hourly margin from 00:00 to 03:00 is flat at about -₹21 to -₹22, because store cost is spread over the store-week.

The `refund` column is not in `cm`: the cost sheet doesn't say how to treat refunds. Charging them in full gives night -₹34.44 and day +₹86.76.

**Fee-restored scenario** (control-arm orders scaled to all 42,000 users). A model, not a test of pulling the fee.

{{SCEN}}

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
{{ANSWERS}}

## M4. Free delivery experiment
Unit is the assigned user, zero-order users included. Split 21,098 / 20,902 (chi-square, p = 0.34). City is balanced (chi-square, p = 0.49) and so are pre-launch orders. Tenure differs by 3 days on about 255 (p = 0.009): small, but not adjusted for.

{{EXP}}

Welch t-tests with normal 95% intervals: unequal variances are allowed and samples are large enough for skewed counts. For the 0/1 conversion metric this is practically a two-proportion z-test. AOV and margin per order are conditional on ordering, so read them as descriptive; order-level tests also ignore repeat orders by the same user. Experiment margins exclude fixed store cost except "total margin per user", which uses allocated cost.

**Read:** the fee waiver did not bring in more night users. Existing ones ordered more, at much lower margin.

**Novelty**
{{WEEKLY}}

A straight line through weekly lift falls 4.3 points a week (p = 0.002). Week 8 alone has a wide interval, so "zero" means "too small to see".

**Limits**
- Arms share riders and stores, so free users could affect control delivery times.
- Control users may know others got free delivery.
- 8 weeks, including festive season, may not represent a normal quarter.
- Several metrics were tested with no multiple-testing correction.

**Halo / cannibalisation:** day orders per week, post minus pre, differ by +0.005 per user between arms (p = 0.13). No clear effect. Comparing night users with others is self-selected, so I don't treat it as causal.

**4-week forecast** (night orders per week; straight line on 8 points, rough)
{{FC}}

## M7. How AI was used and checked
AI wrote the first draft of the SQL, pipeline, dashboard and text.

Checks run: the pipeline asserts unique order IDs, no unmapped city or time, no orphan refunds, net GMV reconciliation and a fixed store cost of 2,300 x 16 x 56. The funnel adds up from 340,249 to 316,981 rows. UTC conversion was tested by confirming that cross-system duplicates land on the same IST time.

Where a naive approach fails: removing only identical rows drops 1,133 duplicates, not 3,702. The rest would inflate orders and GMV. Classifying night before converting UTC would put 15,484 delivered orders in the wrong band.

Empty store-nights: an average over order rows would miss their cost. This data has none (all 896 store-nights had a delivered order), and the pipeline still checks that the full cost is charged.
