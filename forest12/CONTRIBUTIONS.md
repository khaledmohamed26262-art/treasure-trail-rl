# Treasure Trail 12×12 team contribution log

**Course** AIE322 Advanced Machine Learning, Alamein International University

**Scope** Final 12×12 game and robustness experiment

## Planned responsibilities

| Member | Planned role and final code | Verification and evidence to collect |
|---|---|---|
| Khaled Mohamed | Environment and MDP. Review the map, position, coin mask, HP, and trap rules in `environment.py` (`encode()`, `decode()`, `transition()`). | Trace a legal move onto a trap followed by a blocked move while on that trap. Record both actions, the positions and HP before and after, and the rewards. Link `transition()` and explain why the blocked move causes no second hit. |
| Rawan Mosad | Policy Iteration. Review policy evaluation and improvement in `agents.py` (`policy_iteration()`) and the known model in `environment.py` (`model()`). | Compare one planner state-action outcome with `transition()`. Save that comparison and one convergence row or labeled point. Explain how the same frozen policy is used when `Forest.preview()` substitutes an action under Noisy Dynamics. |
| Zeyad Said | Q-learning. Review the step update and exploration in `agents.py` (`q_learning()`) and greedy evaluation in `probabilities()`. | Collect a real Changed Start decision. Record the condition, seed, episode or labeled replay, state, all four Q-values, and selected action. Explain the selection and the first-index tie rule if it applies. |
| Rodina Mohamed | REINFORCE. Review softmax and sampling in `agents.py` (`softmax()`, `sample()`), and discounted returns and the episode update in `reinforce()`). | Pick one recorded episode and a state in it. Record the matching saved policy's action preferences or probabilities, selected action, and outcome. Explain how episode returns guide the policy update. |
| Basma Ashraf | Robustness evaluation and fair comparison. Review `experiment.py` (`trial()`, `evaluate()`) and `replay.py` (`Demo.new_start()`, `Demo.restart()`). | Recalculate one method-by-condition result from `results/episodes.csv` by aggregating per seed first, then across five seeds. Verify a shared New Start with independent game state. Save the calculation and a screenshot or run log tagged with the condition and seed. |

If the raw records omit an intermediate decision, reproduce it with the matching frozen policy and seeds and label the evidence as a replay. Describe changes made separately from code reviewed or behavior tested. Each member should prepare one example for the discussion.

## Confirmed work and evidence

The team confirmed that all five members completed their assigned verification tasks. The Codex-run checks below provide project verification artifacts. They are not attributed to individual members unless separately confirmed.

| Member | Confirmed work | Evidence reference |
|---|---|---|
| Khaled Mohamed | Verified trap entry and a blocked move while on the trap in the final environment. | **Project verification:** [Trap entry and blocked move](evidence/README.md#trap-entry-and-blocked-move), `verification.json` → `trap_trace`. |
| Rawan Mosad | Checked one Policy Iteration model outcome against the transition rules and verified a convergence record. | **Project verification:** [Policy Iteration transition and convergence](evidence/README.md#policy-iteration-transition-and-convergence), `verification.json` → `planner_transition` and `convergence`. |
| Zeyad Said | Verified a greedy Q-learning decision from a Changed Start replay. | **Project verification:** [Q-learning decision](evidence/README.md#q-learning-decision), `verification.json` → `q_learning_decision`. |
| Rodina Mohamed | Verified a sampled REINFORCE decision and its outcome using the matching frozen policy. | **Project verification:** [REINFORCE sampled decision](evidence/README.md#reinforce-sampled-decision), `verification.json` → `reinforce_decision`. |
| Basma Ashraf | Recalculated one robustness result and verified that New Start shares the initial cell while the runners keep independent state. | **Project verification:** [Bonus result and independent New Start](evidence/README.md#bonus-result-and-independent-new-start), `verification.json` → `bonus_recalculation` and `new_start`. |

The planned responsibilities describe intended roles. The project verification artifacts document reproducible checks and do not establish which member personally ran or authored each check.

## Project verification

The project checks are documented in [the evidence guide](evidence/README.md) and [the reproducible record](evidence/verification.json). They cover the five task areas listed above.
