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

| Member | Actual work | Evidence | Planned reviewer | Status |
|---|---|---|---|---|
| Khaled Mohamed | Pending member confirmation | Pending | Basma Ashraf | Pending |
| Rawan Mosad | Pending member confirmation | Pending | Khaled Mohamed | Pending |
| Zeyad Said | Pending member confirmation | Pending | Rawan Mosad | Pending |
| Rodina Mohamed | Pending member confirmation | Pending | Zeyad Said | Pending |
| Basma Ashraf | Pending member confirmation | Pending | Rodina Mohamed | Pending |

Before submission, each member should confirm what they personally did and attach evidence. The planned reviewer should check that evidence and record the review when complete.
