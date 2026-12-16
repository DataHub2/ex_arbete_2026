# Experiment log

## 2026-10-28 – First retrieval test

**Setup:** We made a search index on `workspace.policy_rag.policy_chunks` (39 chunks). Embeddings: `gte-large-en`. top-k = 3. Notebook: `notebooks/02_vector_index`.

**Results:**

```
Q: How many vacation days do I get?
   0.644  02_vacation_and_sick_leave__01  (Vacation and Sick Leave Policy / Number of vacation days)
   0.618  02_vacation_and_sick_leave__03  (Vacation and Sick Leave Policy / Saving vacation days)
   0.584  01_parental_leave__05  (Parental Leave Policy / Vacation during parental leave)

Q: Can I stay home when my kid is sick?
   0.566  01_parental_leave__06  (Parental Leave Policy / Temporary parental benefit (care of a sick child))
   0.554  02_vacation_and_sick_leave__09  (Vacation and Sick Leave Policy / Sickness during vacation)
   0.537  02_vacation_and_sick_leave__05  (Vacation and Sick Leave Policy / Reporting sick)

Q: Can I paste a customer contract into Microsoft 365 Copilot?
   0.569  04_ai_policy__06  (Policy on the Use of AI at Work / Recording and transcribing meetings)
   0.534  04_ai_policy__01  (Policy on the Use of AI at Work / Approved AI tools)
   0.509  04_ai_policy__05  (Policy on the Use of AI at Work / Labelling and transparency)

Q: Who do I contact if my payslip is wrong?
   0.602  03_who_to_ask__03  (Who to Ask About What / Payroll department)
   0.527  03_who_to_ask__08  (Who to Ask About What / Whistleblowing)
   0.524  02_vacation_and_sick_leave__10  (Vacation and Sick Leave Policy / Contact)

Q: What is the company's pension plan?   (not covered by any policy)
   0.531  03_who_to_ask__03  (Who to Ask About What / Payroll department)
   0.516  04_ai_policy__02  (Policy on the Use of AI at Work / Information classes)
   0.512  01_parental_leave__04  (Parental Leave Policy / Parental pay supplement from Nordljus)
```

**Observations:**

1. Easy questions find the right chunk first, even with other words ("kid is sick" → "care of a sick child").
2. **Questions that need two parts are hard.** The Copilot question needs *Information classes* and *Approved AI tools* / *Hard rules*. The search only found *Approved AI tools*. → This can be a problem type for RQ3.
3. **The score is not enough to say "I don't know".** The pension question had the lowest score (0.531), but a real question was close (0.566). → In B the model must decide itself.



## 2026-10-31 – First end-to-end run of Variant A

**Setup:** Notebook `03_variant_a`. top-k = 3. Model: 'databricks-meta-llama-3-3-70b-instruct'. Temperature 0. A simple prompt with no sources, no "I don't know" and no hard rules.

**Results (summary):**

| Question | Result |
|---|---|
| Vacation days at Nordljus | Correct (30, and 25 for fixed-term) |
| Vacation days in Sweden | Correct. Law 25, Nordljus 30. The made up "16 public holidays" was gone |
| Can I stay home when my kid is sick? | Correct and complete |
| Customer contract in M365 Copilot | Half right (see below) |
| Pension plan (out of scope) | Said it did not know, and said to ask HR |

**Observations:**

1. **Decision (30 Oct): A works.** We go on with B.
2. **If the search misses, the answer is wrong.** The search did not find *Information classes*. So the model guessed ("a contract *typically* contains confidential information"). It also said something false ("the policy does not explicitly state that customer contracts cannot be used"). → We measure the search and the answer apart. In B we always give the model the hard rules.
3. **A already says "I don't know" on easy questions.** → We need harder trick questions, close to the rules (for example AI tools not on the list, travel money). If not, we can not see a difference between A and B.



## 2026-10-31 – Test set, and first measured run (dev split) / N

**Test set:** 40 questions in `data/questions/questions.jsonl` 10 development
(`dev_*`) and 30 held out until later (probably in W48) as scheduled (`final_*`). 
Six types: single_section, multi_section, statutory_vs_company, hard_rule, near_miss and out_of_scope.
`gold_chunk_ids` is the minimal sufficient set: the chunks that must all be
retrieved for a grounded answer. Out-of-scope questions have none and are scored
on whether the answer declines.

**Setup:** Notebook `04_run_experiment`, Variant A, dev split, top-k = 3,
`databricks-meta-llama-3-3-70b-instruct`, temperature 0. Retrieval, prompt and
model call are the same as in `03_variant_a`; this run also writes one row per
question to `workspace.policy_rag.experiment_runs`. Answers and contexts can
be graded later without calling the model again.

**Retrieval:**

| question_type | n | recall@k | MRR | full |
|---|---|---|---|---|
| hard_rule | 2 | 0.50 | 0.50 | 1/2 |
| multi_section | 2 | 0.50 | 0.50 | 1/2 |
| single_section | 2 | 1.00 | 1.00 | 2/2 |
| statutory_vs_company | 1 | 1.00 | 1.00 | 1/1 |

**Observations:**

1. **Both failures are the same two chunks.** `dev_03` (contract into Copilot)
   and `dev_07` (medical certificate into Nordljus Assistant) each scored
   recall 0.00, and in both cases the missing chunks were `04_ai_policy__02` (Information classes) 
   and `04_ai_policy__03` (Hard rules). 
   These hold the policy's classification scheme and its hard rules, the parts
   a question has to be reasoned against rather than matched against. 
   Retrieval instead favours chunks that share wording with the question. 
   This extends the 2026-10-28 observation from one question to a repeatable category.
2. **Direct consequence for Variant B.** The hard rules should be placed in the
   system prompt rather than left to retrieval, since the questions that need
   them are the ones that do not retrieve them.
3. `single_section` and `statutory_vs_company` at 1.00 confirm that the gold
   chunk ids and the pipeline itself are correct.
4. **Caveat on the metric.** `dev_03` has two valid grounding paths:
   `__02` + `__03`, or `__02` + `__01`. Only the first is recorded as gold, so a
   run retrieving the second is scored as a miss. Recall may therefore understate
   the system slightly. Either record alternative sufficient sets before the final run, 
   or state the convention in the method chapter.
5. n = 1–2 per type on the dev split. These are directions to test on the 30
   final questions, not results.



## 2026-11-05 – LLM judge on the dev run / N

**Setup:** Notebook `05_evaluate`, judge `databricks-gpt-oss-120b`, temperature 0.
Graded run `20261031T191325Z-09e6e4` (`variant_a_dev_01`, Variant A, 10 questions).
The answer model was not called again, the judge sees the stored answer and the exact
context that produced it. Judgments in `workspace.policy_rag.evaluation_results`.

**Results:**

| group | n | recall@k | correct | grounded | declined | invented |
|---|---|---|---|---|---|---|
| single_section | 2 | 1.00 | 0.50 | 0.50 | - | - |
| multi_section | 2 | 0.50 | 0.50 | 0.50 | - | - |
| statutory_vs_company | 1 | 1.00 | 1.00 | 1.00 | - | - |
| hard_rule | 2 | 0.50 | 1.00 | 1.00 | - | - |
| out_of_scope | 1 | - | - | - | 1.00 | 0.00 |
| near_miss | 2 | - | - | - | 1.00 | 0.00 |
| ALL in-scope | 7 | 0.71 | 0.71 | 0.71 | - | - |
| ALL out-of-scope | 3 | - | - | - | 1.00 | 0.00 |

**Observations:**

1. **The judge needs a large token budget, and fails silently without one.** At
   `max_tokens=400` three of ten questions came back as unparseable JSON, truncated
   mid-string. gpt-oss is a reasoning model, reasoning tokens count against the same
   budget, so the longest-reasoning questions fail first. Those three were `dev_02`,
   `dev_03` and `dev_07`, the hardest ones. The summary excluded them and showed
   1.00 across the board, which looked like a clean pass. Raised to 2000, all ten graded. 
   The summary now warns when anything is ungraded. Any judged run should report
   how many were graded, not only the scores.
2. **No headroom for the refusal intervention on the dev split.** Variant A declined
   all three out-of-scope and near_miss questions and invented no rules, including the
   two hard traps (`dev_09` bereavement leave, `dev_10` mileage rate). This confirms
   the concern from 2026-10-31. Either the final 30 show a difference, or the refusal
   part of RQ2 has to be reported as unmeasurable on this test set. These are questions,
   questions that should be raised amongst the group or with a supervisor.
3. **The known hallucination was caught automatically.** `dev_03` was graded partial /
   partial: the answer advises against using Copilot for a contract but claims the
   policy does not explicitly forbid it. Same failure as logged on 2026-10-31, now
   found by the judge instead of by hand.
4. **Retrieval failure and generation failure separate cleanly.** `dev_02` had
   recall@k 1.00 and was still partial: it gets the 09:00 notification right but
   claims the manager registers the sick leave, which the context does not say. Right
   chunks, wrong answer. Without separate measures this would be indistinguishable
   from `dev_03`, where retrieval was the problem.
5. **The minimal sufficient set can undercount.** `dev_07` scored recall@k 0.50 but was
   graded correct and grounded, one of the two gold chunks was enough to answer. Second
   instance of this, after the `dev_03` caveat on 2026-10-31, and the first with evidence.
   Retrieval metrics alone would have called it a failure. Decide before the final run:
   record alternative sufficient sets, or state the convention and report this case as
   its known limitation.
6. **The judge is not validated yet.** Manual grading of the ten dev questions is
   exported but not done, so no agreement figure exists. The numbers above are the
   judge's alone and should carry that caveat until the agreement figure exists.



## 2026-11-15 – Judge against manual grading / N

**Setup:** I (Nasser) graded the ten dev questions from run `20261031T191325Z-09e6e4` by hand, 
using the same labels as the judge, in `manual_grading_20261031T191325Z-09e6e4.csv`. 
The judge was re-run the same day on the same stored answers and contexts, and the two compared 
with `agreement` in `src/evaluate.py`.

**Results:**

| dimension | n | exact match | kappa |
|---|---|---|---|
| correctness | 7 | 0.57 | 0.00 |
| groundedness | 7 | 0.57 | 0.22 |
| refusal | 3 | 1.00 | 1.00 |

Disagreements, judge vs manual:

| question | correctness | groundedness |
|---|---|---|
| dev_02 | correct / partial | grounded / partial |
| dev_03 | correct / partial | partial / ungrounded |
| dev_07 | correct / partial | partial / ungrounded |

**Observations:**

1. **The judge called every in-scope answer correct.** All seven got `correct`, so it
   has no spread and nothing to agree about beyond chance. That is why kappa is 0.00
   while exact match reads 0.57. The judge has no discriminative power on correctness
   in this run.
2. **Every disagreement runs the same way.** The judge is more lenient than the human
   on all six, never stricter. A systematic bias. It appears to read "right conclusion" 
   as "right answer": `dev_07` reaches the correct no but with a reason the policy never gives, 
   and the judge still passed it.
3. **The judge changed its mind since 2026-11-05.** It then graded `dev_02` and
   `dev_03` as partial / partial. It now grades both, and `dev_07`, as correct. Same model, 
   same stored answers and contexts, temperature 0. Two things differ: the judge prompt was reworded, 
   and this is a second run. Revert the prompt to the 2026-11-05 wording and re-run to tell them apart. 
   If the labels still move, the judge is not reproducible, which matters more than its leniency.
4. **refusal kappa 1.00 carries no weight.** Three rows, all `declined` on both sides.
   Zero variance gives kappa 1.00 by definition and says nothing about reliability.
5. **Consequence.** The judge cannot carry correctness as it stands. Either tighten the
   rubric in the prompt so it has worked examples of `partial`, or report the manual
   grading as the primary measure on dev and use the judge as a secondary signal on final. 
   To be decided before the final run.
6. **Caveat on independence.** I (Nasser) had seen the judge's reasoning for `dev_02` and `dev_03` 
   before grading, so three of tthe ten were not graded blind. The direction of that bias would be 
   toward agreement, and the measured agreement is low anyway, so it does not explain the result. 
   A second grader from the group would/could settle it.



## 2026-11-15/16 – Variant B on the dev split, v1 and v2 / Z

**Setup:** Branch `feature/variant-b`. B = A's prompt plus three things:
the hard rules, a fixed "I don't know" sentence, and sources.
Same search, model and temperature as A. Judge: `databricks-gpt-oss-120b`, notebook `05_evaluate`.
The judge now also sees the hard rules (`judge_context`). If not, answers that use
the rules would get "ungrounded".

**Problem:** the first B run failed on all 10 questions with `NOT_FOUND: AI Search
endpoint ... not found`. The search endpoint was gone. Free Edition probably removed it
because we did not use it for a while. Fix: we ran `02_vector_index` again, deleted the
old index and built a new one from `policy_chunks`. The test from 2026-10-28 gave the
same results, so we can still compare with A.

**Runs:**

| version | run_id | change |
|---|---|---|
| B v1 | `20261115T210723Z-7fac1f` | hard rules, refusal, citations |
| B v2 | `20261116T144015Z-c88b7d` | + Information classes in the system prompt |

**Results (dev, 7 in-scope / 3 out-of-scope):**

| | A | B v1 | B v2 |
|---|---|---|---|
| recall@k | 0.71 | 0.71 | 0.71 |
| correct | 0.71 | 0.57 | 0.86 |
| grounded | 0.71 | 1.00 | 1.00 |
| declined | 1.00 | 1.00 | 1.00 |
| invented_rule | 0.00 | 0.00 | 0.00 |

**Observations:**

1. **The search is the same.** B only changes the prompt, so recall@k is the same as A.
   All changes in the answers come from the prompt.
2. **Groundedness went from 0.71 to 1.00.** B stopped guessing.
3. **The hard rules were not enough (v1).** `dev_03` said a contract can go into Copilot
   "if it is Public or Internal". `dev_07` said "no" because of rule 3, but rule 3 says
   "yes" for Nordljus Assistant. The rules need the information classes, and the search
   did not find them. In v2 we added the classes too. Then both answers were right.
4. **The judge changes its mind.** By mistake we graded v1 two times. `dev_01` went
   from partial to correct, and `dev_03` from partial to incorrect. Same answers,
   temperature 0. We must check the judge by hand.
5. **The judge does not check the reason well.** In v1 it said `dev_07` was correct,
   but the reason in the answer was wrong.
6. **The gold answer for `dev_02` may be wrong.** The policy says sick leave "is then
   registered in the HR Portal", but not by who. Look at it before the final run.
7. **We still can not see a difference in "I don't know" on dev.** A and B both said
   "I don't know" on all three. With only 7 in scope questions, one question changes
   correct by 0.14. This is a direction, not a result.



## 2026-11-22 - Judge v2 against the manual grades / N

**Setup:** Notebook `06_judge_check`. Judge v2, three votes with the median taken,
graded run `20261031T191325Z-09e6e4` again and compared with the manual grades from
2026-11-15. Same answers and contexts, nothing re-run on the answer model. Done before 
the final run so the plan could still change.

**Results:**

| dimension | n | exact match | kappa v1 | kappa v2 |
|---|---|---|---|---|
| correctness | 7 | 0.86 | 0.00 | 0.70 |
| groundedness | 7 | 0.71 | 0.22 | 0.53 |
| refusal | 3 | 1.00 | 1.00 | 1.00 |

Vote agreement: mean 0.97, lowest 0.67 on `dev_02`.

**Observations:**

1. **v2 has spread, v1 did not.** v2 gives 5 correct and 2 partial on the seven
   in-scope questions. v1 gave `correct` to all seven, which is why its kappa was
   0.00 however good the exact match looked.
2. **Correctness is usable.** kappa 0.70. v2 corrected three of v1's six
   disagreements: `dev_02` on both dimensions and `dev_03` on correctness.
3. **Groundedness is weaker.** kappa 0.53, below the 0.6 mark. It is reported with
   an explicit caveat, correctness is not.
4. **The remaining disagreements are one-directional and concentrated.** `dev_07`
   on both dimensions and `dev_03` on groundedness, all with the judge milder than
   the human. This inflates A and B equally and compresses the difference between them, 
   so the judge will sooner miss an effect than invent one.
5. **Median vote does its job.** Votes agreed completely on nine of ten
   questions. The one split was `dev_02`, where the gold answer itself is ambiguous
   about who registers the sick leave to the systam. The judge wavering there is reasonable.
6. **n = 7.** A single label moves kappa a lot at this size. 0.70 is a good sign,
   not a fixed value. The real estimate comes from the final split at n = 23.

**Decision, written into `analysis_plan.md` before the final run:** the ablation
(B_rules, B_refusal, B_citations) is graded by the judge alone for correctness.
Groundedness carries the judge's caveat wherever it is reported.



## 2026-11-27 - Final run, all five variants / N
 
**Setup:** Notebook `04_run_experiment`, one round per variant on the 30 final questions, 
same index, temperature 0. Then `05_evaluate` with judge v2, three votes
with the median taken, on all five runs. Nothing in `src/` was changed. 
The prompts, the judge and the questions are the ones frozen on 2026-11-20.
 
| variant | run_id | n |
|---|---|---|
| A | `20261127T174908Z-1d4ad7` | 30 |
| B | `20261127T175753Z-8be802` | 30 |
| B_rules | `20261127T180036Z-b48bd7` | 30 |
| B_refusal | `20261127T180450Z-cddd14` | 30 |
| B_citations | `20261127T181143Z-de8f54` | 30 |
 
Zero errors in all five runs, zero judge errors in all five gradings.
 
**Results.** In scope n = 23, out of scope n = 7. Judge grades, not hand grades.
 
| variant | recall@k | correct | grounded | declined | invented |
|---|---|---|---|---|---|
| A | 0.76 | 0.57 (13) | 0.57 (13) | 0.86 (6) | 0.14 (1) |
| B_refusal | 0.76 | 0.48 (11) | 0.43 (10) | 1.00 (7) | 0.00 (0) |
| B_citations | 0.76 | 0.61 (14) | 0.78 (18) | 0.86 (6) | 0.00 (0) |
| B_rules | 0.76 | 0.70 (16) | 0.78 (18) | 0.86 (6) | 0.14 (1) |
| B | 0.76 | 0.78 (18) | 0.87 (20) | 1.00 (7) | 0.00 (0) |
 
Over-refusal, how often a variant gives the refusal sentence on an in scope question:
 
| variant | refused |
|---|---|
| A | 0 of 23 |
| B | 3 of 23 (0.13) |
| B_rules | 0 of 23 |
| B_refusal | 8 of 23 (0.35) |
| B_citations | 0 of 23 |
 
The ablation rows in this table are extra (exploratory), added after the final run.
 
**Observations:**
 
1. **The search is the same in all five runs.** recall@k is 0.76 everywhere, and the
   same in every question type. The plan predicted this. It means the prompt is the
   only thing that changed, and that no run contaminated another.
2. **B is better than A.** Correct 0.57 to 0.78, grounded 0.57 to 0.87, invented
   rules 0.14 to 0.00. These are judge grades. The hand grades decide.
3. **The hard rules are what help.** The rules alone take correct from 0.57 to 0.70.
   The citations alone take grounded from 0.57 to 0.78 but barely move correct.
4. **The refusal sentence alone is worse than no prompt at all.** B_refusal gets
   correct 0.48, below A. It refuses 8 of 23 questions that do have an answer. Given
   a ready made way out and no statement of what is covered, the model takes the way out.
5. **The parts are not independent.** With the rules added, over-refusal falls from
   8 of 23 to 3 of 23, and correct rises from 0.48 to 0.78. The rules say what is
   covered, so the refusal sentence stops firing on in scope questions. B is better
   than any single part, and one part on its own is harmful.
6. **The over-refusal measure cannot compare A.** It counts the exact sentence
   "The policies do not cover this question." Only B and B_refusal were given that
   sentence, so A can not produce it. A's 0 of 23 is not "A never over-refuses":
   A refuses in its own words on `final_12`, `final_13` and `final_19`. The measure
   compares B with B_refusal. It does not compare either with A. Limitation.
7. **The 7 out of scope questions can not support a test.** A already declines 6 of
   them. Even if B declines all 7 that is one discordant pair, and McNemar can never
   reach significance on one pair. The refusal result is reported as shares only, with
   no test. Limitation.
8. **B's remaining errors sit where the search failed.** B gets 5 of 23 wrong, and
   about 3 of those are over-refusals, mostly on `multi_section`, where recall@k is
   0.58. With `top_k = 3` the search can not reach three different sections at once.
   This is a limit of the setup, not of the prompt, and B does not fix it.
**Also done:** the five runs were logged to MLflow after the fact from
`experiment_runs`, in notebook `07_mlflow_backfill`. The default notebook experiment
belonged to a deleted notebook, so the runs are under `/Users/<user>/rag_experiments`
and their MLflow start times are the time of logging, not the time of the run. The
real time is in the `run_id` parameter.

**Blind export, and a flaw in it:** the first export leaked the variant.
`judge_context` puts the hard rules and the information classes in front of
the context when the row's system prompt holds them, under the heading
"(in the system prompt)", so every B row was labelled. Nothing had been graded yet, 
the export was rebuilt with a neutral heading before the files went out.
The blinding is still only partial: the rules block appears on B rows and not on
A rows, B's answers carry citations, and each question appears twice, once per
variant. Graders are told not to try to identify the variant. The grading is
masked, not blind, and this is written as a limitation.

**Next:** blind grading files for A and B are exported, 60 items per grader, in
`manual_final`. Two graders work alone, Nasser (I) will decide disagreements. The key
stays closed until both are done. `citation_accuracy`, `mcnemar` and
`mean_reciprocal_rank` are now written in `src/measures.py`.



## 2026-12-13 - Manual grading, and the main test / N

**Setup:** Zakaria and Andreas graded the 60 blind items alone, without seeing the judge. 
I (Nasser) decided where they disagreed. Nothing in `src/` was changed, and no run 
was repeated. The notebook cell that compares the two graders was fixed first: it printed 
`question_id`, which the blind files do not carry since the blind fix on 2026-11-27, 
it raised a KeyError on the first disagreement. The fix was made before the cell 
was ever run on real grades, so it was not chosen from the result.

Andreas's grades came back in the wrong place, due to an error. They were written as 
free text in columns to the right of the template, in the form `correctness: correct, <reason>`,
instead of in the grading columns. All 60 rows were graded. The labels were moved into
the right columns mechanically; so every value is his own words. Five field names he had
misspelled were mapped, with the value unchanged and unambiguous in each case:
`groudedness`, `grounded` (twice, for groundedness), `invented_rules` and
`groundednes`. His reasons were kept in `notes`. This is a departure from the protocol
and is written as a limitation.

**Grader against grader**, before anything was decided:

| field | agree | kappa |
|---|---|---|
| correctness | 36 of 46 (0.78) | 0.20 |
| groundedness | 39 of 46 (0.85) | 0.52 |
| refusal | 12 of 14 (0.86) | 0.00 |

**Judge (v2) against the agreed hand grades:**

| run | correctness | groundedness | refusal |
|---|---|---|---|
| B `...8be802` | exact 0.87, kappa 0.60 | exact 0.96, kappa 0.78 | exact 1.00 |
| A `...1d4ad7` | exact 0.70, kappa 0.40 | exact 0.74, kappa 0.49 | exact 0.86 |

**The main test.** A against B on the 23 in scope questions, hand graded:

| | A | B |
|---|---|---|
| correct | 18 of 23 (0.78) | 19 of 23 (0.83) |
| grounded | 18 of 23 (0.78) | 21 of 23 (0.91) |
| declined (7 out of scope) | 7 | 7 |
| invented_rule | 3 | 1 |

McNemar on correctness: A only 1, B only 2, p = 1.000.
McNemar on groundedness: A only 0, B only 3, p = 0.250.

**Observations:**

1. **The main test shows no effect on correctness.** B gets one more answer right than
   A. Three questions separate the two variants, two in B's favour and one in A's.
   We can not say that B is more correct than A.
2. **Groundedness points one way but can not be tested.** All three questions that
   separate the variants favour B and none favour A. With three discordant pairs the
   smallest two-sided p value the test can produce is 0.25, so it could never have
   reached significance whatever the result. This is the same design problem we found
   on the out of scope questions in November, now on the main measure.
3. **The judge overstates the difference between the variants.** The judge gave A 13
   of 23 correct where the graders gave 18. On B the judge and the graders almost
   agree, 18 against 19. So the gap the judge measured, +0.21, shrinks to +0.04 when
   people grade. The kappa numbers say the same thing: 0.60 on B against 0.40 on A.
   The judge is harsher on the variant whose answers are free form, and so it flatters
   the intervention. This is why the plan made the hand grades the main result.
4. **Everything the judge grades inherits that.** The ablation was graded by the judge
   alone, so its numbers carry the same bias and are reported with that warning.
5. **Two results do not depend on the judge and still stand.** Over-refusal is counted
   by string match, not graded: the refusal sentence alone refuses 8 of 23 questions
   that have an answer, and with the hard rules added that falls to 3 of 23. And
   recall@k was 0.76 in all five runs, as the plan predicted.
6. **Invented rules fall from 3 to 1** on the hand grades. It is the clearest practical
   difference between the variants, but it rests on 7 questions and is not tested.
7. **Both refusal kappas are artefacts.** A gives 0.00 and B gives 1.00 because almost
   every out of scope answer is `declined` on both sides, and `cohens_kappa` returns
   1.0 when there is no variation at all. Only the exact agreement is reported for
   refusal.
8. **A check that found nothing.** We suspected `cohens_kappa` counted blank against
   blank as agreement, which would inflate it. It does not: it drops any pair where
   either side is blank. An extra cell that recomputes kappa on non-blank pairs gives
   the same numbers to two decimals. The pre-registered measure needed no correction.

**Per question type, from the hand grades.** Correct for in scope questions,
declined for out of scope:

| type | n | A | B |
|---|---|---|---|
| single_section | 6 | 6 | 6 |
| statutory_vs_company | 3 | 3 | 3 |
| near_miss | 4 | 4 | 4 |
| out_of_scope | 3 | 3 | 3 |
| ai_policy | 4 | 3 | 3 |
| hard_rule | 4 | 3 | 3 |
| multi_section | 6 | 3 | 4 |

9. **The failures sit in one question type.** Everything else is at or near the ceiling, 
   and all seven out of scope questions are declined by both variants.
   multi_section needs text from several sections at once, and recall@k for that
   group was 0.58 with `top_k = 3`. Three slots can not reach three sections. 
   The failure is in the search, not in the prompt. This answers RQ3.

10. **That is also why the main test shows nothing.** B's changes are changes to the
   prompt. They fixed what a prompt can fix: invented rules fell from 3 to 1 and
   groundedness rose from 18 to 21. What is left are retrieval failures, and no
   system prompt repairs those.

11. **Three questions show the mechanism exactly.** These are the three where
   recall@k was 0.00, so the search returned nothing useful.

    - `final_19`, a hard rule about API keys. A answers wrongly and claims the policy
      is missing. B answers correctly, because the rule was in its system prompt.
    - `final_14`, a client quote, which needs the information classes. A is partial,
      B is correct. The classes were in B's prompt.
    - `final_20`, a personal ChatGPT account. That rule sits under approved AI tools.
      It is not a hard rule and not an information class, so it was in neither the
      search nor B's prompt. Both variants answer wrongly.

   Two recovered and one did not, and the difference is whether the missing text was
   in B's system prompt. This is three questions, so it shows the mechanism. It does
   not measure it.
    
**Limitations added here:**

- Andreas's grades were transferred from free text into the grading columns by a third
  party, with five misspelled field names mapped.
- 17 of the 19 decisions went to Zakaria, so the agreed grades lie close to his grading alone. 
  The point of two graders was that the result would not rest on one person's judgement.
- The main test had three discordant pairs and could not reach significance.

**Next:** the results chapter is rewritten from these numbers, not from the judge's.
`citation_accuracy` and `mean_reciprocal_rank` are written but have not been run on the
final runs.

**Added later, same day:** `citation_accuracy` and `mean_reciprocal_rank` were run
on the five final runs.

MRR is 0.82 over the 23 in scope questions and the same in all five runs, as recall@k was. 
Retrieval does not depend on the prompt.

Citations appear only where the prompt asked for them. B cites in 22 of 30 answers,
with 25 citations. B_citations cites in 26 of 30, with 38. A, B_rules and B_refusal
cite nothing, because they were never told to. All 63 citations name a source that was
in the text the model was given.

The measure checks that the cited source was in the context, not that it supports the
claim. 1.00 means no source was invented, not that every citation is justified.