# Technical Report: Scopus Data Acquisition, Classification, and Relevance-Scoring Methodology for Ceria-Supported Metal Cluster Catalysts

**Date:** June 17, 2026  
**Prepared For:** Research Advisory & Professor Review  
**Subject:** Automated Retrieval and Relevance Ranking of $M/\text{CeO}_2$ ($M$ = Monometallic Cluster/Single-Atom) Catalytic Systems Across Six Key Reaction Classes

---

## 1. Executive Summary
This report details the computational methodology developed to query, retrieve, classify, and rank academic publications on ceria-supported metal catalysts ($M/\text{CeO}_2$). From an initial corpus of over 1,300 papers acquired via the Scopus Search API, a multi-stage filtering and relevance-scoring algorithm was applied. To preserve the scientific focus on pure, non-alloyed, and unmodified catalytic interfaces, **doped support systems** and **bimetallic/multimetallic active phases** were systematically excluded. The remaining papers were ranked using a weighted keyword relevance score designed to prioritize low-nuclearity species (nanoclusters, sub-nanometer clusters, and single atoms) and characterization methods like Temperature-Programmed Reduction ($\text{H}_2\text{-TPR}$). This pipeline successfully identified the top 5 most relevant papers for each of six distinct reaction classes.

---

## 2. Data Acquisition (Scopus Scraping Methodology)

The dataset was constructed by querying the **Scopus Search API** (`https://api.elsevier.com/content/search/scopus`), which provides indexed academic metadata. The scraping script was engineered with automated pagination, rate-limit resilience, and strict deduplication protocols.

### 2.1 Search Query Architecture
To capture all relevant research while maintaining high specificity, a compound search query was constructed using boolean operators on the `TITLE-ABS-KEY` (Title, Abstract, and Keywords) fields.

The query was structured into two primary components:
1. **The Catalyst Base Query:** Restricts the results to papers containing ceria-based catalyst systems.
2. **The Reaction Keywords Query:** Restricts results to papers matching the target reaction classes.

$$\text{Query} = (\text{Catalyst Base Query}) \ \mathbf{AND}\ (\text{Reaction Keywords Query})$$

#### A. Catalyst Base Query
* **Syntax:** `TITLE-ABS-KEY(("CeO2" OR "ceria" OR "cerium oxide") AND ("catalyst*" OR "support*"))`
* **Reasoning:** Ceria is referred to by multiple names in the literature (e.g., ceria, cerium oxide, cerium dioxide, or $\text{CeO}_2$). This sub-query ensures that the paper discusses ceria specifically in its role as a catalytic active phase, promoter, or support, filtering out unrelated materials science papers (e.g., ceria solid oxide fuel cell electrolytes or polishing agents that lack catalytic context).

#### B. Reaction Keywords Query
* **Syntax:** `TITLE-ABS-KEY("co oxidation" OR "carbon monoxide oxidation" OR "water-gas shift" OR "wgs" OR "co2 hydrogenation" OR "methanation" OR "dry reforming" OR "methane activation" OR ... [all keywords listed in Section 3])`
* **Reasoning:** By including a wide array of synonyms, abbreviations, and reaction-specific terms, we ensure that the search retrieves papers directly related to at least one of our target catalytic reactions.

### 2.2 API Implementation and Pagination
* **Pagination & Constraints:** The Scopus API limits single-request retrievals to 25 entries. The scraper paginates through results using the `start` parameter up to a limit of `MAX_RESULTS = 1000` per run.
* **Rate Limiting:** Scopus enforces rate limits. The scraper monitors HTTP status codes; upon receiving an `HTTP 429` (Too Many Requests), it extracts the `X-RateLimit-Reset` header and pauses execution until the rate window resets.
* **Data Integrity & Deduplication:** To prevent duplicates when appending to the Excel sheets, a two-step validation is applied. A retrieved paper is skipped if:
  1. Its Digital Object Identifier (**DOI**) matches an existing entry in the sheet.
  2. Its normalized (lowercased) **Title** matches an existing entry.

---

## 3. Reaction Classification & Keyword Reasoning

Upon retrieval, each paper's Title and Abstract are analyzed. If any keyword matching a specific class is found, the paper is assigned that reaction code. Papers can belong to multiple classes if their content overlaps.

Below are the six reaction classes, their corresponding keyword filters, and the chemical/catalytic reasoning supporting their inclusion:

### Class 0: CO Oxidation
* **Keywords:** `co oxidation`, `carbon monoxide oxidation`, `prox` (preferential oxidation), `co preferential oxidation`, `co/no conversion`, `co and h2 oxidation`, `co purification`, `co removal`, `co conversion`, `reactivity of co`.
* **Catalytic Reasoning:** CO oxidation is a classic model reaction used to probe the redox capabilities of ceria. Ceria acts as an oxygen buffer, releasing lattice oxygen via the Mars-van Krevelen mechanism to oxidize CO, leaving behind oxygen vacancies that are subsequently refilled by gas-phase $\text{O}_2$. Keywords like "PROX" (preferential oxidation of CO in $\text{H}_2$-rich streams) are included because ceria-supported noble metals (especially Pt and Au) are industry-standard catalysts for removing trace CO from fuel cell feedstocks.

### Class 1: WGS & Reverse WGS (RWGS)
* **Keywords:** `water-gas shift`, `water gas shift`, `wgs`, `reverse water-gas shift`, `rwgs`, `reverse water gas shift`, `water-gas-shift`, `water–gas shift`, `water−gas shift`, `water-shift reaction`.
* **Catalytic Reasoning:** The Water-Gas Shift reaction ($\text{CO} + \text{H}_2\text{O} \rightleftharpoons \text{CO}_2 + \text{H}_2$) and its reverse (RWGS) are essential for industrial hydrogen production and carbon utilization. Ceria is a premier support because its surface oxygen vacancies can activate water molecules (facilitating $\text{O-H}$ bond cleavage), while the supported metal cluster (e.g., Pt, Cu, Ni) activates CO. 

### Class 2: $\text{CO}_2$ Hydrogenation
* **Keywords:** `co2 hydrogenation`, `carbon dioxide hydrogenation`, `methanation`, `co2 methanation`, `carbon dioxide methanation`, `co2 upgrading`, `co2 reduction`, `co2-to-methanol`, `methanol synthesis`, `co2-to-co`, `co2 to olefin`.
* **Catalytic Reasoning:** Hydrogenation of $\text{CO}_2$ to value-added chemicals (methanol, methane, olefins, CO) is a cornerstone of carbon capture and utilization (CCU). Ceria supports are highly active because their basic surface sites and oxygen vacancies act as adsorption centers that activate the relatively inert $\text{CO}_2$ molecule. Supported clusters (e.g., $\text{Ru}_1$, $\text{Ni}_n$) facilitate the dissociative adsorption of $\text{H}_2$ and its spillover to the activated carbonate/formate intermediates on the ceria support.

### Class 3: $\text{CH}_4$ Activation, Dry/Steam Reforming, & Partial Oxidation
* **Keywords:** `ch4 activation`, `methane activation`, `dry reforming`, `steam reforming`, `partial oxidation`, `reforming`, `methane`, `ch4`, `drm`, `dry reforming of methane`, `srm`, `steam reforming of methane`, `methane combustion`.
* **Catalytic Reasoning:** Methane is a highly stable molecule; activating its strong $\text{C-H}$ bond ($439\text{ kJ/mol}$) requires highly active metal sites. In reforming reactions (e.g., Dry Reforming of Methane: $\text{CH}_4 + \text{CO}_2 \to 2\text{CO} + 2\text{H}_2$), catalysts often suffer from severe coking (carbon deposition). Ceria supports mitigate coking by facilitating high lattice oxygen mobility, which continuously oxidizes carbonaceous precursors on the metal cluster before they can form graphitic coke.

### Class 4: VOC / Aromatic Oxidation, General Selective Oxidation, and $\text{NO}_x$ / Three-Way Catalysis
* **Keywords:** `voc`, `volatile organic compound`, `aromatic oxidation`, `selective oxidation`, `nox`, `three-way catalys`, `twc`, `combustion`, `abatement`, `toluene`, `benzene`, `propylene oxidation`, `scr`, `nh3-scr`, `selective catalytic reduction`, `soot`, `no oxidation`, `no reduction`.
* **Catalytic Reasoning:** This class covers environmental abatement catalysis. Ceria-containing formulations are the cornerstone of automotive Three-Way Catalytic converters (TWC), where the support buffers the oscillating air-to-fuel ratio via its rapid $\text{Ce}^{4+}/\text{Ce}^{3+}$ redox cycle (Oxygen Storage Capacity, OSC). Additionally, supported metal clusters (like $\text{Rh}$, $\text{Pt}$, or $\text{CuO}_x$) on ceria are highly active for the low-temperature combustion of toxic VOCs (e.g., toluene, benzene) and the Selective Catalytic Reduction (SCR) of nitrogen oxides ($\text{NO}_x$).

### Class 5: $\text{H}_2$ Activation and General Hydrogenation on $M/\text{CeO}_2$
* **Keywords:** `h2 activation`, `hydrogen activation`, `hydrogenation`, `hydrogen production`, `h2 production`, `hydrogen evolution`, `hydrogen spillover`, `hydrodeoxygenation`, `biomass valorization`, `nitrophenol reduction`.
* **Catalytic Reasoning:** Ceria exhibits unique synergy with transition metals during hydrogen activation. Supported metal clusters dissociate $\text{H}_2$, and the resulting atomic hydrogen migrates (spills over) onto the ceria support, reducing $\text{Ce}^{4+}$ to $\text{Ce}^{3+}$ and creating hydroxyl groups ($\text{Ce-OH}$) and oxygen vacancies. This category encompasses diverse hydrogenation reactions (biomass upgrading, nitrophenol reduction, and organic synthesis) that rely on this metal-support interfacial synergy.

### 3.1 Classification Performance
Out of the **1,300 papers** in the scraped dataset, **1,215 papers (93.5%)** were successfully classified into one or more of the six primary classes. Only **85 papers (6.5%)** remained "Unclassified" (which were either broad reviews, papers discussing synthetic methodologies without specifying a reaction, or papers using rare reaction synonyms). This indicates that the keyword arrays provide excellent coverage of the target literature.

---

## 4. Relevance Scoring & Filtering Methodology

To isolate the highest-quality papers focusing specifically on monometallic clusters or single atoms supported on pure ceria, we applied a strict two-stage process: **Exclusion Filtering** followed by **Weighted Relevance Scoring**.

```mermaid
graph TD
    A[Initial Scraped Corpus: ~1300 Papers] --> B(Exclusion Filtering Gate)
    B -->|Dropped: 259 Papers| C[Excluded: Doped/Bimetallic/Mixed Supports]
    B -->|Retained: ~1041 Papers| D(Weighted Relevance Scoring on Titles)
    D --> E[Relevance Score calculation]
    E --> F[Bucket by Reaction Class]
    F --> G[Sort & Deduplicate by Title]
    G --> H[Top 5 Papers per Reaction Class]
```

### 4.1 Exclusion Gate (Doped & Bimetallic/Multimetallic Systems)
A total of **259 papers** were filtered out because they described systems that deviate from the core model of a single metal supported on pure ceria. 

#### A. Omitted System Types and Rationale
* **Doped Ceria Supports:** Papers containing terms like `doped`, `doping`, `dopant`, or specifying dopants like Zirconium ($\text{Zr}$), Gadolinium ($\text{Gd}$), Yttrium ($\text{Y}$), Lanthanum ($\text{La}$), or Samarium ($\text{Sm}$).
  * *Scientific Rationale:* Doping ceria (e.g., forming Ceria-Zirconia solid solutions) is done to improve thermal stability or increase oxygen storage capacity. However, these foreign ions alter the ceria lattice parameters, oxygen vacancy formation energy, and the temperature at which lattice oxygen is released. To study the baseline properties of the metal-ceria interface and interpret clean $\text{H}_2\text{-TPR}$ reduction profiles, support dopants introduce too many confounding variables.
* **Bimetallic/Multimetallic Active Phases:** Papers containing terms like `bimetallic`, `alloy`, `intermetallic`, multi-metal hyphenated notation (e.g., $\text{Ni-Pd}$, $\text{Ru–Ni}$, $\text{Pt-Co}$), or atomic ratios (e.g., $\text{Pt1Co1}$, $\text{Ni1Fe1}$).
  * *Scientific Rationale:* Bimetallic catalysts exhibit synergistic electronic and geometric effects (alloys, core-shell structures) that fundamentally alter the hydrogen chemisorption and spillover behavior. Since the target is to isolate the effect of *pure metal clusters* on ceria, alloy systems must be omitted.
* **Mixed or Composite Supports:** Papers containing `ceria-alumina`, `titania-ceria`, `CeO2-ZrO2`, or `CeZrO`.
  * *Scientific Rationale:* Mixed supports introduce secondary interfaces (e.g., metal-alumina) and alter the overall acidity/basicity and reducibility of the catalyst.
* **Secondary Metal Oxide Modifiers:** Papers specifying additions like $\text{WO}_x$, $\text{MoO}_x$, or $\text{SnO}_x$.
  * *Scientific Rationale:* These metal oxides act as surface modifiers, forming complex ternary oxide interfaces that obscure the direct interaction between the metal cluster and the ceria support.

#### B. Algorithmic Implementation (Regex Patterns)
The exclusion gate was implemented using case-insensitive regular expressions applied to the paper titles. Key patterns included:
1. Support dopants: `r'\bdoped\b'`, `r'\bdoping\b'`, `r'\bdopant\b'`, `r'\byttrium\b'`, `r'\bzirconium\b'`, `r'\bgadolinium\b'`, etc.
2. Bimetallic indicators: `r'\bbimetallic\b'`, `r'\balloy\b'`, `r'\bintermetallic\b'`, `r'\bdual-metal\b'`.
3. Joiner patterns for metal symbols: `r'\b(Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)[-–/](Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\b'`.
4. Atomically mixed formulas: `r'\b(Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\d+(Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\d+\b'`.
5. Metal-on-metal configurations: `r'\b(Pt|Pd|Au|Ag|Cu|Ni|Fe|Ru|Rh|Ir)\s+supported on\s+(Pt|Pd|Au|Ag|Cu|Ni|Fe|Co|Ru|Rh|Ir|Mn)\b'`.

### 4.2 Weighted Scoring System
For the remaining papers, relevance scores were computed based on the occurrences of keyword groups in the paper's title. The scoring formula is defined as:

$$\text{Relevance Score} = (\text{Cluster Hits} \times 4) + (\text{Ceria Hits} \times 3) + (\text{Metal Hits} \times 2) + (\text{Support Hits} \times 1) + (\text{H}_2\text{-TPR Hits} \times 2)$$

The table below outlines the keyword groups, their respective weights, and the structural/catalytic justification for their weights:

| Keyword Group | Target Concept | Representative Keywords | Weight | Scientific Justification for Weight Assignment |
| :--- | :--- | :--- | :---: | :--- |
| **Cluster** | Dispersion & Nuclearity | `cluster`, `nanocluster`, `sub-nano`, `few-atom`, `ensemble`, `single-atom`, `SAC`, `nanoparticle`, `ultrasmall` | **4** | **Primary Target Indicator:** The core requirement is finding papers that focus on clusters or single-atom sites rather than bulk metal particles. Giving this group the highest weight (4) ensures that highly dispersed catalysts dominate the top ranks. |
| **Ceria** | Support Identity | `ceria`, `CeO2`, `cerium oxide`, `cerium dioxide`, `Ce oxide`, `ceria-supported` | **3** | **Support Specificity:** Ceria must be the support phase. A high weight of 3 ensures that papers mentioning other supports (which might have slipped through general searches) are deprioritized, and ceria-focused papers rise to the top. |
| **Metal** | Active Phase Identity | `Pt`, `Pd`, `Au`, `Cu`, `Ni`, `Co`, `Ru`, `Rh`, `Ir`, `Fe`, `platinum`, `palladium`, `gold`, `nickel`, `transition metal` | **2** | **Catalyst Identification:** Confirms that the paper is about a metal-loaded catalyst rather than pure un-promoted ceria defects. A weight of 2 balances this requirement without overshadowing the cluster descriptor. |
| **Support** | Interfacial Context | `support`, `supported`, `interface`, `interaction`, `dispersion`, `anchoring`, `confinement`, `metal-support`, `MSI`, `SMSI` | **1** | **Interface Focus:** Points to studies investigating the contact boundary between the metal and the oxide (e.g., metal-support interactions). Since this is implicit in $M/\text{CeO}_2$ papers, it is given a baseline weight of 1. |
| **$\text{H}_2$-TPR / Redox** | Characterization & Defect Chemistry | `H2-TPR`, `TPR`, `reduction`, `oxygen vacancy`, `vacancy`, `defect`, `redox`, `ceria reducib*`, `Ce3+`, `Ce(III)`, `CeO2-x` | **2** | **Characterization & Defect Chemistry:** $\text{H}_2\text{-TPR}$ profiles reflect the interaction of hydrogen with both the metal and the ceria support (specifically surface vs. bulk reduction and oxygen vacancy formation). Papers highlighting vacancies, defects, or reduction in their titles are highly valuable, justifying a weight boost of 2. |

### 4.3 Ranking and Selection Logic
1. **Bucketing:** Papers are grouped by their matched reaction codes. A single paper can appear in multiple buckets if it is relevant to more than one reaction class (e.g., WGS and CO oxidation).
2. **Sorting:** Within each bucket, papers are sorted in descending order of their total relevance score.
3. **Deduplication:** The titles of the papers are cross-checked. If a paper has a duplicate title (e.g., from duplicate listings in Scopus or overlapping volume entries), only the highest-scoring instance is kept.
4. **Trimming:** The top 5 unique papers for each reaction class are selected.

---

## 5. Overview of Selected Top 5 Papers Per Class

The filtering and ranking pipeline generated the following selection of papers, which are compiled in the Excel workbook **`Top5_Cluster_Papers_Per_Class.xlsx`**. 

Below is a summary of the selected papers for each class and their scientific relevance to metal cluster catalysts on ceria:

### Class 0: CO Oxidation
* **Top-Ranked Paper:** *Interface regulation of cerium oxide via transition metal (Fe, Co, Ni, Cu) for low-temperature CO oxidation* (Sun N., 2025, Score: 16)
  * *Relevance:* This paper systematically compares individual transition metals supported on ceria. Since it treats each as a separate monometallic system for comparison (rather than co-loading them as an alloy), it is highly relevant for understanding monometallic cluster effects.
* **Key Literature:** *Mechanistic Insights into CO and H₂ Oxidation on Cu/CeO₂ Single Atom Catalysts: A Computational Investigation* (Tangpakonsab P.L., 2025, Score: 14)
  * *Relevance:* Provides DFT calculations on $\text{Cu}_1/\text{CeO}_2$ single-atom catalysts, directly illuminating the low-nuclearity boundary.

### Class 1: WGS & Reverse WGS
* **Top-Ranked Paper:** *Facet-Dependent Electronic Metal-Support Interaction on Ni/CeO₂ Catalysts for the Water-Gas Shift Reaction* (Li B., 2026, Score: 11)
  * *Relevance:* Links nickel-ceria electronic interactions (EMSI) to specific crystal facets, which directly dictates the reduction temperature in $\text{H}_2\text{-TPR}$.
* **Key Literature:** *Unraveling the Role of CeO₂ Facets in Regulating the Dispersion, Stability, and Activity of Cu Sub-Nanometer Clusters for Water−Gas Shift Reaction* (Zhu Y.X., 2026, Score: 10)
  * *Relevance:* Explicitly focuses on **sub-nanometer copper clusters** and how ceria facets stabilize them, representing a premier benchmark for cluster-support interactions.

### Class 2: $\text{CO}_2$ Hydrogenation
* **Top-Ranked Paper:** *Single-atom catalysts for CO₂ hydrogenation reaction: A review* (Gao Y., 2026, Score: 15)
  * *Relevance:* High-level review on single-atom and small-cluster dynamics during $\text{CO}_2$ hydrogenation, ideal for establishing theoretical frameworks.
* **Key Literature:** *Origin of Structure Sensitivity in CO₂ Reduction over Ni/CeO₂: From Single Atoms to Clusters* (Zhang R., 2026, Score: 12)
  * *Relevance:* A crucial study that explicitly compares nickel **single atoms vs. nickel clusters** on ceria, directly mapping how nuclearity changes the reaction pathway and catalyst reducibility.

### Class 3: $\text{CH}_4$ Activation, Dry/Steam Reforming, & Partial Oxidation
* **Top-Ranked Paper:** *Partially reduced PdOₓ nanoparticles strongly interacting with defect-rich ceria via dynamic redox pulse for complete methane oxidation* (Ryu S.H., 2025, Score: 11)
  * *Relevance:* Studies $\text{PdO}_x$ nanostructures on defect-rich ceria and their interaction via redox cycles, which is highly visible in $\text{H}_2\text{-TPR}$ studies.
* **Key Literature:** *Atmosphere-mediated effects on the photo-thermal co-catalyzed DRM stability over MOF-derived Ni-CeO₂ catalysts: metal-support interactions* (Liu H., 2026, Score: 9)
  * *Relevance:* Discusses Ni nanoparticles on ceria derived from metal-organic frameworks (MOFs), focusing on the strong metal-support interactions that prevent carbon deposition.

### Class 4: VOC & Aromatic Oxidation, General Selective Oxidation, and $\text{NO}_x$
* **Top-Ranked Paper:** *Temperature-driven mechanistic transition in propylene oxidation over Pt/CeO₂ ensemble catalysts* (Li Z., Nature Comms, 2025, Score: 12)
  * *Relevance:* Published in *Nature Communications*, this paper introduces the concept of **Pt ensemble catalysts** (small Pt clusters/aggregates) and how they evolve dynamically under reaction conditions.
* **Key Literature:** *Asymmetric oxygen vacancies in CuOₓ/CeO₂ catalysts: engineering a dynamic Cu⁺-OV-Ce³⁺ cycle for enhanced styrene oxidation* (Wang W., 2026, Score: 9)
  * *Relevance:* Probes the $\text{Cu}^+-\text{O}_v-\text{Ce}^{3+}$ interfacial structure, which is characterized by low-temperature reduction peaks in $\text{H}_2\text{-TPR}$.

### Class 5: $\text{H}_2$ Activation and General Hydrogenation on $M/\text{CeO}_2$
* **Top-Ranked Paper:** *Enhanced generation and stabilization of oxygen vacancy on defective ceria by platinum cluster as dual-site catalysts to boost hydrogen production* (Zhang J., 2026, Score: 13)
  * *Relevance:* An outstanding reference that links **platinum clusters** with the creation and stabilization of oxygen vacancies on defective ceria, which is a core mechanism probed by $\text{H}_2\text{-TPR}$.
* **Key Literature:** *Heterolytic H₂ activation over platinum supported on oxygen-vacancy-rich CeO₂ (Pt/CeO₂–Vo) for efficient reductive amination* (Xie W., 2026, Score: 13)
  * *Relevance:* Directly details how the presence of oxygen vacancies ($\text{V}_o$) on ceria cooperates with Pt species to facilitate heterolytic $\text{H}_2$ activation, an interfacial phenomenon that underpins low-temperature reduction profiles.

---

## 6. Verification and Deliverables

The output of this methodology has been successfully exported to:
* **`Top5_Cluster_Papers_Per_Class.xlsx`**: A spreadsheet where each of the six reaction classes is color-coded. The columns contain detailed metadata (Title, Year, Authors, DOI, Relevance Score, and a complete breakdown of the individual keyword group scores).
* **`top5_cluster_papers.md`**: A summary file in the workspace providing quick markdown tables for immediate review of the titles and DOIs.

This methodology provides a robust, reproducible framework for literature mining that can be extended to other supported metal catalysts or other characterization techniques.
