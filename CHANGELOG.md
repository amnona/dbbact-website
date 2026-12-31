## v2026.12.31 (2026-12-31)

**Before upgrading:** update dbbact-server to v2026.12.31 or later. The ontology term page needs its new `/ontology/get_term_list_children` endpoint, and shows an error instead of the top associated sequences without it.

### Fix

- the top associated sequences in the ontology term page now include annotations of child terms from all the ontologies containing the term name (e.g. "disease"), instead of from only one of them
- do not fail the sequence page if getting the whole sequence taxonomy fails
- do not html escape the downloaded fasta file

### Perf

- make the ontology term page much faster, by getting the sequence details only for the sequences that can appear in the top associated sequences tables, and by using `/ontology/get_term_list_children`
- make the enrichment analysis faster
