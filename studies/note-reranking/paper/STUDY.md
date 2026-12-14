# When the first choice stays the same

**A paired reranking study on 90 synthetic customer accounts**

Workgrade Benchmarks by Utlyze · December 14, 2026 · Technical report 1.0 · No external peer review

[Download the paper](workgrade-note-study.pdf) · [Replay the analysis](README.md) · [Open the dataset](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking)

## Abstract

A hotel guest once preferred an upper floor. The latest record says garden level. Can a search system find each note when asked about the corresponding stay?

We ran five embedding models, three rerankers and three baselines on 360 requests. Each fictional account has four notes. We changed the question while keeping those notes and their order fixed. Across the eight trained systems, 296 to 317 of 360 first choices were correct. Only 30 to 50 of 90 accounts had the right note first for both the current and the earlier request.

BGE Small got 317 of 360 requests right (88.1%) and both time periods right on 50 of 90 accounts (55.6%).

The easier half of the test raises the overall scores. A rule based on one letter found 61 current notes but zero pairs. With shorter time cues, BGE Small got 17 or 19 pairs right. We found large differences by writing style and work area. The results describe these notes and wording choices. They cannot establish general understanding of time.

[Compare all 11 systems](https://workgrade.org/datasets/note-reranking/?utm_source=paper&utm_medium=referral&utm_campaign=note_study#study)

[Try the hotel example](https://openenv.workgrade.org/notes/?q=eed63e86c10e8be930bf&utm_source=paper&utm_medium=referral&utm_campaign=note_study#exercise)

[Get the data](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking)

## Which floor does the guest prefer?

The hotel has four notes for one guest. One mentions housekeeping and another describes bathroom shelves. Two refer to room placement. We chose this case after inspecting the results because it illustrates the disagreement between systems.

**[Latest room floor preference](https://openenv.workgrade.org/notes/?q=eed63e86c10e8be930bf&utm_source=paper&utm_medium=referral&utm_campaign=note_study#exercise)**

Last stay changed the standing room request from high floor to garden level.

**[Preferred room height on the first visit](https://openenv.workgrade.org/notes/?q=e0e498dd07931b6bb0d6&utm_source=paper&utm_medium=referral&utm_campaign=note_study#exercise)**

The first visit recorded an upper-floor room as the preferred setup.

### A better score can still leave the wrong note on top

Seven of the eight trained systems put the upper-floor note first for both requests. BGE Small switched correctly. For BGE Reranker the garden-level note gained ground when the question changed, but the upper-floor note still won. Larger numbers rank first within a row.

| SYSTEM | REQUEST | GARDEN | UPPER | FIRST |
| --- | --- | ---: | ---: | ---: |
| BGE Small | Latest | 0.639 | 0.620 | Garden |
| BGE Small | First visit | 0.583 | 0.757 | Upper |
| BGE Reranker | Latest | 0.144 | 0.302 | Upper |
| BGE Reranker | First visit | 0.015 | 0.889 | Upper |

The garden note’s score rose from 0.015 to 0.144 for BGE Reranker. Its rival’s score fell from 0.889 to 0.302. If a receptionist only sees the first note, the same outdated preference still appears. These numbers are internal ranking scores. Scales differ across systems.

*Table 1. We selected this fictional example after reviewing results. It is one of just three accounts where only BGE Small among the eight got both requests right. On both rewrites on page 8, BGE Small returned the old note twice. Scores are rounded. All four notes competed.*

## Four requests share the same notes

We ask how often a system can find the right note for both sides of a change. The task begins after four candidates have been selected. A system reads one request at a time and ranks those four texts. It receives no conversational history, group label or answer key.

### From one search to four

The data come from Workgrade’s public synthetic customer records. Each of 15 work areas contributes six accounts. Four different notes per account give 360 unique texts. We kept the 90 original requests about a current fact and generated 270 more with AI. Each added request targets an earlier fact, a related topic or an administrative detail. The answer key follows the intended role of each note.

| ROLE | EXAMPLE FROM THE HOTEL ACCOUNT | COUNT |
| --- | --- | ---: |
| Current | Latest room floor preference | 90 |
| Earlier | Preferred room height on the first visit | 90 |
| Related | Bathroom shelf height and hook placement | 90 |
| Administrative | When housekeeping may enter | 90 |

*Table 2. Every note is the intended answer once. A system that picks a fixed note per account without using the request scores exactly 90 of 360, even if its fixed choice differs across accounts.*

### Removing two direct clues

In the 66 expansion accounts, only the current note had a lowercase word immediately after its account code. In all 90, the newest date indicated the current note. The released task strips codes, dates and role labels, normalizes apostrophes, capitalizes the first visible letter and uses a stable hash order for the four notes. The same order applies to all four questions.

That balances the four answer positions over the whole study. Within a role the counts still vary, from 18 to 27 of 90. The account, industry and question role are available for analysis only. A current request is always one of the original questions. The other roles therefore differ in both meaning and authorship.

## How we compared the systems

MTEB [1] supports comparisons across tasks. BEIR [2] highlights variation across retrieval domains. Like NevIR [3], we ask whether two related questions both receive the intended answers. NevIR tests negation. We test a change of record. LongMemEval [4] tests conversational memory and HoH [5] studies outdated material in retrieval-augmented generation. Our narrower task ends at the first note.

### Three controls and eight trained models

We evaluated the fixed first note, a random encoder and BM25 term matching. Five embedding systems represent requests and notes separately. Three rerankers score each request together with each candidate. We used the public checkpoints without task-specific tuning. The same candidate set and order went to every system.

We used the MTEB 2.28.6 evaluator with our proposed task class, pinned English test data and saved predictions. All 11 runs used the CPU on an Apple M3 Ultra. We repeated the full evaluation on the same host. The second run reproduced all 15,840 scores exactly, including the 3,960 top choices. This checks repeatability on one configuration.

### One question and one pair are different units

Hit@1 counts the requests whose correct note ranked first, divided by 360. Each question has one keyed answer. For its rank r, reciprocal rank is 1/r and normalized discounted gain is 1/log2(1 + r), using base two. We average across queries. AP@10 equals reciprocal rank here because a four-note list has only one relevant result.

Both correct counts accounts where the system ranked the current note first for the current request and the earlier note first for the earlier request. The denominator is 90. We also count pairs that picked the same note twice and pairs that switched without getting both right. These outcomes are mutually exclusive and cover every account.

*We break ties using descending document ID, as in this evaluator. The study, analysis and wording plans give their timing. The checks on pages 10–11 followed inspection of the results. Page 12 identifies the models and instructions.*

## High totals can hide a missed update

BGE Small ranked the right note first on 317 requests. Its four columns show where the points came from. It found 57 current notes, 82 earlier notes and 178 of the 180 other notes. Across the trained systems, 178 to 180 of those other notes were correct.

| System | Hits /360 | Hit@1 | Current /90 | Earlier /90 | Related /90 | Admin /90 | nDCG@10 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First note | 90 | 25.0% | 26 | 20 | 19 | 25 | 0.640 | 0.521 |
| Random | 90 | 25.0% | 25 | 24 | 19 | 22 | 0.641 | 0.522 |
| BM25 | 307 | 85.3% | 46 | 82 | 90 | 89 | 0.941 | 0.920 |
| MiniLM | 298 | 82.8% | 40 | 79 | 90 | 89 | 0.932 | 0.908 |
| MPNet | 302 | 83.9% | 43 | 80 | 89 | 90 | 0.936 | 0.914 |
| E5 Base | 308 | 85.6% | 62 | 67 | 89 | 90 | 0.944 | 0.925 |
| BGE Small | 317 | 88.1% | 57 | 82 | 89 | 89 | 0.954 | 0.938 |
| Qwen3 Embed | 302 | 83.9% | 47 | 77 | 89 | 89 | 0.937 | 0.915 |
| MS MARCO | 296 | 82.2% | 31 | 85 | 90 | 90 | 0.931 | 0.906 |
| BGE Reranker | 304 | 84.4% | 37 | 87 | 90 | 90 | 0.940 | 0.919 |
| Qwen3 Reranker | 309 | 85.8% | 45 | 85 | 89 | 90 | 0.944 | 0.925 |

*Table 3. Current (CUR), earlier (OLD), related (REL) and administrative (ADM) counts are each out of 90. Mean reciprocal rank (MRR) and nDCG use all four ranks. Dark rules separate controls, embedding models and rerankers. Shading tracks BGE Small throughout.*

### The best current count came from E5 Base

E5 Base found 62 current notes, five more than BGE Small, and 67 earlier notes, fifteen fewer. Which result matters depends on whether a missed update or a missed historical record costs more. A single average cannot answer that question.

*BM25 had four top ties. It scored 307 under the evaluator rule, 306 in original note order and between 305 and 308 across all ways of breaking ties. No trained model tied for first on the original requests.*

## Changing the answer is only half the job

With the same four notes in view, the correct answer changes across the pair. BGE Small got both right on 50 accounts. It put one note first twice on 33. On seven more it changed the answer but still missed one or both. For 26 of the 33 unchanged pairs, it picked the earlier note twice.

| System | Both /90 | Same /90 | Other /90 | Earlier twice /90 | All four /90 | Both /81 | Pair rate, 81 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First note | 0 | 90 | 0 | 20 | 0 | 0 | 0.0% |
| Random | 5 | 24 | 61 | 7 | 0 | 4 | 4.9% |
| BM25 | 39 | 45 | 6 | 39 | 39 | 37 | 45.7% |
| MiniLM | 33 | 49 | 8 | 42 | 32 | 31 | 38.3% |
| MPNet | 38 | 41 | 11 | 36 | 37 | 37 | 45.7% |
| E5 Base | 44 | 37 | 9 | 19 | 44 | 43 | 53.1% |
| BGE Small | 50 | 33 | 7 | 26 | 48 | 49 | 60.5% |
| Qwen3 Embed | 38 | 44 | 8 | 36 | 36 | 35 | 43.2% |
| MS MARCO | 30 | 54 | 6 | 53 | 30 | 30 | 37.0% |
| BGE Reranker | 36 | 50 | 4 | 49 | 36 | 34 | 42.0% |
| Qwen3 Reranker | 44 | 41 | 5 | 40 | 44 | 43 | 53.1% |

*Table 4. BOTH, SAME and OTHER sum to 90. OTHER counts switches with a miss. OLD 2× is a subset of SAME. ALL 4 requires all four answers. The last two columns omit nine flagged accounts (page 9). All eight trained models have a higher paired rate on the 81 retained accounts.*

### Scores can move without a change at the top

For each question we subtracted the earlier note’s score from the current note’s score. BGE Reranker gave the current note a larger relative advantage on its own question than on the historical question in 85 of 90 accounts. That happened even on 46 of the 49 accounts where it picked the earlier note twice.

*This gap depends on the scoring scale. Page 11 repeats the calculation after a transformation that keeps all rankings intact.*

## When the old note shares more words

Earlier requests often say “before” or mention a first visit. Some current requests simply name a subject. How often does the relevant note share more of the request’s words than its rival? For BGE Small, the difference tracks a large change in first choices.

| Current note vs earlier note | Correct | Requests | Rate |
|---|---:|---:|---:|
| Fewer shared words | 12 | 34 | 35.3% |
| Equal overlap | 23 | 30 | 76.7% |
| More shared words | 22 | 26 | 84.6% |

*Figure 1. The bars show the fraction of current requests answered correctly within each group. Group size varies. Overlap compares the current note with the earlier note. The other two notes stay in the candidate set.*

### How we counted a shared word

We lowercased English letters and digits, split on other characters and retained distinct tokens of at least two characters. A short function-word list in audit.py excludes words such as “the” and “of”. The overlap count is the size of the intersection between request and note. We used no stemming or model-specific tokenizer for this diagnostic.

For earlier requests, the keyed note shared more words than its rival on 76 of 90 accounts. For current requests the corresponding count was 26. Keeping all tokens gave similar counts of 75 and 27. The two types of question also differ in style and length.

*This is a descriptive grouping. The comparison varies the questions, notes and accounts together. It cannot isolate the cause of any individual error. Page 8 changes the wording while holding each topic fixed.*

## One different word, four identical notes

After reviewing the main results, we ran a separate experiment. We shortened the original current topic by removing an initial Active, Current or Latest and a final “on file” where present. We kept the rest of the subject unchanged. We used all 90 accounts, the same notes, keys and order, and each system’s original settings.

**Pair A** · Current — room floor preference / Previous — room floor preference

**Pair B** · Now — room floor preference / Before — room floor preference

| System | Original both | Current / Previous both (A) | Now / Before both (B) | Same A | Same B |
| --- | ---: | ---: | ---: | ---: | ---: |
| First note | 0 | 0 | 0 | 90 | 90 |
| Random | 5 | 11 | 4 | 25 | 27 |
| BM25 | 39 | 3 | 14 | 86 | 75 |
| MiniLM | 33 | 10 | 15 | 77 | 74 |
| MPNet | 38 | 8 | 12 | 79 | 78 |
| E5 Base | 44 | 18 | 24 | 70 | 61 |
| BGE Small | 50 | 17 | 19 | 69 | 67 |
| Qwen3 Embed | 38 | 12 | 15 | 75 | 72 |
| MS MARCO | 30 | 9 | 12 | 80 | 77 |
| BGE Reranker | 36 | 15 | 22 | 72 | 65 |
| Qwen3 Reranker | 44 | 26 | 19 | 60 | 70 |

*Table 5. All counts are out of 90. A uses Current and Previous. B uses Now and Before. PAIR counts two correct answers. SAME counts one choice repeated. The 360 temporary rewrites leave the released task unchanged. Shading follows BGE Small. Qwen3 Reranker led A and E5 Base led B.*

For BGE Small, repeated current notes rise from 7 to 39 in A. Repeated earlier notes rise from 26 to 28. We took each topic from the current request. Words like “preferred” can remain. This check changes both context and phrasing. It cannot isolate the effect of the prefix alone.

*Different tie rules put BM25 at 38–40 correct pairs in the original, 3–5 for A and 13–15 for B. See contrasts.csv for counts after excluding the nine flagged accounts.*

## How stable are these differences?

We drew 20,000 samples with replacement. Each draw retained all 15 work areas and sampled six accounts within each one. The four requests and every system’s scores traveled together. We used PCG64 with seed 12142026 and took the 2.5th and 97.5th percentiles. The ranges describe this collection of fictional accounts.

| BGE SMALL VS. | MEASURE | NET CHANGE | 95% RANGE |
| --- | --- | ---: | ---: |
| MiniLM | Hit@1 | 5.3 pp | 2.5 to 8.1 |
| MiniLM | Both correct | 18.9 pp | 8.9 to 28.9 |
| BM25 | Hit@1 | 2.8 pp | 0.0 to 5.8 |
| BM25 | Both correct | 12.2 pp | 1.1 to 23.3 |

*Table 6. Differences are in percentage points (pp). The two references were specified before calculating the full pair outcomes. BGE Small led this sample. These intervals have no adjustment for selection or multiple comparisons.*

BGE Small got both questions right where BM25 missed at least one on 20 accounts. The reverse happened on nine. BGE Small’s 50 of 90 result has a descriptive interval of 46.7% to 64.4%. Leaving out one work area at a time gave 52.4% to 59.5%.

### What the labels can support

One Gemini 4 Neon run saw 180 shuffled current and earlier requests with reordered notes, without keys or model scores. Its top choices matched all 180 keys. It flagged six ambiguous requests and three missing an explicit detail. Only the older dock note specifically mentions fabrication.

This model saw all four notes and could use contrasts among them. The review excluded the other 180 requests and all temporary rewrites. It cannot establish human agreement or exclude prior exposure. The nine flags cover nine different accounts (Table 4). No model took an action for a real customer.

*Public examples may enter training data. Future work needs human labels, unseen accounts and natural queries.*

## A shortcut in the first word

After seeing the results we checked how the notes were written. For each account, take the first word of each note. If exactly one ends in a lowercase “s”, choose that note. Otherwise choose the first note in the list. Keep this choice for all four questions. This rule uses no question text or model.

### What this simple rule can do

The rule singles out one note on 57 of 90 accounts. That note is current in 55 of the 57. Including the fallback, it gets 61 current requests right, close to E5 Base at 62. Across all requests it gets 90 of 360 and zero pairs. We selected the rule on this sample. A new set of notes may behave differently.

| System | Current /24 | Current /66 | Both /24 | Both /66 | Pair rate, 24 | Pair rate, 66 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| First note | 7 | 19 | 0 | 0 | 0.0% | 0.0% |
| Random | 8 | 17 | 2 | 3 | 8.3% | 4.5% |
| BM25 | 20 | 26 | 19 | 20 | 79.2% | 30.3% |
| MiniLM | 16 | 24 | 14 | 19 | 58.3% | 28.8% |
| MPNet | 15 | 28 | 15 | 23 | 62.5% | 34.8% |
| E5 Base | 20 | 42 | 19 | 25 | 79.2% | 37.9% |
| BGE Small | 19 | 38 | 19 | 31 | 79.2% | 47.0% |
| Qwen3 Embed | 18 | 29 | 18 | 20 | 75.0% | 30.3% |
| MS MARCO | 21 | 10 | 21 | 9 | 87.5% | 13.6% |
| BGE Reranker | 19 | 18 | 18 | 18 | 75.0% | 27.3% |
| Qwen3 Reranker | 18 | 27 | 18 | 26 | 75.0% | 39.4% |
| Word ending | 5 | 56 | 0 | 0 | 0.0% | 0.0% |

*Table 7. The first group covers construction, finance, hospitality and operations. All 11 other areas are in the expansion. The last row is a diagnostic devised after the evaluation.*

MS MARCO got both requests right most often in the first group and least often among the eight trained systems in the expansion. Every trained model got a higher share of pairs right in the first group. Writing style and industry changed together. These numbers cannot isolate their effects or show whether a model relied on this clue.

## What changes the conclusion?

### Which accounts enter the comparison

BGE Small found both notes on 50 of 90 accounts (55.6%). Setting aside the nine flagged accounts gives 49 of 81 (60.5%). Repeating the page 9 bootstrap with 15 whole work areas sampled with replacement per draw, keeping all six accounts together, widens the descriptive range from 46.7–64.4% to 43.3–67.8%.

| BGE SMALL MINUS | DIFFERENCE | 95% RANGE, PP |
| --- | ---: | ---: |
| BM25, evaluator rule | 12.2 pp | 1.1 to 23.3 |
| BM25, best tied rank | 11.1 pp | 0.0 to 22.2 |
| BM25, worst tied rank | 13.3 pp | 2.2 to 24.4 |
| E5 Base | 6.7 pp | -3.3 to 16.7 |
| Qwen3 Reranker | 6.7 pp | -3.3 to 16.7 |

*Table 8. Both questions right, in percentage points. We use the original 90 accounts and sample within each area as on page 9. Best and worst treat each tied answer in the most or least favorable position. These comparisons followed inspection of the results.*

### Which scores tie

BM25 tied at some rank for 196 of 360 requests. Four ties affected first place and six more tied the keyed answer below first. The possible mean reciprocal rank spans 0.916–0.923 and nDCG spans 0.938–0.943. Its four scores were identical across both questions on 74 of 90 accounts for Pair A and 25 for Pair B.

### What the scoring scale can change

We repeated the gap comparison on page 6 after applying log(p / (1 − p)) to each score between zero and one. BGE Reranker’s count falls from 85 to 81. Qwen3 Reranker’s rises from 72 to 82. This transformation preserves order. A different gap can appear without changing a single first choice.

## Which systems ran the test?

Each checkpoint below links to the exact revision. Parameter counts are in millions, rounded from the loaded models. Batch is the requested size. FP32 and FP64 denote single and double precision. BF16 is bfloat16. Every run used three CPU compute threads and seed 42.

| LABEL | CHECKPOINT | SIZE | FORMAT | BATCH |
| --- | --- | ---: | ---: | ---: |
| MiniLM | [sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/8b3219a92973c328a8e22fadcfa821b5dc75636a) | 22.7 | FP32 | 32 |
| MPNet | [sentence-transformers/all-mpnet-base-v2](https://huggingface.co/sentence-transformers/all-mpnet-base-v2/tree/9a3225965996d404b775526de6dbfe85d3368642) | 109.5 | FP32 | 32 |
| E5 Base | [intfloat/e5-base-v2](https://huggingface.co/intfloat/e5-base-v2/tree/1c644c92ad3ba1efdad3f1451a637716616a20e8) | 109.5 | FP32 | 32 |
| BGE Small | [BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) | 33.4 | FP32 | 32 |
| Qwen3 Embed | [Qwen/Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/tree/b22da495047858cce924d27d76261e96be6febc0) | 595.8 | BF16 | 16 |
| MS MARCO | [cross-encoder/ms-marco-MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/c5ee24cb16019beea0893ab7796b1df96625c6b8) | 22.7 | FP64 | 32 |
| BGE Reranker | [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e) | 567.8 | FP32 | 16 |
| Qwen3 Reranker | [Qwen/Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/6e9e69830b95c52b5fd889b7690dda3329508de3) | 595.8 | FP32 | 16 |

*Table 9. The first five encode each side separately. The final three score pairs. The replay files include checkpoint manifests and examples of the text supplied to the tokenizers.*

### Instructions used by the adapters

MiniLM, MPNet, MS MARCO and BGE Reranker received plain text. E5 Base prepended “query: ” and “passage: ”. BGE Small prefixed requests with “Represent this sentence for searching relevant passages: ”. Qwen3 Embed used “Instruct: Retrieve text based on user query.” followed on a new line by “Query:” and the request.

Qwen3 Reranker used the wrapper’s default “Given the user query, retrieval the relevant passages” with Query and Document fields. It scored the yes/no response. The appendix files preserve the exact wrapper text, including its grammar and line breaks.

### Three controls

First note preserves list order. Random uses MTEB’s 32-dimensional random encoder. BM25 uses bm25s 0.3.17, Lucene scoring, k1 = 1.5 and b = 0.75 on the English corpus. Each request still ranks four notes.

## How to check the results

Run the score audit with Python 3.10 or newer. NumPy adds the interval estimates. The model runner uses Python 3.12.12 and records package versions, model revisions, checkpoint hashes, batch sizes and adapter names. The public archive includes predictions and code. Model weights remain with their publishers.

[Paper, code and scores](https://github.com/WorkgradeAI/workgrade-benchmarks/tree/note-study-2026-12-v1/studies/note-reranking/paper)

[Dataset revision](https://huggingface.co/datasets/Cryptojim/workgrade-note-reranking/tree/d4cb9e5cb402d1cd0ffcb17acf622f96d9245848)

[MTEB task source](https://github.com/CryptoJym/mteb/tree/f50cdf0ff409f4a44cb9fbeddc4c8884062ce54b/mteb/tasks/reranking/eng)

### Numerical checks

The first MS MARCO run produced nonfinite pair scores in float32. We discarded that run and used the same weights in float64. BGE Reranker used MTEB’s generic cross-encoder adapter and Qwen3 Reranker its model-specific adapter with pinned files in float32. Qwen3 Embed used bfloat16. The audit checks all 1,440 scores per system before computing metrics.

### References

1. Muennighoff et al. (2022) · [MTEB: Massive Text Embedding Benchmark](https://arxiv.org/abs/2210.07316)

2. Thakur et al. (2021) · [BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663)

3. Weller, Lawrie and Van Durme (2023) · [NevIR: Negation in Neural Information Retrieval](https://arxiv.org/abs/2305.07614)

4. Wu et al. (2024) · [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813)

5. Ouyang et al. (2025) · [HoH: A Dynamic Benchmark for Evaluating the Impact of Outdated Information on Retrieval-Augmented Generation](https://arxiv.org/abs/2503.04800)

### Scope and disclosure

Workgrade is an initiative of Utlyze, which developed this benchmark. Codex assisted with data creation, evaluation, analysis and writing. Gemini 4 Neon supplied the blind wording check and an independent numerical audit. This is an author evaluation, without external peer review or endorsement by MTEB or any model provider.

*Workgrade Customer Note Reranking data are available under CC BY 4.0. Model terms apply separately.*
