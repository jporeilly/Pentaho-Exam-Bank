"""Kilnmark's own names for the nodes a pipeline and a flow are built from.

Read from Kilnmark's guides as released in v0.2.4 (2026-12-23):

- ``NODES`` are the pipeline nodes as the canvas shows them: the bold name
  that opens each entry of "Reference: pipeline nodes"
  (``docs/guide/reference-pipeline-nodes.md``), which that guide takes from
  the server's own node catalogue (``GET /api/v1/node-types``). Kilnmark
  writes them in sentence case - "Quality gate", "Remove duplicates",
  "As-of join" - and the house style uses its spelling, so
  core/writing_style.py puts a Title Case "Quality Gate" back to Kilnmark's.
- ``NODE_TYPES`` are the same nodes as a pipeline's YAML names them
  (``type: gate``): the headings of that guide.
- ``FLOW_NODE_TYPES`` are the nodes of a flow, as its YAML names them: the
  headings of "Reference: flow nodes" (``docs/guide/reference-flow-nodes.md``).
  That guide gives a flow node no other name.

A flow line in an explanation may hold any of the three. Only ``NODES`` is
put back to its own capitals: a type is written in code, as it is typed.

Regenerate from a newer release's guides rather than editing by hand. A
node added after v0.2.4 is not here, and a flow line that names it is noted
for the author until it is.
"""

NODES = (
    "Read a table or file",
    "Write to a table or file",
    "Quality gate",
    "Filter rows",
    "Compute columns",
    "Select columns",
    "Look up",
    "Aggregate",
    "Union",
    "Remove duplicates",
    "Route rows",
    "Limit rows",
    "Sort rows",
    "Join",
    "As-of join",
    "Range join",
    "Hierarchy",
    "Window functions",
    "Mask columns",
    "Classify text",
    "Score text",
    "Extract fields from text",
    "Summarise text",
    "AI filter",
    "Find personal data",
    "Translate text",
    "Ask your own question",
    "Embed text",
    "Diagnose a fault",
)

NODE_TYPES = (
    "read",
    "write",
    "gate",
    "filter",
    "compute",
    "select",
    "lookup",
    "aggregate",
    "union",
    "dedupe",
    "route",
    "limit",
    "sort",
    "join",
    "asof-join",
    "range-join",
    "hierarchy",
    "window",
    "mask",
    "classify",
    "score",
    "extract",
    "summarise",
    "ai-filter",
    "detect-personal-data",
    "translate",
    "ask",
    "embed",
    "diagnose",
)

FLOW_NODE_TYPES = (
    "run-pipeline",
    "for-each",
    "sql",
    "check-source",
    "wait-for",
    "wait",
    "notify",
    "stop",
)

#: What the writing standard reads (see ``Edition.names_module``): the names
#: with capitals of their own, and what else a flow line may name.
NAMES = NODES
FLOW_LINE_NAMES = NODE_TYPES + FLOW_NODE_TYPES
