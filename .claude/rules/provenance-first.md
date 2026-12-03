# Provenance first

Applies to products that show figures or facts taken from outside sources: a price, a rate, a
statistic, a ranking, a yes/no eligibility answer.

- **A source or no answer.** A model may identify, classify, extract or summarise. It never produces
  the figure or the fact itself. When no source has it, the product says it has no answer; it does not
  estimate, interpolate or fill the gap. A figure computed deterministically from sourced values (a
  sum, an average, a conversion at a sourced rate) is fine and links its inputs. Where the language
  allows, enforce this in types (a value type that can only be built from a source record).
- **Provenance on every shown fact.** Each one links to its source record and says when it was last
  checked, plus the reuse licence or terms where the source states them. A fact that has lost its
  provenance is dropped, and the product says it has no answer.
- **Never blend kinds.** Keep apart what the source keeps apart: asking vs. sold prices, quoted vs.
  paid rates, stated vs. inferred eligibility. Aggregates are computed within one kind and labelled
  with it.

## Why

A plausible number with no source is the costliest error such a product can make: users act on it,
and nobody can trace or correct it. Blending kinds yields figures that look precise and mean nothing.
