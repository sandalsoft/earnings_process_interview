# Reducto SE Solutioning Exercise: Plan

CONFIDENTIAL. Updated Sun Dec 6, 2026, about 9:25 PM ET, for Eric Nelson, after reading the two sample PDFs.
Nothing was sent and no one at Reducto was contacted. Account access (Studio, API key) was not touched.

Sources, cited inline as [Email], [Notion], [Docs], [Prior notes], [AMZN], [AAPL]:
- [Email] Desanka Aleksov to Eric, Josh Nkoy, Justin Ross, "Eric <> Reducto Virtual Panel Presentation", sent Dec 6, 2026 about 6:15 PM ET (Gmail thread 1a24da430cb03007). No attachments.
- [Notion] https://reductoai.notion.site/se-exercise plus its "Quarterly Earnings Analysis Brief" sub-page.
- [Docs] docs.reducto.ai (agent guide, quickstart, Extract, Studio, credit usage pages).
- [Prior notes] /workspace/next-role/opps/reducto/ (research.md, prep-josh.md, prep-elliot.md, interview brief).
- [AMZN] Amazon.com, Inc. Q4 2024 earnings release, dated February 6, 2025, quarter ended December 31, 2024. 13 pages. Local copy: `/workspace/next-role/opps/reducto/AMZN-Q4-2024-Earnings-Release.pdf`. Page numbers below are PDF pages.
- [AAPL] Apple Inc. Form 10-Q for the fiscal quarter ended June 29, 2024, Commission File 001-36743, signed August 1, 2024. 28 pages. Local copy: `/workspace/next-role/opps/reducto/AAPL-10-Q-Q3-2024-As-Filed.pdf`. Page numbers below are PDF pages (the footers use a different numbering; the income statement is footer page 1 and PDF page 4).

---

## 1. What the exercise is

### From Desanka's email [Email]
- Next step is a "panel presentation." Justin Ross handles logistics. No date, time, length, or panel roster is stated.
- No submission deadline is stated. Justin has not sent scheduling yet.
- Purpose, in her words: evaluate "technical and customer-facing SE skills," and let Eric evaluate whether the technology is "one you can get behind." They want SEs who "will evangelize it with passion."
- A new Studio environment named "EricNelsonReducti" was added to his Reducto account (she wrote "Reducti," a typo). It has 15,000 credits. She says it should be enough and to ask if he needs more.
- Josh Nkoy is copied as a resource for questions.
- She linked a video, "24 hrs inside Reducto," on YouTube: https://www.youtube.com/watch?v=rhCvNUAejVw.
- Format note: the email says "Virtual" panel. The Notion page says the deck will be shared "with Raunak and Adit on-site." These conflict. See questions.

### From the Notion page [Notion]
Scenario: Eric presents to a large financial institution that wants Reducto to automate tedious work analysts do by hand. They shared sample documents. Eric uses Studio and the API to build an initial version of the solution.

Time estimate Reducto gives: about 4 hours, "as long as you make use of AI coding tools."

The brief, "Quarterly Earnings Analysis Brief," is written as if from a Limited Partner tracking "portfolio companies and public comparables." It asks for a standardized extraction "from the company’s most recent quarterly earnings release" into an Excel workbook. The segment examples in the brief are Amazon's: North America, International, AWS.

Workbook sheets required: Financials, Segments, Cash Flow, Guidance, Notes. "Some basic graphs/charts" at Eric's discretion. Key business metrics are requested in the brief but have no named sheet.

Rules: clarity and consistency across periods; where data is disclosed as YoY change only, include both percent and actual value if derivable; no narrative or editorial commentary, "just the facts"; if data is missing from the source, it may be omitted.

Deliverables:
1. About 15 minute presentation reviewing the outputs, "as you would present to the LP."
2. A repo with the code and a 10 minute walkthrough.
3. A list of suggestions for improving the developer and user experience of Reducto's API and Studio.

---

## 2. What the two files actually are

They are not two filings from the same company. Do not combine them.

| File | Issuer | Document | Period | Pages | Size |
|---|---|---|---|---|---|
| AMZN-Q4-2024-Earnings-Release.pdf (Notion name) | Amazon.com, Inc. (NASDAQ: AMZN) | Q4 and full-year 2024 earnings release | Quarter and year ended December 31, 2024. Released February 6, 2025. | 13 | 350.4 KB |
| _10-Q-Q3-2024-As-Filed.pdf (Notion name) | Apple Inc. (NASDAQ: AAPL) | Form 10-Q, fiscal Q3 2024 | Fiscal quarter ended June 29, 2024. Filed August 1, 2024. | 28 | 325.6 KB |

This matters more than any single field. The brief's wording is singular ("the company") and its segment examples are Amazon's. The second attachment is an Apple 10-Q from a different fiscal calendar, six months earlier, with geographic segments (Americas, Europe, Greater China, Japan, Rest of Asia Pacific), not AWS. Ask Desanka whether that is intentional. See questions.

Until she answers, build as if it is intentional: a standardized LP pipeline that classifies issuer and document type, then fills the same workbook schema for each company. Produce two clearly labeled outputs (two workbooks, or one workbook with a Company field and a filter). Never blend Amazon and Apple figures, and never treat the Apple 10-Q as supporting detail for Amazon.

That reading also fits the brief's own language: "standardized extraction" for "portfolio companies and public comparables." Two issuers and two document types is a better test of an SE solution than a one-off Amazon extractor. If it was a materials mix-up, the same work still stands, and you can swap in an Amazon 10-Q later.

Total pages: 41. That is well within 15,000 credits, even with several Parse and Extract runs. Track usage anyway.

---

## 3. Field map (what is in each filing)

Figures below were read from the PDFs. Units are millions of USD unless noted. "Disclosed" means a labeled number in the source. "Derivable" means it can be computed from labeled numbers and must be flagged as derived. "Missing" means omit it, per the brief.

### Financials

| Field | Amazon Q4 / FY 2024 release | Apple fiscal Q3 2024 10-Q |
|---|---|---|
| Net sales, quarter and growth | Disclosed. Q4 net sales $187.8 billion, up 10% from $170.0 billion; +11% ex-FX after $0.9 billion unfavorable FX. FY $638.0 billion, up 11% from $574.8 billion; $2.3 billion unfavorable FX, still +11% ex-FX. Headline p1; statements in millions on p6 ($187,792 and $637,959). | Disclosed. Three months: $85,777 vs $81,797. MD&A p17 labels the change as 5%. Nine months: $296,105 vs $293,787, +1%. No full-year figures (this is not a year-end filing). |
| Operating income and margin | Op. income disclosed: Q4 $21.2 billion vs $13.2 billion; FY $68.6 billion vs $36.9 billion (p1; p6: $21,203 and $68,593). Q4 operating margin disclosed on p10: 11.3% of net sales (TTM 10.8%). | Op. income disclosed: $25,352 vs $22,998; nine months $93,625 vs $87,332 (p4). Margin is not labeled. Derivable: 25,352 / 85,777. Flag as derived. |
| Net income and EPS | Net income Q4 $20.0 billion, FY $59.2 billion (p1; p6: $20,004 and $59,248). Diluted EPS Q4 $1.86, FY $5.53 (p1 and p6). Basic EPS is on p6 only: Q4 $1.90, FY $5.66. Extract both. | Net income $21,448 vs $19,881; nine months $79,000 vs $74,039 (p4). Basic and diluted EPS both $1.40 for the quarter; nine months basic $5.13, diluted $5.11 (p4). Share counts are in thousands, unlike the dollar millions. |
| Operating cash flow | TTM $115.9 billion, up 36% from $84.9 billion (p2; p10: $115,877). Quarterly OCF also on the cash flow statement, p5: Q4 $45,636 vs $42,465. | Nine months only, p8: $91,443 vs $88,945. No quarterly cash flow statement. Do not invent a quarterly OCF. |
| Free cash flow | Stated, as TTM. Headline p2: $38.2 billion vs $36.8 billion. p10: $38,219. Footnote (3) on p10 defines FCF as cash flow from operations minus "Purchases of property and equipment, net of proceeds from sales and incentives." Two tighter FCF variants are also stated on p2 and p10. Quarterly FCF is not labeled; it can be derived from p5 if you need it, and must be flagged. | Not labeled. Nine-month FCF is derivable as OCF minus "Payments for acquisition of property, plant and equipment" ($91,443 minus $6,539). If you include it, flag it as derived and write the definition on Notes. Quarterly FCF cannot be derived from this filing. |
| CapEx and major investments | Purchases of property and equipment: Q4 $27,834, FY $82,999 (p5). Net of proceeds, TTM $77,658 (p10). Qualitative investment commentary on p2-3 (Trainium2, Project Rainier with Anthropic, new AWS Regions). | Nine-month payments for PPE $6,539 vs $8,796 (p8). No quarterly capex line. No large labeled capex program in this 10-Q. |

### Segments

| Field | Amazon | Apple |
|---|---|---|
| Segment model | North America, International, AWS (p1, p8, p11). | Geographic: Americas, Europe, Greater China, Japan, Rest of Asia Pacific (p15 note 11; YoY in MD&A p17). A second cut by product category is on p18 (iPhone, Mac, iPad, Wearables, Home and Accessories, Services). |
| Sales, YoY, op. income, margin, mix | All disclosed. Q4 sales: NA $115,586, International $43,420, AWS $28,786, consolidated $187,792 (p8). Q4 op. income: NA $9,256, International $1,315, AWS $10,632, consolidated $21,203. Mix on p8: 62%, 23%, 15%. YoY % on p8; ex-FX growth and margins on p11 (NA margin 8.0%, International 3.0%, AWS 36.9%). International was an operating loss of $419 in Q4 2023, a sign-change case. | Sales and YoY on p17: Americas $37,678 (+6%), Europe $21,884 (+8%), Greater China $14,728 (-7%), Japan $5,097 (+6%), Rest of Asia Pacific $6,390 (+13%). Segment operating income on p15: $15,209, $9,170, $5,562, $2,544, $2,610. Margins and mix are not labeled; derive and flag. Segment operating income does not equal consolidated operating income. See validation. |

### Cash Flow and Liquidity

| Field | Amazon | Apple |
|---|---|---|
| Cash flow highlights | Full statement, quarter and twelve months, p5. | Nine-month statement only, p8. |
| Debt repayments and leases | Q4: repayments of long-term debt $2,500; finance leases $333; financing obligations $422 (p5). FY figures also on p5. Long-term debt on the balance sheet, p9: $52,623 at December 31, 2024, vs $58,314 a year earlier. Long-term lease liabilities $78,277. | Nine-month repayments of term debt $7,400; commercial paper, net $2,985 (p8). Term debt carrying amount $98.3 billion at June 29, 2024 (p13, Note 7); current $12,114 plus non-current $86,196 on p6. No lease liability or lease-repayment table in this 10-Q. Liquidity section on p20 says contractual cash requirements "have not changed materially since the 2023 Form 10-K," except manufacturing purchase obligations of $38.4 billion. Omit leases; note the omission. |
| Cash and marketable securities | p9: cash and cash equivalents $78,779; marketable securities $22,423; sum $101,202 at December 31, 2024. | p6: cash and cash equivalents $25,565; current marketable securities $36,236; non-current marketable securities $91,240 at June 29, 2024. |

Cash identity trap (use this, do not "fix" it): Amazon's cash flow statement ends at $82,312 of "cash, cash equivalents, and restricted cash" (p5). The balance sheet line "Cash and cash equivalents" is $78,779 (p9). Apple's cash flow statement ends at $26,635 of "cash, cash equivalents and restricted cash" (p8). The balance sheet line is $25,565 (p6). The statements are not supposed to match. Cite both, and explain the restricted-cash difference on Notes.

### Forward Guidance

| Field | Amazon | Apple |
|---|---|---|
| Quantitative guidance | Yes, p3, "First Quarter 2025 Guidance," as of February 6, 2025. Net sales $151.0 to $155.5 billion, or growth of 5% to 9%. Operating income $14.0 to $18.0 billion, vs $15.3 billion in Q1 2024. | None in this 10-Q. Omit quantitative guidance. |
| FX, margins, investments | Guidance includes an unfavorable FX impact of approximately $2.1 billion, or 150 basis points, and a reminder that leap year added approximately $1.5 billion of net sales in Q1 2024. Assumes no additional acquisitions, restructurings, or legal settlements. | No quantitative FX guide. Qualitative FX commentary in MD&A p17 (unfavorable in Europe, Greater China, Japan, and Rest of Asia Pacific in the quarter). Dividend policy on p20: quarterly dividend $0.25 per share; "intends to increase its dividend on an annual basis," subject to the board. Put qualitative items on Guidance or Notes, labeled as commentary, not as a number. |

### Key business metrics

| Field | Amazon | Apple |
|---|---|---|
| Unit / volume KPIs | WW paid units, Y/Y growth 11% in Q4 (p12). No absolute unit count. Seller unit mix 62% of WW paid units (p12). WW shipping costs $28,549, up 4% (p12). Category net sales on p12 (Online stores, Physical stores, Third-party seller services, Advertising, Subscription, AWS, Other). Employees 1,556,000, up 2% (p12). | No unit volumes, no employee counts, no customer counts. Product-category net sales on p18 are the operational KPIs that are present: iPhone $39,296 (-1%), Mac $7,009 (+2%), iPad $7,162 (+24%), Wearables, Home and Accessories $8,097 (-2%), Services $24,213 (+14%). |
| Stock-based compensation | Q4 $4,995 vs $6,319, down 21% (p5 and p12). FY $22,011 vs $24,023 (p5). | Quarter $2,869 vs $2,617; nine months $8,830 vs $8,208 (p14, Note 9). |
| Notable wins / partnerships (qualitative OK) | p2-3: AWS agreements with the U.S. Army, Intuit, PayPal, and others; Trainium2; Amazon Nova; Project Rainier with Anthropic; new AWS Regions in Thailand and Mexico; Prime delivery speed; etc. | Services growth "due primarily to higher net sales from advertising, the App Store and cloud services" (p18). Share repurchases of $26.0 billion in the quarter and dividends of $3.9 billion (p20). Greater China sales down 7% (p17). |

Default placement for key business metrics, unless Desanka says otherwise: a clearly labeled section at the bottom of Financials, so the five named sheets still match the brief. Product-category sales for Apple can live there, or as a second block on Segments, clearly marked as a category cut rather than the reportable segments.

---

## 4. Parsing traps and demo beats

Tricky spots for Parse and Extract:
- Amazon p10-12: dense six-quarter supplemental tables, with quarterly columns, TTM rows, and a far-right "Y/Y % Change" column. It is easy to pick TTM when you wanted the quarter, or to read the Change column as a period value.
- Amazon has three FCF definitions, with footnotes that run off the bottom of p10. Use the headline definition (footnote 3) and keep the other two as optional lines, labeled.
- Headline billions vs statement millions (Amazon p1 "$187.8 billion" vs p6 $187,792). Prefer statement millions in the workbook; show the rounded headline as a citation, not as a second source of truth.
- International operating income changes sign: loss of $419 in Q4 2023 to income of $1,315 in Q4 2024 (p8). Parentheses and signs will trip a sloppy extract.
- FX-adjusted growth vs as-reported growth, on both p1 and p11.
- Apple tables are four columns wide (three months and nine months, two years). Share counts are in thousands; money is in millions (p4).
- Apple fiscal Q3 ended June 29, 2024, which is not calendar Q3. Label it "fiscal Q3 2024" every time.
- Apple reportable-segment operating income does not roll to consolidated operating income.

Demo beats (build the talk track around these):
1. Discovery: the packet contains two issuers and two document types. You classified them and used one schema, rather than forcing Amazon's segment names onto Apple, or treating the 10-Q as Amazon support.
2. Citation: click a workbook cell back to Amazon p6 (statement) and, separately, to the p1 headline, and show you used the statement figure.
3. FCF check that passes: Amazon TTM FCF $38,219 equals TTM operating cash flow $115,877 minus net purchases of property and equipment $77,658 (p10, footnote 3).
4. A "mismatch" you should not quietly fix: Amazon (and Apple) cash on the cash flow statement includes restricted cash and does not equal the balance-sheet cash line. Show both, with the explanation on Notes.
5. A check that would fail if you were naive: Apple segment operating income sums to $35,095, not to consolidated operating income of $25,352. The reconciling items are research and development $8,006 and other corporate expenses, net $1,737 (p15). $35,095 - $8,006 - $1,737 = $25,352. Put a reconciling row on the Segments sheet.
6. Sign handling: Amazon International from loss to profit.
7. Guidance: Amazon Q1 2025 ranges on p3, including the $2.1 billion FX caveat and the leap-year reminder. Then: Apple's 10-Q has no quantitative guidance, so those cells are omitted, per the brief.
8. What you left out, and why: Apple quarterly OCF and FCF, Apple leases, Apple full-year totals, Apple unit and employee counts.

---

## 5. Reducto facts the plan relies on [Docs unless noted]
- Studio (studio.reducto.ai): build Parse, Extract, Split, Edit pipelines without code, generate schemas from plain English, compare runs, then deploy a pipeline behind the API. API keys are created under "API Keys."
- Fastest API path: Python SDK (`from reducto import Reducto`, reads `REDUCTO_API_KEY`), CLI, or REST at `POST https://platform.reducto.ai/parse`. Set `settings.model` to `"r-1"` explicitly.
- Starting December 7, 2026, Parse defaults to r-1, and `"legacy"` keeps the old model. Pin the model in code so results do not shift between the build and the panel.
- Extract runs Parse internally, so Extract can only return what Parse saw. Field names and descriptions drive accuracy; location hints help ("Amazon p6, consolidated statements of operations"; "Apple PDF p15, Note 11 segment table").
- Chaining: Extract and Split accept `jobid://` inputs, so one parse can feed many extracts without re-parsing. Eric already used this in reducto-bench [Prior notes].
- Citations (`settings.citations.enabled`) return page, bounding box, and source text per value. The docs say citations are mutually exclusive with chunking in Extract.
- `settings.deep_extract` is the higher-accuracy mode for long or array-heavy extractions. Use it if the six-quarter Amazon tables or Apple's four-column tables drop cells. Compare against standard Extract and keep the cheaper one if they match.
- Classify is now core, not optional: issuer (Amazon vs Apple) and document type (earnings release vs 10-Q).
- Split can locate statement sections by page (useful on the 28-page 10-Q). Use it only if it helps.
- List pricing: Parse r-1 $10 per 1,000 pages, Extract $20 per 1,000 pages (parse included), Deep Extract $40 per 1,000 pages, Split $20, Classify $7.50. Dense extractions over 100 fields per page may add a surcharge. 41 pages is a small spend relative to 15,000 credits.
- Security talking points (from [Prior notes] research.md, verify before the panel): SOC 2 Type II, SaaS on AWS, Hybrid VPC option.

---

## 6. What Eric should create

Five artifacts. The first three are the explicit deliverables; the last two make the presentation land.

| # | Artifact | Purpose | Target time |
|---|---|---|---|
| A | Python repo: a reusable pipeline that classifies each PDF, parses once, extracts into a company-agnostic schema, validates, and writes Excel | The solution | about 4 to 4.5 hours |
| B | Excel output in the required sheet layout, one file per issuer or one file with a Company field: Financials, Segments, Cash Flow, Guidance, Notes, plus charts | The LP brief | included in A |
| C | DX/UX suggestions list (markdown in the repo) | Required deliverable | about 45 min, collected while building |
| D | 15 minute deck, about 10 to 12 slides | The customer-facing presentation | about 1.5 hours |
| E | Walkthrough plan (or recording) for the 10 minute repo tour, plus a one page rehearsal sheet | Required deliverable | about 1 hour with rehearsal |

Realistic total: about 7.5 to 8 hours. Reducto's 4 hour estimate covers the build; the deck, DX list, rehearsal, and the second issuer are on top. This is my estimate, not a number from Reducto.

### Architecture
```
PDFs -> upload -> Classify (issuer + doc type) -> Parse r-1 (once per file, keep job_id)
     -> Extract x N company-agnostic schemas via jobid:// (citations on)
     -> Validate (within-document arithmetic; never cross-company)
     -> Excel writer (openpyxl or xlsxwriter, native charts)
     -> workbook(s) + validation report + run log
```
Studio is for exploration and schema iteration. The API is the repeatable version. Show both: "Studio to prove it, API to scale it."

Suggested stack: Python 3.12, `reducto` SDK, `pydantic` for schemas, `openpyxl` or `xlsxwriter`, `pytest` with fixtures and no live API calls, `.env` for the key, a hard spend cap, `uv` or a Makefile. Use a coding agent for scaffolding, and read every diff. Borrow patterns from reducto-bench (github.com/sandalsoft/reducto-research-app) [Prior notes], but write this repo fresh.

Schema rules:
- Every numeric row needs: company, ticker, document_type, period_end, period_label (for example "Q4 2024" vs "fiscal Q3 2024"), unit, source file, page, citation, and a derived flag.
- Segments are an array of `{name, net_sales, yoy_pct, operating_income, ...}`, not hard-coded North America / AWS fields. Apple will break a hard-coded Amazon schema.
- FCF carries its definition text, because Amazon states one and Apple does not.
- Guidance is a range object (low, high, mid optional) plus caveat strings (FX, leap year). Empty is allowed.
- Prefer statement-table millions over headline billions.

---

## 7. Build order

### Step 0: Access and setup (15 min)
1. Log into studio.reducto.ai, switch to EricNelsonReducti, confirm 15,000 credits, create an API key, store it in `.env`. Never paste the key into chat, the deck, or the repo.
2. The two PDFs are already saved under `/workspace/next-role/opps/reducto/`. Page counts: Amazon 13, Apple 28.
3. Skeleton repo: `src/`, `schemas/`, `tests/`, `out/`, `README.md`, `DX_NOTES.md`.

### Step 1: Explore in Studio (30 to 40 min)
1. Run Parse (r-1) on both PDFs. Inspect the Amazon income statement (p6), segment table (p8), cash flow (p5), supplemental six-quarter tables (p10-12), and guidance (p3). Inspect the Apple income statement (p4), cash flow (p8), Note 11 (p15), and MD&A (p17-20).
2. Run Classify for issuer and document type.
3. Optionally run Split on the 28-page 10-Q to locate statements, notes, and MD&A.
4. Confirm table quality on the dense Amazon supplemental pages and Apple's four-column statements. Try `formatting.table_output_format` if cells smear.

### Step 2: Schemas and extraction (60 to 90 min)
1. One schema per sheet area, company-agnostic, with the metadata fields above.
2. Use Studio's schema Generate for a first pass, then export to code.
3. Parse once per file, then Extract with `jobid://`, citations on.
4. Compare standard Extract vs Deep Extract on Amazon p10-12 and Apple p15/p17. Keep the cheaper one if the output matches; note the comparison for the deck.
5. For Amazon guidance, extract low and high as numbers plus the FX and leap-year caveats as strings, with citations.

### Step 3: Validation layer (45 min)
Run these within each company. Never validate Amazon against Apple.

Amazon checks:
- NA + International + AWS net sales = consolidated net sales. Q4: 115,586 + 43,420 + 28,786 = 187,792 (p8).
- Segment operating income sums to consolidated operating income. Q4: 9,256 + 1,315 + 10,632 = 21,203 (p8).
- Mix sums to 100% (p8).
- Operating margin: 21,203 / 187,792 = 11.3%, matching p10.
- TTM FCF: 115,877 - 77,658 = 38,219 (p10, footnote 3).
- YoY percent vs prior-year actual, when both are disclosed.
- Headline rounded billions vs statement millions: treat a rounding difference as expected, not as a fail.
- Cash on the cash flow statement ($82,312, p5) vs cash on the balance sheet ($78,779, p9): flag as explained, not as a fail.

Apple checks:
- Segment net sales sum to consolidated. Q3: 37,678 + 21,884 + 14,728 + 5,097 + 6,390 = 85,777 (p15/p17).
- Product-category sales also sum to 85,777 (p18).
- Segment operating income will not equal $25,352. Require a reconciling row: 35,095 - 8,006 - 1,737 = 25,352 (p15). A naive total should fail this check.
- Sales growth: (85,777 - 81,797) / 81,797 = 5%, matching MD&A p17.
- Term debt current plus non-current, $12,114 + $86,196 = $98,310, agrees with Note 7's $98.3 billion (p6, p13).
- Cash flow ending cash ($26,635, p8) vs balance-sheet cash ($25,565, p6): flag as explained, not as a fail.
- Operating margin, mix, and any nine-month FCF: compute, flag as derived.

Never silently fix a mismatch. Write a pass / fail / explained report.

### Step 4: Excel workbook (45 to 60 min)
1. Sheets named exactly as in the brief: Financials, Segments, Cash Flow, Guidance, Notes. Key business metrics at the bottom of Financials unless told otherwise.
2. Columns: Company, Metric, Period, Value, Unit, YoY %, YoY amount, Source, Page, Derived flag. Citations should be clickable or at least copyable so you can jump back to the PDF in the demo.
3. Charts, one company at a time: quarterly (and, for Amazon, full-year) net sales; segment revenue mix; segment operating income and margin; operating cash flow vs FCF vs capex where the figures exist. Four to five charts is enough. Do not chart Amazon against Apple as if they were one time series.
4. Facts only in the file. Insights go in the deck.
5. Notes sheet: sources, period conventions, FCF definition used, restricted-cash explanation, Apple segment reconciling items, derived formulas, and a list of omitted fields with the reason (for example, "Apple quarterly FCF: not disclosed and not derivable from this 10-Q").

### Step 5: Tests, README, polish (30 min)
1. Tests for schema parsing, the validation rules above (including the Apple reconciling items and the Amazon FCF identity), and the workbook writer, using saved fixture JSON. No live API calls.
2. README: setup, run command, architecture, cost per run, limitations.
3. Re-run clean end to end once and record the credits used. That number goes in the deck.

### Step 6: Deck (90 min), see section 8
### Step 7: DX/UX list (finish, 20 min), see section 10
### Step 8: Walkthrough rehearsal (60 min), see section 9

---

## 8. Presentation: storyline and talk track (15 min, as to the LP)

Present as the SE advising the customer, not as a features tour. Lead with discovery, business framing, and a path to production [Prior notes].

| Min | Slide | Content |
|---|---|---|
| 0 to 1 | 1. Framing | Analysts re-key filings every quarter, which is slow and hard to audit. You built a first version of a standardized brief. The sample packet has two issuers and two document types; you treated that as the job, not as a snag. |
| 1 to 3 | 2. What I heard / assumptions | You did not get a live discovery call. State assumptions (coverage universe, cadence, who uses the output, what breaks today) and mark them as assumptions. Walk through the Amazon vs Apple finding and what you did about it. Have 5 or 6 discovery questions you would ask on a real call. |
| 3 to 5 | 3. Solution architecture | Classify, parse once, extract many, validate, write Excel. Why citations. Why the schema is company-agnostic. Studio for iteration, API for production. |
| 5 to 10 | 4 to 7. Output walkthrough | Open the workbook live (recording as backup). One screen per sheet, Amazon first, then show the same sheet on Apple so the schema is obviously reused. Click a citation back to the PDF. Hit the FCF check, the restricted-cash explanation, and the Apple segment reconciling row. |
| 10 to 12 | 8. Accuracy and trust | Validation results: passed, failed, explained. Standard vs Deep Extract comparison. What a human reviews in a pilot. |
| 12 to 14 | 9. Business value | ROI as a formula, not invented numbers: analysts x hours per filing x filings per quarter x loaded cost, versus list cost per filing (pages x $20 per 1,000 for Extract, parse included, at list; real pricing differs by contract) plus the run cost you measured. Fill with their numbers on the real call. |
| 14 to 15 | 10. Path to production and next step | Pilot: 3 to 5 of their documents, agreed success criteria, decision date, security review started early, mutual action plan. Async and webhooks, batch queue for backlog, deployment options. Close with the ask. |

Objection prep (keep these out of the main 15 minutes):
1. "How do we trust numbers an LLM extracted?" Citations, reconciliation checks, human review of flags, a pilot on their documents with agreed criteria. Show the Apple segment check and the Amazon FCF identity.
2. "Our data is sensitive and regulated." Security posture and deployment options from Reducto docs (SOC 2 Type II, Hybrid VPC); start the risk review before the pilot.
3. "Why not build this with a general LLM or a cloud OCR?" Desanka noted deals are becoming build-versus-buy on price [Prior notes]. Offer a bake-off on their documents, and count the maintenance cost of DIY parsing, including issuer-specific footnotes like these.
4. "What does this cost at scale?" Per-page list pricing, batch discount, and the measured cost of this run. Contract pricing is for Elliot's side.
5. "What happens when the format changes, or when the next filing is a different issuer?" This packet is that case. Semantic schema plus validation is the answer; a hard-coded Amazon extractor would have failed on Apple.
6. "Our analysts will resist." Position it as removing re-keying, with them reviewing flagged items (restricted cash, reconciling items, omitted fields).

---

## 9. 10 minute repo walkthrough outline
1. 1 min: README and the one-command run.
2. 2 min: architecture, Classify, and the Parse-once, Extract-many pattern with `jobid://`.
3. 2 min: the company-agnostic schema, and why segments are an array.
4. 2 min: validation rules, especially Amazon FCF and the Apple segment reconciliation.
5. 1 min: workbook writer and charts.
6. 1 min: tests, spend cap, key handling.
7. 1 min: what you would do next (more filings, a deployed Studio pipeline, webhooks, a human review queue).

Rehearse with a timer. Have a backup recording of the run in case the API is slow.

---

## 10. DX/UX suggestions list
Keep a running `DX_NOTES.md` while building. Aim for 8 to 12 items, each with: what happened, why it matters to a customer, suggested fix, severity. Verify each item in Studio or the API before you present it. Do not present claims that come only from reading the docs.

Starting hypotheses to test against these two files:
- Parameter naming differs across endpoints (`input` on most, `document_url` on Edit).
- Citations cannot be combined with chunking in Extract; check how clear the error is.
- `array_extract` is deprecated in favor of `deep_extract`; check whether old names still show in Studio.
- Parse default switches to r-1 on Dec 7, 2026; check how clearly Studio and the SDK communicate model choice.
- Whether Studio shows a credit estimate before a dense extract (Amazon p10-12 is a good test).
- Whether Studio exports a schema or pipeline directly to working code.
- Job and credit visibility per job, per key, and per environment.
- Table quality on wide, multi-period financial statements and on footnotes that sit under those tables.
- Classify quality on "earnings release vs 10-Q" and on issuer identification.

---

## 11. Risks and pitfalls
- Treating the Apple 10-Q as Amazon supporting detail. The original plan assumed that. It is wrong. Do not mix the two companies.
- Hard-coding Amazon segment names. The schema has to accept Apple's geographic segments, and Apple's category cut as a separate block.
- Mixing periods or calendars. Amazon is calendar Q4 and FY 2024, ended December 31, 2024. Apple is fiscal Q3 2024, ended June 29, 2024, with year-to-date as nine months, not a full year.
- Using TTM FCF as if it were a quarterly figure, or inventing a quarterly Apple FCF.
- Quietly "fixing" restricted cash so the cash flow statement equals the balance sheet. That is a wrong fix.
- Picking the wrong column in Amazon's six-quarter supplemental tables.
- Rounding: use statement millions in the workbook.
- Units and share-count scales, especially on Apple p4.
- Scope creep: two issuers is already enough. Do not build a UI, and do not add a third document.
- Parse default changes Dec 7: pin `r-1`.
- Secrets: API key in `.env`, `.env` in `.gitignore`, check git history before sharing the repo.
- Tone: Desanka wants evangelism with passion. Show you want to make Reducto the standard. Do not oversell what you did not test.
- Do not describe Mythos or other past work beyond what is true. This exercise does not need it. reducto-bench is the closer proof point.
- Remote / in-person: if the panel is virtual, do not volunteer the topic; if asked, answer briefly.

---

## 12. Timeline
No deadline or panel date is known. Justin will send logistics. This sequence fits about 3 working days of part-time effort. Adjust once the date arrives.

| When | Work |
|---|---|
| Sun Dec 6 (tonight) | Read this update. Send the clarifying questions, especially the Apple-issuer question. Log into Studio, confirm credits. Watch the "24 hrs inside Reducto" video when convenient. |
| Mon Dec 7 | Steps 0 to 2: setup, Studio exploration, schemas, first extraction on both files. Start DX notes. (Parse default flips to r-1 this day; pin it.) |
| Tue Dec 8 | Steps 3 to 5: validation, workbooks, charts, tests, README. Clean end-to-end run. |
| Wed Dec 9 | Deck, ROI slide, objection prep, finish DX list. |
| Thu Dec 10 | Full dry run: 15 minute presentation plus 10 minute walkthrough, timed. Fix issues. Optional: ask Josh for 15 minutes of feedback if allowed. |
| Panel date | Final run the night before. Re-run the pipeline once. Have backups (recording, saved workbooks). |

If Justin gives a date earlier than Thursday, compress: skip Split, skip the Deep Extract comparison if standard Extract is already clean, and keep validation.

---

## 13. Questions to ask (only those that change preparation)

To Justin (logistics):
1. What is the panel date and time, how long is it, and when are the repo and deck due?
2. Who is on the panel? The Notion page mentions sharing with Raunak and Adit "on-site," while the email calls it a "Virtual Panel." Is it virtual or in person?
3. How should I deliver the repo and workbook (GitHub invite, zip, shared link), and is a private repo fine?

To Desanka (content), cc Josh:
4. The second file, `_10-Q-Q3-2024-As-Filed.pdf`, is Apple Inc.'s Form 10-Q for the fiscal quarter ended June 29, 2024, not an Amazon 10-Q. The brief reads as one company and uses Amazon segment examples (North America, International, AWS). Was Apple included on purpose, as a second issuer and a second document type for a standardized LP pipeline? Or should I expect an Amazon 10-Q instead? If it is intentional, should I produce one workbook or two, in the same schema? I will not combine the two companies' figures.
5. The brief names five sheets but also asks for key business metrics and qualitative items. Should those go inside an existing sheet, or may I add a sheet?
6. Who should I treat the audience as: an LP's finance team, a technical team, or Reducto leadership evaluating me? Should I include ROI numbers, and may I assume volumes (companies covered, filings per quarter), or will you supply them?
7. Is the 10 minute repo walkthrough live on the call, or a recording I send ahead? Is the 15 minute presentation followed by Q&A, and how long?
8. For the DX/UX list, what format and depth do you want (short bullets or detailed write-ups)? Any areas you most want feedback on (Studio, API, docs, pricing visibility)?

Dropped after reading the files: whether the Q4 release is the primary source and the 10-Q is supporting detail; whether to pull in prior-quarter documents. The two files are different issuers, and the brief already says to use the sample documents and to omit missing data.

Not worth asking: how to use Reducto; which tools to use; whether 15,000 credits is enough (41 pages is a small spend; ask only if a run fails); whether to invent Apple quarterly FCF or quantitative guidance (the brief already says to omit missing data).

---

## 14. Open items
- Did not log into Studio or call the Reducto API, so no live Parse/Extract behavior is verified. DX hypotheses are from the docs only until tested.
- Waiting on Justin for logistics and on Desanka for the Apple-issuer question.
- Page-level text extracts used for this review are in `/workspace/next-role/opps/reducto/doc-extract/`.
