# TODO / next steps

## Immediate experiments (ready to run, no code needed)
- [ ] First HOUSE map win (arena won 09-03; house still unbeaten — stuck-scan fixes
      + occlusion map + step-stall escape are in, untested end-to-end)
- [ ] Run `house_blue` ambiguity mode: does it discover multiplicity and run a
      verify/cross-off checklist? (Watch: twin labels, notes usage, candidate order)
- [ ] Metrics to pull from next reviews: notes/session, continue-usage,
      path_abandoned count, map_seen_pct growth rate, phantom-mirror firings

## Code refinements (backlog, evidence-driven)
- [ ] Path-rejection messages could name the nearest passable gap (rejection churn
      cost ~30s in session 081852). Replay evidence (12-23): in the winning run 7 of
      8 rejections landed on just two coordinates — it re-proposes the *same* illegal
      cut, so feeding the last rejection point into the next think may matter more
      than better wording.
- [ ] arena.html retrofit: still uses pre-action-era API (flat radar, old think
      fields) — port to action library or retire
- [ ] Planner-led vs flat-strategy tournament (old idea, now feasible)
- [ ] Consider seen-map decay/staleness (world is static now, fine — matters if
      objects ever move)

## Bigger arcs
- [ ] Environment randomization at session start (positions/counts) — everything
      is ready for it post-de-hardcoding
- [ ] VLA fine-tune on session logs (frame + scene + telemetry + action records
      are already the right format) — the "habits from training" endgame
- [ ] Real rover port: motion layer ↔ Pi + L298N (action API designed to match);
      parts list in projects/rover-v1/parts.json
- [ ] Publicity: GitHub topics, pin repo, write the first-win post (material in
      NOTABLE_MOMENTS #2)
      - [x] Onboarding done 12-23: QUICKSTART.md, first-run key gate, 5-min explainer
      - [ ] **Topics are still unset** — 14-day traffic shows 0 views / 6 bot-shaped
            clones / no referrers, and no topics is most of why nobody can find it.
            Suggested: `robotics`, `llm`, `vla`, `simulation`, `openai`, `agents`,
            `three-js`, `embodied-ai`
      - [ ] Post the explainer somewhere with an audience (the video is the asset now)
