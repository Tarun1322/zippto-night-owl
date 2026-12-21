-- legacy_pos stamps UTC (trailing Z); app stamps IST. Shift before any night/day bucketing.
CREATE TABLE typed AS SELECT * EXCLUDE (city, created_at),
  rtrim(created_at,'Z')::TIMESTAMP + CASE WHEN created_at LIKE '%Z' THEN INTERVAL 330 MINUTE ELSE INTERVAL 0 MINUTE END AS ts,
  created_at LIKE '%Z' AS was_utc,
  CASE WHEN lower(trim(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
       WHEN lower(trim(city)) IN ('mumbai','bombay') THEN 'Mumbai'
       WHEN lower(trim(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
       WHEN lower(trim(city)) IN ('hyderabad','hyd') THEN 'Hyderabad' END AS city
FROM read_csv('data/raw/orders.csv', types={'created_at':'VARCHAR'});
-- Same order is often logged by both systems, so exact-row matching misses most repeats.
CREATE TABLE dedup AS SELECT * FROM typed
QUALIFY row_number() OVER (PARTITION BY order_id, status ORDER BY source_system)=1;
CREATE TABLE real_rows AS SELECT * FROM dedup WHERE NOT is_test AND customer_id NOT LIKE '%TEST%';
-- Refunds are negative rows with id <order_id>-R: fold them onto the order, never count them.
CREATE TABLE refunds AS SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund FROM real_rows WHERE status='REFUNDED' GROUP BY 1;
CREATE TABLE base AS
SELECT r.*, coalesce(f.refund,0) refund, hour(ts) hr, hour(ts)<4 is_night, ts>=TIMESTAMP '2026-09-28' post,
  date_diff('day',DATE '2026-08-03',ts::DATE)//7+1 AS week, e.experiment_group grp
FROM real_rows r LEFT JOIN refunds f USING(order_id)
LEFT JOIN read_csv('data/raw/experiment_assignment.csv') e USING(customer_id)
WHERE status='DELIVERED';
-- Cost sheet: revenue = 22% x (GMV - discount) + fee. Night store cost is spread over each store-week,
-- which keeps the cost of empty nights in the total.
CREATE TABLE orders AS
SELECT b.*, 0.22*(gmv-discount)+delivery_fee AS net_rev, c.rider_cost_per_order rider_cost, 7.0 packaging,
  CASE WHEN is_night AND post THEN 2300.0*7/count(*) OVER (PARTITION BY store_id, week, is_night) ELSE 0 END AS store_cost,
  0.22*(gmv-discount)+delivery_fee-c.rider_cost_per_order-7.0 AS var_cm
FROM base b JOIN read_csv('data/raw/cost_rider_by_hour.csv') c ON c.hour=b.hr;
