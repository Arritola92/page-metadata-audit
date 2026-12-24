### TL;DR

- Inspect title, description, H1 and canonical declarations from a small inventory of saved HTML observations.
- Keep missing fields, repeated declarations and cross-page duplicate values separate in the report.
- Treat canonical findings as review prompts, preserving the declared strings instead of guessing a preferred URL.
- Run the original offline demo before supplying a service key; the example makes no search-ranking or index-selection prediction.

A template can produce an acceptable-looking page while repeating the same title and description across several URLs. Reading each page separately makes that pattern easy to miss. A compact inventory lets a maintainer inspect the actual declarations and decide whether the page record or shared layout needs attention.

This repository builds that inventory from explicitly named observations. The pipeline is URL list → saved HTML and collection metadata → local parsing → page findings and duplicate groups. Reports retain the requested URL so a reviewer can connect a finding to its input.

The optional collector uses the [Nstdata Crawl Python SDK](https://docs.nstdata.io/docs/sdks/python/overview) to request raw page data. The audit rules and reports are local project code. The included examples are original fictional Relay documentation, rather than a review of a production site.

## Start with the template mistakes in the demo

The offline demo contains four accepted HTML pages and one unsuccessful observation.

Use Python 3.10 or later, open a terminal in the repository root, and run:

```bash
python3 audit.py demo --out runs/demo
```

The observed summary is:

```text
{"needs_review": 3, "not_checked": 1, "ok": 1}
Report: runs/demo/report.md
```

Two pages share a title and description. One of those also has competing canonical declarations and no H1. Another page lacks a title, supplies an empty description and contains two H1 elements. The remaining accepted page has one nonempty declaration for every checked field.

Open the committed [Markdown report](examples/demo/report.md), [CSV inventory](examples/demo/report.csv) or [complete JSON report](examples/demo/report.json). The JSON includes the exact observed lists and both duplicate groups. An unavailable page remains `not_checked` instead of receiving a clean result.

The demo intentionally includes findings and returns `0` when the workflow completes. A normal audit returns `2` when findings or unexamined observations remain, while preserving its output.

## Establish the observation boundary

The input manifest supplies collection facts, rather than asking the parser to infer a successful capture from an HTML-looking body.

Each entry in [fixtures/manifest.json](fixtures/manifest.json) has a URL, collection time, task status, success flag, target HTTP status, truncation state and a relative file path. The example accepts a body only when status is `completed`, success is explicitly true, target status is known 2xx and truncation is explicitly false.

An absent truncation field stays unknown. Empty content, invalid UTF-8 and oversized files remain unexamined. This conservative policy belongs to the project; it is not a promise that every service response contains every acceptance field.

The tool accepts between one and ten explicit observations and caps each input document at 2 MiB. Paths must resolve inside the manifest's directory. Use distinct final page URLs in a live inventory; the recorded source is the requested URL, not an independently established browser document location.

## Read declarations before assigning a remedy

The parser records every title, description, H1 and canonical declaration it recognizes.

A missing list, an empty value and multiple declarations produce different issue names. Title and H1 text use collapsed whitespace; description attribute strings and canonical href strings remain available in their observed form. Script and style text does not create headings.

The [HTML title reference](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/title) explains the document-title element. This parser uses Python's HTML event model and does not implement a browser's complete error-repair or DOM behavior. Review malformed markup in the source page before interpreting a surprising result.

For duplicate grouping, the audit compares single nonempty title or description values after trimming their ends and applying case folding. It does not claim semantic equivalence. Similar wording remains separate, and multiple declarations on one page remain a page-level issue instead of becoming a cross-page group.

## Review canonical conflicts in context

Canonical analysis identifies declarations that need inspection without deciding what a search engine will select.

The audit flags missing, empty and repeated canonical elements. Different href strings on the same page form a conflict. Relative references, unsupported URL schemes and fragments are also review prompts. The tool does not resolve relative canonicals against an assumed redirected URL.

A canonical that points elsewhere can be intentional. The [Google canonicalization guide](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) describes canonical declarations as signals among other available signals. This inventory does not request a canonical target, inspect HTTP Link headers or predict indexing decisions.

Use the reported values to find the responsible template or CMS field. Confirm the intended URL strategy before making changes merely to reduce the number of findings.

## Capture authorized pages when the local report is familiar

Online capture needs Python 3.10+, the pinned SDK, your own Crawl API access and available credits.

The offline demo and tests were executed, including the actual installed SDK submitting a request and reading a stored reference from a fictional loopback HTTP service. Collection with a valid production credential has not been executed for this article.

Create an environment and install the collector dependency. These commands are for macOS and Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Edit [urls.txt](urls.txt) to name at most ten public pages you maintain or are authorized to collect. Export `NSTDATA_API_TOKEN` in the same terminal. A populated `.env` file is not loaded automatically.

The following command calls the live service and consumes credits. Its authenticated path remains unverified; start with one approved URL, then inspect the saved manifest and body before auditing:

```bash
python capture.py --urls urls.txt --out captures/first
python audit.py audit --manifest captures/first/manifest.json --out runs/first
```

The collector requests `rawData` with main-content filtering disabled, then saves returned bytes as HTML inputs. Raw data does not establish that post-load JavaScript mutations are present. If the page adds metadata through JavaScript, compare the returned bytes with the actual application state before relying on this inventory.

The [SDK usage guide](https://github.com/nstdata-ai/crawl-py/blob/main/docs/guide.md) documents content getters and references. The collector reads content while its client is open and records page failures without automatically creating replacement tasks. A saved body alone does not establish audit acceptance; the analyzer still checks the manifest.

## Keep the report usable during template changes

The JSON report is the detailed record, while the CSV and Markdown views support review.

CSV applies a limited apostrophe-prefix policy to common formula-like display strings. JSON preserves the extracted values for programmatic use. Import untrusted CSV content as text; the display policy is not a universal guarantee across spreadsheet programs.

Run the local checks after editing extraction or grouping rules:

```bash
python -m unittest discover -s tests -v
```

Install the SDK first to include its transport checks. Those checks use a fictional token and temporary loopback server, so they require local port permission but no cloud key. They do not establish authenticated collection.

Choose a new output directory for each run. The tool refuses to overwrite a prior report. Keep the source manifest and HTML with the report so later template changes can be compared with the observations that produced it.

## FAQ

**Q: Does an ok page have correct SEO?**

No. It passed this small set of declaration checks. Content relevance, crawlability, rendered state and search performance require separate evaluation.

**Q: Does a duplicate title prove the pages should be merged?**

No. It identifies equal normalized values in the supplied inventory. Inspect each page's purpose and URL strategy before choosing a remedy.

**Q: Why is a failed page not_checked?**

Its metadata was not accepted for inspection. A failed collection should not look like a page with no metadata issues.

**Q: Can the demo run without an API key or SDK?**

Yes. The parser and offline demo use the Python standard library. The SDK is needed for online capture and its transport tests.

**Q: Does the collector follow an entire website?**

No. It processes the explicit URL list sequentially, with a maximum of ten entries.

**Q: Can canonical declarations be changed automatically from this report?**

The report is intended for human review. It does not know which canonical arrangement is correct for your site.
