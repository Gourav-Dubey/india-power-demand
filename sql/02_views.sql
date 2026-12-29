-- India Power Demand: analytics views

-- 1) MP daily demand with 7-day moving average
CREATE OR REPLACE VIEW v_mp_daily AS
SELECT d.full_date, f.max_demand_met_mw, f.energy_met_mu, f.energy_shortage_mu,
       round(avg(f.max_demand_met_mw) OVER (
             ORDER BY d.full_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW))
             AS demand_7d_avg_mw
FROM fact_daily_power f
JOIN dim_state s USING (state_key)
JOIN dim_date d USING (date_key)
WHERE s.state_code = 'MP';

-- 2) Monthly peak and energy per state
CREATE OR REPLACE VIEW v_state_monthly AS
SELECT s.state_name, s.region, d.year, d.month_no, d.month_name,
       count(*)                    AS days,
       max(f.max_demand_met_mw)    AS peak_demand_mw,
       round(avg(f.max_demand_met_mw)) AS avg_demand_mw,
       sum(f.energy_met_mu)        AS energy_met_mu,
       sum(f.energy_shortage_mu)   AS energy_shortage_mu
FROM fact_daily_power f
JOIN dim_state s USING (state_key)
JOIN dim_date d USING (date_key)
WHERE s.is_state_ut
GROUP BY s.state_name, s.region, d.year, d.month_no, d.month_name;

-- 3) Shortage ranking over the last 30 days of data
CREATE OR REPLACE VIEW v_shortage_30d AS
SELECT s.state_name, s.region,
       sum(coalesce(f.energy_shortage_mu, 0)) AS shortage_mu,
       round(100 * sum(coalesce(f.energy_shortage_mu, 0))
             / nullif(sum(f.energy_met_mu + coalesce(f.energy_shortage_mu, 0)), 0), 2)
             AS shortage_pct,
       rank() OVER (ORDER BY sum(coalesce(f.energy_shortage_mu, 0)) DESC)
             AS shortage_rank
FROM fact_daily_power f
JOIN dim_state s USING (state_key)
JOIN dim_date d USING (date_key)
WHERE s.is_state_ut
  AND d.full_date > (SELECT max(full_date) FROM dim_date) - 30
GROUP BY s.state_name, s.region;

-- 4) MP's share of Western Region energy and all-India rank, each day
CREATE OR REPLACE VIEW v_mp_vs_others AS
WITH daily AS (
    SELECT d.full_date, s.state_code, f.energy_met_mu,
           rank() OVER (PARTITION BY d.full_date
                        ORDER BY f.energy_met_mu DESC) AS india_rank,
           sum(f.energy_met_mu) OVER (PARTITION BY d.full_date, s.region)
                        AS region_total_mu
    FROM fact_daily_power f
    JOIN dim_state s USING (state_key)
    JOIN dim_date d USING (date_key)
    WHERE s.is_state_ut
)
SELECT full_date, energy_met_mu, india_rank,
       round(100 * energy_met_mu / nullif(region_total_mu, 0), 1) AS wr_share_pct
FROM daily
WHERE state_code = 'MP';

-- 5) Season-wise demand per state
CREATE OR REPLACE VIEW v_season_demand AS
SELECT s.state_name, d.season,
       count(*)                        AS days,
       round(avg(f.max_demand_met_mw)) AS avg_demand_mw,
       max(f.max_demand_met_mw)        AS peak_demand_mw
FROM fact_daily_power f
JOIN dim_state s USING (state_key)
JOIN dim_date d USING (date_key)
WHERE s.is_state_ut
GROUP BY s.state_name, d.season;

-- 6) Pipeline health: latest status of every report date
CREATE OR REPLACE VIEW v_pipeline_health AS
SELECT DISTINCT ON (report_date)
       report_date, status, rows_loaded, message, run_at
FROM etl_run_log
ORDER BY report_date, run_id DESC;