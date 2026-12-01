# ADR 3: Retrieval, not fine-tuning
Status: accepted

## Context
Policies change often, answers need proof, and access differs by user.

## Options
Long prompt with all documents; retrieval augmented generation; fine-tuned model.

## Decision
Retrieval augmented generation.

## Consequences
Updates are instant and citable, and access is filtered before the model. Quality depends on search.

## Revisit when
The need is a style or format that prompting cannot achieve.
