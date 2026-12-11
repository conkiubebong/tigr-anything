# Python project analysis

`analyze_python_project` takes a project root, one relative Python import base and an explicit source inventory. Keep graph construction independent of executing source. The lexical scan records static imports, approximate code lines, tests that import source files, simple entry evidence and risk hints. The portable API can run in the interpreter.

The graph uses importer-to-imported edges. Raw edges remain on file reports. Files below the import base are grouped by folder, and strongly connected groups are merged before computing dependency waves. Moving a group before any of its listed dependencies violates the plan. A blocked prerequisite disqualifies all dependent groups from the starter list.

Ranking is deterministic. The readiness score starts at 100, subtracts static risk weights and bounded size/fan-in penalties, and adds a direct test-import bonus. Priority averages readiness and a static value based on loop density, size and those test references. Prefer candidates at or above 20 code lines unless no eligible candidate reaches that size. These scores are planning heuristics. Use the owned fixture and the upstream comparison script before claiming behavior parity, and document graph or ranking differences.
