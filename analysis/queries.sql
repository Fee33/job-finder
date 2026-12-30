-- Market analysis queries for Job Finder (PostgreSQL).
-- Each query answers one question on the Market insights page, written as plain SQL
-- so it can be run directly:  psql job_finder -f analysis/queries.sql

-- 1. Pipeline: how many postings were collected, passed the filters, and scored well
SELECT
    COUNT(*)                                                  AS collected,
    COUNT(*) FILTER (WHERE exclude_reason = '')               AS passed_filters,
    ROUND(100.0 * COUNT(*) FILTER (WHERE exclude_reason = '') / NULLIF(COUNT(*), 0), 1) AS pass_rate_pct,
    COUNT(*) FILTER (WHERE exclude_reason = '' AND fit_score >= 60) AS strong_matches,
    COUNT(*) FILTER (WHERE status = 'applied')                AS applied
FROM jobs_jobposting;

-- 2. Why postings get filtered out (all "needs N+ yrs" reasons grouped together)
SELECT
    CASE WHEN exclude_reason LIKE 'needs %' THEN 'needs 3+ years' ELSE exclude_reason END AS reason,
    COUNT(*) AS postings
FROM jobs_jobposting
WHERE exclude_reason <> ''
GROUP BY 1
ORDER BY postings DESC;

-- 3. Share of tech postings that require an existing clearance, by area
WITH tagged AS (
    SELECT
        requires_clearance,
        CASE
            WHEN location ~* '(richmond|glen allen|henrico|chesterfield|midlothian|mechanicsville|short pump)' THEN 'Richmond area'
            WHEN location ~* '(washington|district of columbia|arlington|alexandria|mclean|tysons|reston|herndon|fairfax|falls church|vienna|chantilly|bethesda|silver spring|rockville|crystal|rosslyn|manassas|sterling|ashburn|laurel|annapolis|columbia|hanover|gaithersburg)' THEN 'DC area'
        END AS area
    FROM jobs_jobposting
    WHERE role_type NOT IN ('other', 'non_tech')
)
SELECT
    area,
    COUNT(*)                                         AS postings,
    COUNT(*) FILTER (WHERE requires_clearance)       AS need_clearance,
    ROUND(100.0 * COUNT(*) FILTER (WHERE requires_clearance) / COUNT(*), 1) AS pct
FROM tagged
WHERE area IS NOT NULL
GROUP BY area
ORDER BY area;

-- 4. Posted yearly salary by role: median and middle 50% (non-senior, roles with 5+ postings)
SELECT
    role_type,
    COUNT(*) AS postings,
    ROUND(percentile_cont(0.50) WITHIN GROUP (ORDER BY mid)) AS median_salary,
    ROUND(percentile_cont(0.25) WITHIN GROUP (ORDER BY mid)) AS p25,
    ROUND(percentile_cont(0.75) WITHIN GROUP (ORDER BY mid)) AS p75
FROM (
    SELECT role_type,
           CASE WHEN salary_max >= salary_min THEN (salary_min + salary_max) / 2.0 ELSE salary_min END AS mid
    FROM jobs_jobposting
    WHERE salary_min >= 20000 AND NOT is_senior AND role_type NOT IN ('other', 'non_tech')
) s
GROUP BY role_type
HAVING COUNT(*) >= 5
ORDER BY median_salary DESC;

-- 5. New postings per day over the last 30 days
SELECT posted_at::date AS day, COUNT(*) AS postings
FROM jobs_jobposting
WHERE posted_at >= NOW() - INTERVAL '30 days'
GROUP BY day
ORDER BY day;

-- 6. Source comparison: volume, pass rate and average fit score of what passed
SELECT
    source,
    COUNT(*)                                       AS postings,
    COUNT(*) FILTER (WHERE exclude_reason = '')    AS passed,
    ROUND(100.0 * COUNT(*) FILTER (WHERE exclude_reason = '') / COUNT(*), 1) AS pass_rate_pct,
    ROUND(AVG(fit_score) FILTER (WHERE exclude_reason = ''))               AS avg_score
FROM jobs_jobposting
GROUP BY source
ORDER BY postings DESC;

-- 7. Skill demand: share of non-senior tech postings from JSearch (full descriptions)
--    that mention each skill
WITH sample AS (
    SELECT title || ' ' || description AS text
    FROM jobs_jobposting
    WHERE source = 'jsearch' AND NOT is_senior AND role_type NOT IN ('other', 'non_tech')
),
skills(skill, pattern) AS (
    VALUES ('Python', '\mpython\M'), ('Java', '\mjava\M(?!\s*script)'), ('SQL', '\m(sql|mysql|postgres(ql)?)\M'),
           ('JavaScript', '\mjavascript\M'), ('AWS', '\maws\M'), ('Spring', '\mspring\M'),
           ('Docker', '\mdocker\M'), ('React', '\mreact\M'), ('Power BI', '\mpower ?bi\M'),
           ('Tableau', '\mtableau\M'), ('Git', '\mgit(hub)?\M'), ('Linux', '\mlinux\M')
)
SELECT
    skills.skill,
    COUNT(*) FILTER (WHERE sample.text ~* skills.pattern) AS postings,
    ROUND(100.0 * COUNT(*) FILTER (WHERE sample.text ~* skills.pattern) / NULLIF(COUNT(*), 0), 1) AS pct
FROM skills CROSS JOIN sample
GROUP BY skills.skill
ORDER BY postings DESC;
