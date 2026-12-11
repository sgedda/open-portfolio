# Compliance notes – publishing Open Portfolio (Sweden / EU)

**Status: working notes by an AI, not legal advice.** Sources below were checked on 2026-12-10; before launch, a Swedish lawyer or compliance adviser should read the final site text. Items marked **[TO CONFIRM]** need a decision or fact from Sebastian.

## 1. Why this matters even for a fictional portfolio

The portfolio trades paper money, but the *public site* will say things like "we buy X because of Y". That can fall under the EU market-abuse rules on **investment recommendations**.

**Regulation (EU) No 596/2014 (MAR), Article 20(1):** persons who *produce or disseminate* investment recommendations **or other information recommending or suggesting an investment strategy** must take reasonable care that the information is **objectively presented**, and must **disclose their interests or indicate conflicts of interest** concerning the financial instruments the information relates to.
(Source: MAR Art. 20; text checked via legislation.gov.uk copy of the Article and the Finansinspektionen page below.)

**Scope point that matters here:** per Finansinspektionen (FI), the rules cover information "intended for distribution channels or for the public" and **apply to everyone who produces or spreads recommendations, not only professionals** (FI page "Investeringsrekommendationer"; ESMA's 2024 statement on recommendations on social media, summarised by FI on 2024-02-07, says you do not need to be a financial-sector professional to be covered). A public website is a distribution channel. Whether an explicitly fictional, educational model portfolio is an "investment strategy recommendation" is a question of judgement; the cautious approach (assumed here) is to **comply as if it were**, which costs little and also protects Sebastian reputationally.

**Delegated Regulation (EU) 2016/958** (technical arrangements) – main duties for a non-professional producer, as read from EUR-Lex:
| Article | Duty | How the site meets it |
|---|---|---|
| Art. 2(1) | State clearly and prominently the **identity** of the producer, incl. name and job title of the natural persons involved (and any legal person they act for) | Footer + "About" box: Sebastian Gedda (Stockholm) as responsible person; AI agent named as co-producer **[TO CONFIRM: job title / capacity to display, e.g. "software professional, private individual"]** |
| Art. 2(3) | If subject to a code of conduct, refer to it | None applies; state "no code of conduct" or reference the voluntary principles in the rulebook |
| Art. 3(1)(a) | **Facts clearly distinguished** from interpretations, estimates, opinions | Prices/ledgers are labelled "data"; theses and forecasts are labelled "opinion" |
| Art. 3(1)(b)-(c) | Material **sources** indicated; unreliable sources flagged | Every chart/table has a source line (Yahoo Finance, justETF, issuers) and fetch time |
| Art. 3(1)(d) | Projections, forecasts and price targets clearly labelled with assumptions | The "~2× the benchmark" goal is labelled as an *aspiration*, not a forecast; no price targets published |
| Art. 3(1)(e) | **Date and time** the recommendation was completed clearly indicated | Every page and every trade shows "prices as of <date, time, Europe/Stockholm>" and "text last updated" |
| Art. 3(3) | Be able to substantiate to the authority on request | Rulebook + ledgers in git |
| Art. 5(1) | Disclose all relationships and circumstances that may impair objectivity, incl. interests/conflicts concerning the instruments | See §4 |
| Art. 5(3) | For natural persons, also interests of **closely associated persons** | Include in the statement in §4 **[TO CONFIRM]** |

**Market manipulation (MAR Art. 12/15):** disseminating information that gives false or misleading signals, or "scalping" (taking a position, then recommending it without disclosing the conflict) is prohibited. Practical consequences: (a) never trade a real position in an instrument shortly *before* publishing it on the site; (b) publish new trades **with** the reason, at the same time for everyone; (c) never delete or rewrite past calls (already a rule: append-only ledger).

**Who supervises:** Finansinspektionen (FI). Swedish national provisions complementing MAR (including sanctions) exist, e.g. lag (2016:1307) om straff för marknadsmissbruk på värdepappersmarknaden – **[exact reference and current content to be verified by a lawyer]**.

**Other notes (to check with a lawyer, not researched in depth here):**
* **MiFID II "investment advice"** requires a *personal recommendation* to a specific person; a generic public website is not that, but never answer visitors' personal questions ("should I buy this?").
* **Marketing / consumer law (Marknadsföringslagen)** – no misleading claims, no performance promises, no "guaranteed" language; the "2×" is an aim.
* **Bitcoin:** exchange-traded Bitcoin products are, as far as I understand, treated as financial instruments (MiCA is meant to cover crypto-assets that are *not* financial instruments) – **[confirm with a lawyer]** – and they are high-risk; keep the risk warning prominent.
* **Performance presentation:** it is a *simulation* (hypothetical results). State: "hypothetical performance has inherent limitations; no costs/taxes beyond the stated 0.10 % per trade are modelled".
* **AI-generated content (EU AI Act, Regulation (EU) 2024/1689, Art. 50 transparency duties)**: disclose AI generation clearly; the exact applicability to this site should be confirmed.
* **GDPR / cookies:** if analytics are used (Cloudflare Web Analytics is cookieless but check settings) add a short privacy note; no accounts, no comment forms in v1.
* **Data licensing:** Yahoo Finance data is an unofficial source and its terms restrict redistribution; for a public site use derived numbers only or switch to a licensed/official source (changelog entry if changed).
* **Trademarks/logos:** do not use issuer logos (iShares, VanEck, etc.) without permission; ticker/ISIN text is fine.

## 2. Disclosures to show on **every** page (footer or sticky banner)

1. **Fictional / paper money** – no real money is invested; no real trades.
2. **Educational purpose** – not investment advice, not a personal recommendation, not an offer or solicitation.
3. **AI-generated** – analysis and text are produced by an AI agent on behalf of the named author; errors are possible.
4. **Author identity** – Sebastian Gedda, Stockholm **[job title/capacity TO CONFIRM]**, with the AI agent as co-producer. Contact: **[TO CONFIRM email]**.
5. **Interests / conflicts** – see §4 text.
6. **Hypothetical performance** – simulated results, past results are no guide to the future, may be negative, 2× the benchmark is an aim not a forecast.
7. **Date/time of prices and text** – "Prices: <source>, fetched <YYYY-MM-DD HH:MM Europe/Stockholm>; text last updated <date>".
8. **Sources** – list of data sources, clearly marked as third-party and possibly delayed/inaccurate.
9. **Risk warning** – capital at risk; some holdings (Bitcoin, thematic funds) can lose most of their value.
10. **Link to rulebook, changelog and full disclaimer** (`/disclaimer`).

## 3. Proposed disclaimer text (draft)

### English (short, for the banner)
> **Open Portfolio is a fictional, paper-money portfolio for educational purposes only. It is not investment advice, a recommendation, or an offer to buy or sell any financial instrument. Content is produced by an AI agent on behalf of Sebastian Gedda (Stockholm). All performance is hypothetical and simulated; past performance is no guide to future results and you can lose money investing. Prices: <source>, <date time Europe/Stockholm>.**

### English (full, on `/disclaimer`)
> Open Portfolio is an educational experiment. The portfolio is fictional: no real money is invested, no real orders are placed, and the results are simulated using publicly available prices. Nothing on this site is investment advice, a personal recommendation, or an invitation to buy, sell or hold any financial instrument, and it takes no account of any reader's objectives, finances or needs. Do your own research and speak to a licensed adviser before investing.
>
> The analysis and text are generated by an AI agent working for, and published under the responsibility of, Sebastian Gedda, Stockholm, Sweden. They may contain errors, omissions or out-of-date information. Facts (prices, fund data) are labelled with their source and time; opinions and the "theses" are the author's/AI's views, not facts. The stated aim of beating the MSCI ACWI by a wide margin is an aspiration, not a forecast or a promise.
>
> Hypothetical performance has inherent limitations. The simulation assumes fills at closing prices, a notional trading cost of 0.10 % per trade and no taxes. Actual investors would experience different results.
>
> Interests and conflicts: **[final wording in §4]**. The rules of the portfolio can change only through the public changelog; past entries are never edited.

### Svenska (kort, för bannern)
> **Open Portfolio är en fiktiv portfölj med låtsaspengar, enbart i utbildningssyfte. Innehållet är inte investeringsrådgivning, ingen rekommendation och inget erbjudande att köpa eller sälja finansiella instrument. Innehållet produceras av en AI-agent för Sebastian Gedda (Stockholm). Alla resultat är hypotetiska och simulerade; historisk avkastning är ingen garanti för framtida avkastning och du kan förlora pengar på att investera. Kurser: <källa>, <datum tid, svensk tid>.**

### Svenska (full text, på `/disclaimer`)
> Open Portfolio är ett utbildningsexperiment. Portföljen är fiktiv: inga riktiga pengar investeras, inga riktiga order läggs och resultaten är simulerade med offentligt tillgängliga kurser. Inget på den här webbplatsen är investeringsrådgivning, personlig rekommendation eller uppmaning att köpa, sälja eller behålla något finansiellt instrument, och det tar inte hänsyn till någon läsares mål, ekonomi eller behov. Gör din egen research och prata med en auktoriserad rådgivare innan du investerar.
>
> Analyser och text genereras av en AI-agent som arbetar för, och publiceras under ansvar av, Sebastian Gedda, Stockholm. De kan innehålla fel, utelämnanden eller föråldrad information. Fakta (kurser, fonduppgifter) anges med källa och tidpunkt; åsikter och "teser" är författarens/AI:ns bedömningar och inte fakta. Målet att slå MSCI ACWI med god marginal är en ambition, inte en prognos eller ett löfte.
>
> Hypotetisk avkastning har inbyggda begränsningar. Simuleringen förutsätter affärer till stängningskurs, en schablonkostnad på 0,10 % per affär och ingen skatt. Verkliga investerare skulle få annat utfall.
>
> Intressen och intressekonflikter: **[slutlig text enligt §4]**. Portföljens regler kan endast ändras genom den offentliga ändringsloggen; tidigare poster ändras aldrig.

## 4. Interest / conflict statement (**decided 2026-12-10: Version B**)

MAR Art. 20 and Delegated Reg. 2016/958 Art. 5 require disclosure of interests that could impair objectivity, including those of **closely associated persons** (Art. 5(3)). Sebastian chose **Version B**: he may hold similar instruments. This repository deliberately contains no information about his real holdings, and none may be added.

**Text to publish (EN):** "The author or closely associated persons may hold positions, including through broad funds, in instruments of the type discussed on this site. These holdings are not published here. Trades on the site are never made in advance of publication, and the author will not trade in a listed instrument in the 24 hours before publishing a new trade in it. There is no sponsorship, no affiliate link and no paid placement."
**Swedish version:** to be translated with the rest of the disclaimer and read by a lawyer before launch.

* Any future change goes into the changelog. The statement must stay true; if Sebastian's position changes (e.g. no longer holds anything similar), the text is updated by changelog entry.
* Applies to the new instruments too (e.g. the uranium, grid, data-centre, small-cap value and Europe/Japan funds): the statement is generic ("instruments of the type discussed"), so no list of holdings is needed.

## 5. Operational practices to adopt
* Pre-publication rule: no real-money trade in a listed instrument by the author within 24 h before the site publishes a new trade in it (tie to the Version B text, now approved).
* Publish every trade at the same moment (daily batch after Xetra close), never selectively.
* Keep the "text last updated" and "prices as of" timestamps in the page template so they cannot be forgotten.
* Do not respond to individual visitors with personal recommendations; the contact address is for corrections only.
* Review this page and the disclaimer text yearly (changelog entry).

## 6. Sources used
* MAR Art. 20: https://www.legislation.gov.uk/eur/2014/596/article/20 (identical EU text; EUR-Lex has the in-force EU version)
* Commission Delegated Regulation (EU) 2016/958 (Arts. 2, 3, 5): https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0958
* Finansinspektionen, "Investeringsrekommendationer": https://www.fi.se/sv/regler/hitta-regler/investerare/investeringsrekommendationer/ and English page https://www.fi.se/en/rules/find-rules/investors/investment-recommendations/
* FI news 2024-02-07 on ESMA's statement on investment recommendations on social media: https://www.fi.se/sv/publicerat/nyheter/2024/esma-upplyser-om-krav-vid-investeringsrekommendationer-i-sociala-medier/

## 7. Added in v2 (2026-12-10) – data and wording flags
* **Valuation data licensing:** Research Affiliates CAPE data is republished by Portfolio Lab and Siblis; Shiller's file has no explicit licence text. Publish derived readings only (percentile, band, dial), cite the sources, do not republish the raw tables; confirm before launch.
* **Cboe VIX history** is a public file on Cboe's site; we use daily closes for a rule and publish only the derived signal; check Cboe's terms for redistribution before showing the series itself.
* **New instruments:** the uranium/nuclear fund (NUKL), smart-grid fund (GRID), data-centre fund (VPN) and the small-cap value funds are standard UCITS ETFs; the Bitcoin ETP remains the only non-UCITS instrument. AVWS is actively managed ("Avantis"): say so on the universe page.
* **Crash playbook page:** must carry the same disclaimer; it states mechanical rules and a stated convention (beta = 1), not predictions.
* The identification of the project name (Open Portfolio) and domain (openportfolio.se) is an approved idea; trademark and registration were not checked/done.
