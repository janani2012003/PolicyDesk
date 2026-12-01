# ADR 4: Hybrid search with a relevance gate
Status: accepted

## Context
Keywords find exact terms and numbers. Vectors find similar meaning.

## Options
Keywords only; vectors only; both joined by reciprocal rank fusion.

## Decision
Both, and answer only when word overlap or similarity passes a threshold.

## Consequences
Fewer invented answers and no model cost for unrelated questions. Thresholds must be tuned with the golden set for each embedding model.

## Revisit when
The golden set shows misses: consider a re-ranking model.
