# Pipeline

How a question goes from the policies to a graded answer. GitHub draws the chart below.
To make an image of it, paste the code into https://mermaid.live and download a PNG or SVG.

```mermaid
flowchart TB
    subgraph S1["1. Data preparation (notebooks 01–02)"]
        direction TB
        P["4 policy documents<br/>data/policies/*.md"] --> C["Split by heading<br/>39 chunks"]
        C --> D[("Delta table<br/>policy_rag.policy_chunks")]
        D --> E["Embeddings<br/>databricks-gte-large-en"]
        E --> V[("Vector Search index<br/>policy_chunks_index")]
    end

    subgraph S2["2. Answering (src/rag.py, notebook 04)"]
        direction TB
        Q["Question from questions.jsonl<br/>dev 10 / final 30"] --> R["retrieve()<br/>top_k = 3"]
        R --> VAR{"Variant?"}
        VAR -->|A| PA["System prompt A<br/>excerpts without labels"]
        VAR -->|B| PB["System prompt B<br/>+ HARD_RULES<br/>+ INFORMATION_CLASSES<br/>+ refusal sentence<br/>+ sources [Document #gt; Section]"]
        VAR -->|Ablation| PX["B_rules / B_refusal / B_citations<br/>one part of B at a time"]
        PA --> G["generate()<br/>Llama 3.3 70B, temperature 0"]
        PB --> G
        PX --> G
        G --> RUNS[("experiment_runs<br/>answer, chunks, prompt, run_id")]
    end

    subgraph S3["3. Evaluation (src/evaluate.py, notebook 05)"]
        direction TB
        RM["retrieval_metrics()<br/>recall@k against gold chunks"]
        J["judge_row()<br/>gpt-oss-120b, rubric v2"] --> JV["3 votes per answer<br/>median, judge_agreement"]
        RM --> EV[("evaluation_results")]
        JV --> EV
        BT["blind_template()<br/>A and B mixed, variant hidden"] --> MG["Hand grading, two graders<br/>correctness, groundedness,<br/>refusal, invented_rule"]
        MG --> K["Grader against grader<br/>Cohen's kappa, disagreements settled<br/>manual_consensus.csv"]
        K --> UB["unblind()<br/>back per run"]
    end

    subgraph S4["4. Analysis (src/measures.py, docs/analysis_plan.md)"]
        direction TB
        SEC["Secondary measures<br/>over-refusal, citation accuracy,<br/>MRR, 7 out of scope"]
        AG["agreement()<br/>Cohen's kappa, judge against humans"]
        AB["A against B on 23 in-scope questions<br/>hand-graded correctness = main result"]
        SEC --> RES["Results per question and type<br/>McNemar as a hint"]
        AG --> RES
        AB --> RES
    end

    V ~~~ Q
    V -. search .-> R
    RUNS --> RM
    RUNS --> J
    RUNS --> BT
    RUNS --> SEC
    EV --> SEC
    EV --> AG
    UB --> AG
    UB --> AB
```
