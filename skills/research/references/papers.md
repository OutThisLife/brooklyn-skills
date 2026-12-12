# Literature and citation checks

Search by concept, synonyms, exact title, author and identifier. Use native
literature search or [arXiv](https://arxiv.org/search/) for recent work,
OpenAlex for the citation graph, [Semantic Scholar](https://www.semanticscholar.org/)
for related papers and field-specific indexes when relevant. Look for
independent replications, null results, errata and critiques. Include recent
uncited work. Citation counts help discovery and cannot establish correctness.

Use the local scholarship MCP tools or run these equivalent commands from
the research skill directory with Python 3.10+. Queries go to the named
public indexes. Send only public search terms and identifiers.

```sh
python3 scripts/scholar.py arxiv 'ti:"language models" AND abs:citations'
python3 scripts/scholar.py arxiv 2312.07559
python3 scripts/scholar.py search 'language models citations'
python3 scripts/scholar.py work 10.18653/v1/2023.emnlp-main.398
python3 scripts/scholar.py references W4389520670
python3 scripts/scholar.py citations W4389520670 --page 2
python3 scripts/scholar.py check 10.18653/v1/2023.emnlp-main.398
```

- Match DOI, title and authors. Group preprint and journal versions as one
  work, retain version-specific differences and link the exact revision read.
  Inspect arXiv submission history and withdrawal notices. Check Crossref's
  update links and publisher notices. Missing metadata or a DOI registered
  elsewhere leaves status uncertain.
- Read full text when available. Inspect tables, captions and appendices
  directly for decisive numbers. For local PDFs, use `pdftotext -layout`
  and inspect rendered pages for diagrams, formulas, scans and table alignment.
  Mark abstract-only access. Don't infer methods or results from snippets.
- Capture the question, design, sample or dataset, comparator, effect size,
  uncertainty, limitations and precise page or section. For algorithmic work
  also check baselines, compute cost, ablations and reproducibility.
- Separate author claims from your interpretation. Tie each conclusion to
  the strongest passage and the strongest contrary result. Explain whether
  it transfers to the user's constraints. For code, follow [the implementation](code.md).

The arXiv command uses a POSIX lock to share the [request limit](https://info.arxiv.org/help/api/tou.html) across agents. The other commands use the [OpenAlex API](https://help.openalex.org/api/llm-quick-reference/)
and [Crossref](https://www.crossref.org/documentation/retrieve-metadata/retraction-watch/).
An optional OPENALEX_API_KEY increases the anonymous budget. Keep it outside
the repository. If throttled, respect the retry interval and use another index.
For optional stdio MCP access run `scripts/scholar_mcp.py` with a Python
interpreter containing the [MCP SDK](https://github.com/modelcontextprotocol/python-sdk)
version 1.x. The CLI needs only the standard library.
