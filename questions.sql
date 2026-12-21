-- Q1: Delivered orders, all 16 weeks
SELECT count(*) delivered_orders FROM orders;
-- Q2: Net GMV by city since launch
SELECT city, round(sum(gmv-refund),2) net_gmv FROM orders WHERE post GROUP BY 1 ORDER BY 2 DESC;
-- Q3: Night share of orders since launch (%)
SELECT round(100.0*avg(is_night::INT),2) night_share_pct FROM orders WHERE post;
-- Q4: AOV since launch
SELECT if(is_night,'night','day') band, round(avg(gmv),2) aov FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q5: On-time % since launch (rows with no delivery time are left out)
SELECT if(is_night,'night','day') band, round(100.0*avg((delivered_minutes<=promised_minutes)::INT),2) on_time_pct FROM orders WHERE post AND delivered_minutes IS NOT NULL GROUP BY 1 ORDER BY 1 DESC;
-- Q6: Contribution margin per order since launch
SELECT if(is_night,'night','day') band, round(avg(var_cm-store_cost),2) cm_per_order FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q7: Night contribution margin per order by city (first row is worst)
SELECT city, round(avg(var_cm-store_cost),2) night_cm_per_order FROM orders WHERE post AND is_night GROUP BY 1 ORDER BY 2;
-- Q8: Night repeat rate (%)
SELECT round(100.0*avg((n>=2)::INT),2) repeat_pct, count(*) night_customers FROM (SELECT customer_id, count(*) n FROM orders WHERE post AND is_night GROUP BY 1);
-- Q9: Refunded GMV as % of GMV
SELECT if(is_night,'night','day') band, round(100.0*sum(refund)/sum(gmv),2) refund_rate_pct FROM orders WHERE post GROUP BY 1 ORDER BY 1 DESC;
-- Q10: Duplicate rows removed
SELECT (SELECT count(*) FROM typed)-(SELECT count(*) FROM dedup) duplicates_removed;
-- Q11: Raw rows stamped in UTC
SELECT count(*) utc_rows FROM typed WHERE was_utc;
-- Q12: Night orders per assigned user since launch
WITH a AS (SELECT experiment_group grp, count(*) users FROM read_csv('data/raw/experiment_assignment.csv') GROUP BY 1),
n AS (SELECT grp, count(*) night_orders FROM orders WHERE post AND is_night GROUP BY 1),
t AS (SELECT grp, night_orders::DOUBLE/users per_user FROM a JOIN n USING(grp))
SELECT grp, round(per_user,4) night_orders_per_user, round(100*(per_user/(SELECT per_user FROM t WHERE grp='control')-1),2) lift_pct FROM t ORDER BY grp;
