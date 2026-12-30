-- Production-shaped guardrail: analytics role may only SELECT analytics views.
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE ROLE analytics_readonly LOGIN PASSWORD 'demo-only-change-me';
GRANT USAGE ON SCHEMA analytics TO analytics_readonly;
-- After creating analytics.v_* views: GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO analytics_readonly;
