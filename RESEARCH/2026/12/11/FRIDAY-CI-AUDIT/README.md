# 2026-12-11 Friday CI audit — partial fresh reproduction

Pinned main: 672629dd05df7e888398d11adf1f5c24b1cead68. CI: historical run 45726358200 (2026-11-26), execution SHA 52b4791a95eb81060abd41780bf456dbddc47352; no newer run returned by repository Actions API. Configuration unchanged; no schedule; Python research omitted; 27 duplicate Node executions. 51 distinct Node tests and 12 separate engine checks passed in historical CI.

Fresh locally byte-verified source: engine 12/12; core24 24/24; prior synthetic core4 4/4. P02 baseline 10/16, archived candidate 16/16. RTI baseline 14/21, archived candidate 21/21. Both RTI variants accept self-declared receipt as RESOLVED_LOCAL in characterization probe (not a passing security test). Main source still uses baseline; candidate publication does not mean promotion.

Files from previous public synthetic package were reused as source only after matching Git blob identities; no previous test logs counted as current execution. No whole repository clone (DNS), no independent human validation, no new patch, no GitHub writes. The exact selected CI config files are hash-matched. Raw historical CI logs were read but not exported. Run verify-run.py for local subset; this regenerates a subset manifest, so preserve this audit manifest first.

AX-01~10 retained, score and total_score null, CIVIC-TRACE 0.4.5 retained, 0.4.6 on hold; no approval, default-path activation or deployment. 12/18 review target only.
