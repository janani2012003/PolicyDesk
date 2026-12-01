# ADR 7: Classic ML for ticket routing
Status: accepted

## Context
Four classes, short text, thousands of tickets possible, cost matters.

## Options
Keyword rules; classic model; language model call for each ticket.

## Decision
Character n-gram TF-IDF with logistic regression, with human review when confidence is low.

## Consequences
Free to run and easy to test. Trained on generated text, so accuracy on real tickets is unknown.

## Revisit when
Real tickets are collected: retrain, and keep a fresh test set.
