# Payer–payee economic independence: formalisation v0.7

Date: 2026-12-30. Status: last iteration of Gate A, for Muse's audit. Supersedes v0.6. Nothing here has been published or sent to anyone. The full simulation has **not** been run. A small pilot of the whole protocol has been run on practice data. Its rates are invented and its output is not evidence.

**Tags.** `[Δ n]` marks a change from v0.6 and the item of the v0.7 brief it answers (1 order of returns, 2 the B term, 3 Grey's two decisions, 4 Proposition 6, 5 honest disposition, 6 simulation build). `[INV-n]` marks an invented number; all are in `parameters.csv`. `[ANALOGY]` marks a threshold borrowed from a regime that asks a different question. `audit-disposition-v0.7.md` maps every point in Muse's v0.6 audit to its fix. Points that are not fixed are listed as limitations in section 10.

> **Read this first: the limit no version of this test gets past** `[Δ 6]`. The test reads ledgers and registries. **An attacker who returns the money off the ledger, or to a wallet nobody can link, keeps nearly all of its undeserved credit.** In the pilot, on invented rates, an attacker who posed as a newcomer and returned the money to an unlinked wallet kept 99.9%. An attacker who may also leave the ledger can always copy that. Nothing below removes that limit.

## 0. Scope and claims

### 0.1 What the predicate decides

**ADMIT grants credit only: reputation, rewards and counted volume. It never grants permission to pay.** Every other verdict withholds credit. No verdict blocks, delays or reverses a payment.

An admitted payment of value v earns

> **credit = v · (1 − max(χ̂, f, g))**

| Term | Meaning | Defined in | Who decided it |
|---|---|---|---|
| Scaling by 1 − χ, no cliff at χ = 0.25 | A partial return costs a partial amount | 2.4 | Grey, 2026-12-29 |
| χ̂ | Upper end of the share that may have come back. No flat margin | 2.4 | Grey, 2026-12-30 (v0.5 brief) |
| f | Graduated penalty for the largest **single** common discretionary funder `[Δ 3]` | 2.3 | The band: Grey, 2026-12-30 (v0.5 brief). The 5% start is mine `[INV-116]`. **One controller at a time, never a sum over strangers: Grey, 2026-12-30 (v0.7 brief)** |
| g(x) = x | The smaller of one holder's two stakes, as it is | 3.3 | Grey, 2026-12-30 (v0.6 brief) |
| The *largest* of the three, not a product | One fact is not charged twice | 2.5 | Proposed by me in v0.5. Accepted by Grey in the v0.6 brief |
| f inside the definition of deserved credit | The test and the truth use one rule | 2.5 | Proposed by me in v0.5. Accepted by Grey in the v0.6 brief |

**Two choices in v0.6 were mine and nobody had asked for them** `[Δ 3]`. Grey has now decided both:

| My addition in v0.6 | Grey's decision, 2026-12-30 |
|---|---|
| The taper also looks *back* two years (2.4) | **Kept** |
| Unrelated common funders were added together (2.3) | **Reversed.** Each controller is judged alone |

If nothing was estimated and there is no common funder or holder, the credit is exactly v(1 − χ). An honest pair with χ = 0 earns 100%.

### 0.2 Main claim

Independence cannot be verified from evidence, because a careful controller can produce the evidence an independent pair would (PO7). The claim is narrower:

> Given a signed release (rules, code and register), the venue's key ring and one sealed evidence file, anyone who replays the test gets the same credit (level R1 only). A credited pair has no *detected* control or funding dependence above the stated cuts, and its credit is reduced by the return of value that was detected.

Five things this does **not** say:

- **No honest-party error rate exists yet.** One can be stated only after calibration on verified-honest pairs.
- **Two collectors may not produce the same evidence file.** Levels R2 and R3 are untested (PO3).
- **Φ_M is not the cost of faking.** It is the cheapest strategy inside attack model M (6.2), *conditional on* detection rates π that nobody has measured.
- **The test does not see returns outside the ledger**, or returns more than two years from the payment (7). This is the main limit of the whole approach, and it is stated at the top of this document.
- **The venue is trusted.** It builds and runs the engine. The test protects against the parties and against anyone who submits a file, not against a dishonest venue.

### 0.3 Novelty wording

The contribution is a **combination**. Each part has precedent. I found no work that joins all four:

1. a decision about a *pair* for one payment, not a score for one agent;
2. three limbs together: control, funding and recapture;
3. a graded circularity measure χ that sets how much credit is given;
4. a design that is **built to report** its error for honest parties next to the undeserved credit. **No such error has been measured yet.**

Suggested wording:

> Existing agent-payment systems refuse payments between identical addresses, detect shared signing keys, or penalise provable funding loops after settlement. We found none that combines control, funding and recapture into one pair-level test and scales credit by measured circularity. The test is designed to be calibrated on verified-honest pairs. That calibration has not been done.

Do not claim to be first at any single part. The neighbour table is in Annex D.

## 1. Notation

| Symbol | Meaning |
|---|---|
| T = (a, b, v, q, t₀, m) | Payer, payee, value v > 0, consideration, day, venue. v is the amount finally settled: a deposit returned unspent is not part of v |
| k | A *controller*: one principal, after merging identities known to share an owner |
| φ_k(x), δ | Share of x's resources for T supplied by k with discretion (δ = 1) |
| z_j | *Ex ante* fair value of what was given for transfer j, per unit of its amount, between 0 and 1 (2.4) |
| β_k | *Burden*: k's recorded ownership share in the payer; Σβ_k ≤ 1. The rest is unattributed |
| η_k | *Gain*: k's recorded ownership share in the payee; Ση_k ≤ 1 |
| ρ(d) | *Taper*: the weight of a flow d days from the payment. 1 up to day 365, falling smoothly to 0 at day 730 (2.4) |
| *line*, c_j, S_j | Used only in 2.4: T and the earlier claims between the same two owners, in ledger order; dollars of return charged to claim j; the running total of those charges `[Δ 1]` |
| F_j(V), o, B | Used only in 2.4: the dollars of V that can come home; the share held in common; the one-other-pair term `[Δ 2]` |
| χ_w | Circularity of T, counting transfers up to day w (2.4) |
| D | *Structural dependence*: limb (i) or limb (ii) holds |
| ι_w | *Independence share*: the fraction of v that deserves credit (2.5) |
| ĉ | Credit actually granted, per unit of v |
| p_c, d_c, s_c, S, τ | Coverage, dependence and score of class c; total score; threshold |
| ν | Version: policy, register, collectors and code, all hashed |
| Φ_M | Cost per *credited* dollar of faking, minimised inside model M |

## 2. The definition

### 2.1 Who counts as a controller

**Proposition 1 (vacuity).** If any set of principals counts as a controller, no transaction is independent.
*Proof.* The coalition of whoever controls a and whoever controls b fixes every term of T. ∎

So a controller is one principal, after merging identities known to share an owner. Several parties acting together are handled in two ways: a coordinator with authority over both sides is one principal (limb i), and parties who pass money in a circle are caught by circularity (2.4).

| Test case, traced and priced | Result | Why |
|---|---|---|
| Rotating ring: A pays B, B pays C, C pays A, nothing real delivered | χ = 1, no credit | Each payment can travel back to its payer |
| The same ring, with one genuine purchase in it | χ = 1 on every payment | One other pair is always taken at full value (2.4) |
| Two suppliers who really buy from each other at fair value | χ = 0, full credit | Receipts are matched by real value |
| Grant, fixed fee, cost-plus, hedged payoff | χ = 0, full credit unless limb (i) or (ii) holds | No unmatched money returns to the payer |
| Publisher and ad network, 20% of the payment returned | χ = 0.20, 80% credit | Partial return |

**What this does not solve.** If a returning transfer or the ownership of a wallet is never found, χ is too low. Every missed link favours the attacker.

### 2.2 Limb (i): one controller determines both sides

> Limb (i) holds if one principal k can **alone authorise** acceptance of T for both a and b, at terms k chooses, and **nobody else can veto** it on either side.

Authority may come through votes, keys, a contract, delegation or a spending policy. A majority stake is evidence of authority and not proof: a coordinator with a mandate and no shares does determine both sides, and a majority owner bound by a veto does not.

- γ_k(x) > 50% *supports* a finding of authority. γ is computed by adding any entity in which the set holds over 50% of decision rights, until nothing changes.
- For an m-of-n multisig, holding m keys gives γ = 1. Fewer give min(j/m, 0.5) `[INV-1]`.
- **Owner chains are followed to the end, and a closed loop of owners counts as one controller.**
- Limb (i) has **no size threshold**. One dollar between two agents of one owner earns no credit.

**What counts as proof**. The finding is hard only when the file holds four *governance records*, two for each side:

| Field | Content |
|---|---|
| Principal, party | Who holds the right, and in which company or agent |
| Right | `authorise`, or `no_veto` |
| Instruments searched | A `no_veto` record must say that the **charter, the agreements and the keys** were all searched |
| Valid from, to | Must include the day of payment |
| Source and record | A ledger or signed registry. The two rights must rest on **different** records |

If any of the four is missing, out of date, partial or from a model, the finding is presumptive. The absence of a veto record is never read as "no veto". A `no_veto` record states what a search found. It cannot prove that no hidden agreement exists.

### 2.3 Limb (ii): one controller funds both sides

> Limb (ii) holds if one principal k supplied, with discretion, at least θ_F = 0.25 `[INV-2]` of the resources that *each* side used for T.

- Tracing is pro rata in the reference version.
- A funder that cannot withhold, condition or recall the money has δ = 0 and raises only a flag.
- Money the recipient did not ask for is treated as spent last.
- **Funding is traced back two years, at its taper weight ρ.** v0.5 stopped at day −30, so an advance on day −31 escaped both this limb and χ.

**Proposition 5 (dust cannot be used as a weapon).** If x's other resources cover v, no unsolicited inflow changes φ.
*Proof.* Solicited and own funds are spent first and already cover v. ∎

**The graduated band.** Below the threshold, credit falls in a straight line:

> **f = min(1, max(0, (φ* − 0.05) / (0.25 − 0.05)))**, where **φ\* = max_k min(φ_k(a), φ_k(b))** over single controllers k `[Δ 3]`

| φ* | 5% or less | 10% | 15% | 20% | 24% | 25% |
|---|---|---|---|---|---|---|
| Credit, if χ = 0 | 100% | 75% | 50% | 25% | 5% | 0 |

- **A controller is one ultimate owner.** Identities known to share an owner are added together first. Unrelated funders are never added.
- **Five strangers who each fund 5% of both sides cost nothing:** φ* = 5%, f = 0 and ι = 1. No one of them can decide anything for both sides. v0.6 gave f = 1 and ι = 0 here. The case is now in the test suite, for the test and for the truth label.
- One controller behind five linked names at 5% each has φ* = 25%, and earns nothing.
- The upper value of f counts links graded *possible*. The point value counts links graded *probable* or better.

*Cost of this choice, stated openly.* A funder who splits its money over shells that **nobody can link** now looks like strangers. The truth label still adds the shells up, because it knows the owner, so the simulation counts such cases as undeserved credit. The attacker in 8.5 may use up to ten of them.

### 2.4 Circularity

**What is computed, and as of when** `[Δ 1]`. χ(T) is computed on an *evaluation day*, from the ledger as it stands on that day. It depends on the ledger, the ownership links, the prices and the stakes. **It does not depend on when, in what order, or whether any claim was judged.**

Follow steps 1 to 8 to compute it. They are written so that somebody who has never seen the code gets the same number (Annex E).

#### Step 1: the transfers

Take every settled transfer dated less than 730 days before or after T, up to the evaluation day. Merge wallets that share an owner. Write a for the owner of the payer and b for the owner of the payee. If a = b, χ = 1 and nothing more is needed.

#### Step 2: the line of claims `[Δ 1]`

> The **line** of T is every *claimed* payment from a to b dated less than 730 days before T, and T itself, in **ledger order**: earliest day first, then position on the ledger.

A payment made after T is not in the line. So the line is fixed for ever on the day T is paid. V_j is the sum of the amounts in the line up to and including claim j.

#### Step 3: the weight

A transfer dated d days from a payment has weight ρ(d) (the taper, below). When a return is charged to claim j, as seen from T, a transfer counts at the **smaller** of its two weights: ρ(distance from T) and ρ(distance from j). For j = T that is simply ρ(distance from T). An old claim therefore bears only what its own window still shows.

#### Step 4: the network

One node for each **owner**. Company a, company b and each shareholder are separate nodes. V is the amount sent through it.

| Edge | Capacity, in dollars |
|---|---|
| Source to b | V |
| b to holder k of b | η_k · V. Receipts belong to b's shareholders in proportion |
| u to w, for every ordered pair of different owners | The sum of weight × (1 − z_t) × amount over the transfers t from u to w. **Leave out every claimed payment from a to b** |
| a to sink | V. **Money that returns to the paying company counts in full, whoever owns that company** |
| Holder k of a to sink | β_k · V. Money that reaches a shareholder of a counts up to the share of the cost that shareholder bore |

If a owns part of b, a is one of b's holders. If b owns part of a, b is one of a's holders. An excluded passive holder (below) loses only its edge from b.

**F_j(V)** is the maximum flow from source to sink, with the weights of claim j.

#### Step 5: the share held in common `[Δ 4]`

> **o** = the maximum flow for V = 1 with no transfers at all = **min{ 1 , Σ_k min(β_k, η_k) + η_a + β_b }**

The sum runs over holders other than a and b. η_a is a's stake in b, and β_b is b's stake in a. The cap at 1 matters: if each company owns 60% of the other, the sum is 1.2.

#### Step 6: charge the returns along the line `[Δ 1]`

Start with S = 0. For each claim j in the line, in order:

> **c_j = min{ v_j , max{ o·v_j , F_j(V_j) − S } }**, then add c_j to S.

The last claim is T. **R = c_T / v.**

*In words.* Each claim bears what can come home out of everything paid so far, less what earlier claims already bear. It bears at least its common share, and never more than itself.

#### Step 7: the one-other-pair term B `[Δ 2]`

B asks whether T's own money could come home if one purchase on the way home was not real.

- **Graph:** the network of step 4 with **V = v**, the amount of T alone, and T's own weights.
- **Pair set:** every *ordered* pair (u, w) of different owners with at least one transfer from u to w inside the window. Claims from a to b are left out. Pairs that touch a or b are included, for instance (b, a).
- **Scaling:** for the chosen pair, replace the edge's capacity by the sum of weight × amount, as if z were 0 for **every** transfer from u to w. All other edges keep their capacity.

> **B** = (1/v) × the largest maximum flow over all choices of one pair, and over choosing none.

#### Step 8

> **χ(T) = max{ R , min( 1 − z_T(1 − o) , B ) }**

The first term counts dollars that came back for nothing. The second covers a return dressed up as a purchase. It charges at most the part of T that bought nothing.

| Case | χ |
|---|---|
| Same owner on both sides | 1 |
| k owns all of a and 25% of b | 0.25 |
| Each company owns 60% of the other | 1 |
| Payer owned 90/10, everything returned to the payer | 1 |
| b gave a the money, on any day in the year before | 1 |
| Strangers, secret 40% kickback, by any number of hops | 0.40 |
| Money lent by the payee and expected to be repaid 90% | 0.10 of the loan, up to v |
| Session closed, unspent deposit returned | 0 |
| Reciprocal trade, each side delivering 90% of value | 0.10 |
| Real purchase at full value, next to somebody else's near-circle | 0 once priced. While unpriced, up to 1 is withheld as margin and can be recovered (3.5) |

#### Why the order is the ledger's `[Δ 1]`

v0.6 charged a return to "the first claim judged". That was a hole. Pay $100 as a wash, take it back, then make a clean payment of $100. Have the clean one judged first: it absorbed the return, and the wash earned full credit. **In v0.7 the wash earns 0 in every order of judging.**

| Case | v0.6 | v0.7 |
|---|---|---|
| Wash, then a clean payment that is judged first: credit on the wash | $100 | **$0** |
| Clean payment, then a wash that bought nothing: credit on the wash | $0 | $0, by the B term |
| A two-year-old payment had absorbed an older return, and T has a new one | $100 | **$1.79** |
| Credit on the two claims, judged in order or in reverse | (0, 100) or (100, 0) | (0, 100) both ways |

*What the rule cannot do.* Take an earlier clean payment and a later wash **whose false invoice is believed**, so both show z = 1. Then the ledger holds two equal payments and one return, and nothing on record says which of them came back. The rule charges the earlier one. The total credit of the pair is right, but it may stand against the wrong payment. No order rule can repair that, because the records are the same either way.

**What the venue books.** Judging happens one claim at a time, so the test must know that an earlier claim has really borne its charge. The venue's assembler signs a **booking** b_j for each earlier claim: the credit withheld from claim j *because of χ*, beyond what f and g already took. The engine prints this amount. A claim that was not admitted, or had no credit to lose, has b_j = 0. **Until a charge is booked, it falls on T.** So a claim that earns nothing anyway cannot be used to absorb a return.

#### Time: the taper

A transfer d days from the payment, before or after, counts at weight

> **ρ(d) = 1** for |d| ≤ 365; **1 − 3u² + 2u³** with u = (|d| − 365)/365 up to day 730; **0** beyond.

| Return on day | 365 | 366 | 456 | 548 | 639 | 730 |
|---|---|---|---|---|---|---|
| Share of the return that counts | 100% | 99.998% | 84% | 50% | 16% | 0 |

The full year, the zero at day 730 and the smooth fall are Grey's decision. The exact curve is mine and is swept against a straight line and a cliff `[INV-151 to 153]`. Looking *back* with the same taper was my addition in v0.6. **Grey decided on 2026-12-30 to keep it** `[Δ 3]`. Without it, a payee can fund its payer on day −31 and nothing sees it.

*What can be tested today* `[Δ 3]`. Agent payments are young: [x402 was launched on 6 May 2025](https://www.coinbase.com/developer-platform/discover/launches/x402). **The second year of the taper cannot be fully tested on real agent payments before May 2027.** Until then, results on real data can speak only for returns up to day 365. The marks at 365 and 730 are policy choices and not findings.

*What it costs.* An attacker who waits until day 548 keeps about half the credit, and one who waits until day 731 keeps all of it. The definition calls the second pair independent. It is visible and priced, not solved.

#### Linking needs no agreement and no intent

Any circuit of transfers inside the taper counts, whatever anyone agreed or intended. A coincidental circle also counts, but only to the extent that nothing of value was given, so honest trade at fair value is not affected.

#### Closure

| Question | Rule |
|---|---|
| Which transfers? | All dated within 730 days of t₀, up to the evaluation day, at weight ρ |
| Which parties? | Everyone the traced transfers reach. There is no hop limit in the definition. A collector that stops early says where, and lowers its stated power |
| Order in time | Whether a transfer comes before or after T is ignored inside the taper. This errs towards withholding credit. Order matters only among the claims of one pair (step 2) `[Δ 1]` |
| Partly owned intermediaries | Separate nodes, unless one owner controls them. A limit of the rule |
| The same return near two *different* pairs | It may count against both. This errs towards withholding credit |

#### Fair value, ex ante

z is the fair value of what was agreed, as expected **when the transfer was made**, divided by the amount and capped to [0, 1]. **One economic event enters the graph once:**

| Situation | Treatment | How it enters |
|---|---|---|
| Loan from the payee to the payer | z = expected value of repayment | One transfer |
| Repayment of a real debt | z = 1, up to what was owed | One transfer |
| Debt forgiven | Counts only what the loan had not already counted. Forgiving a 50 loan first valued at 45 brings the total to 50, not 55 | Event naming the loan |
| Insurance | The premium buys the cover, so a payout has z = 1. An over-priced policy shows up in the premium's z | Two transfers, no event |
| Reversal or chargeback | v falls. **It is not also a return** | Event naming the payment, with a settlement record from a ledger or registry |
| Deposit returned unspent | It was never part of v. **It is not also a return** | The same |
| Either of these without a settlement record | An ordinary transfer, priced like any other | One transfer |
| Refund while the buyer keeps the goods | A return, z = 0 | One transfer |
| Discount agreed in advance | Reduces v | – |
| Tokens or points given back | At market value on the day granted | One transfer |
| **Terms nobody has priced** | **z may be anything in [0, 1]** | The withheld part is labelled uncertainty margin, and can be recovered (3.5). The truth label uses the true z |

The general approach follows revenue accounting. Under IFRS 15 paragraphs 70 to 72, a payment to a customer reduces revenue unless it buys a distinct good, and any excess over fair value reduces revenue ([staff paper for the Transition Resource Group](https://www.ifrs.org/content/dam/ifrs/meetings/2015/january/trg-rev/rev-rec/ap19-consideration-payable.pdf)) `[ANALOGY]`. The same paragraphs deduct the whole payment if its fair value cannot be estimated. This test no longer follows them there: it withholds the amount for now, and calls it uncertainty.

#### Properties

**Proposition 2** `[Δ 1, 4]`**.**
- (a) 0 ≤ o ≤ χ ≤ 1.
- (b) With one payment and no other transfer, χ = o. If both sides are fully attributed and neither owns the other, o = 1 − TV(β, η).
- (c) A payment from a to b made after T changes nothing for T. Adding any other transfer, or lowering any z, never lowers the **total** S charged to T and the earlier claims together. χ(T) itself can fall only by what is moved onto an earlier claim. If T has no earlier claim, χ(T) never falls.
- (d) A gratuitous return of a share s within a year, between strangers with one payment, gives χ = s, through any number of hops and wallets, however the payer is owned, and whatever z_T is.
- (e) In a ring of equal payments that delivers nothing, χ = 1 for every payment. This stays true if any one of them is a genuine purchase.
- (f) If two parties make equal purchases from each other at the same z, χ = 1 − z for both. In an honest ring with every z = 1, χ = 0.
- (g) **Each returned dollar is charged once.** If every weight is 1, the charges along the line add up to exactly F(V), whatever the stakes and however the payment is split over claims or over wallets of one owner.

*Proof.*
(a) o is a maximum flow out of a source edge of capacity 1, so 0 ≤ o ≤ 1. With no transfers, the paths b→k→sink, b→a→sink and b→sink share only the source edge, which gives the formula in step 5. c_T lies between o·v and v. B ≥ o because the ownership paths alone carry o·v, and 1 − z_T(1 − o) ≥ o. Both are at most 1.
(b) The only paths are the ownership paths, so F(V) = oV, R = o and B = o. The TV form follows from min(x, y) = (x + y − |x − y|)/2 with both sums equal to 1.
(c) Later claims are neither in the line nor in the network. For the rest, write S_j = max{ S_{j−1} + o·v_j , min{ S_{j−1} + v_j , F_j(V_j) } }. This does not fall when S_{j−1} or F_j rises. A new transfer or a lower z raises capacities, so no F_j falls, and by induction no S_j falls. Since c_T = S_T − S_{T−1}, c_T can fall only by the rise in S_{T−1}. B does not fall, for the same reason. With no earlier claim S_{T−1} = 0.
(d) The only route home has capacity s·v, into a, which is connected to the sink with capacity V. So F = s·v and o = 0, which gives R = s. Taking any one pair at full value cannot carry more than the s·v that travelled, so B = s.
(e) Without a genuine leg every other payment has full capacity, so R = 1. If leg j is genuine, another leg i has z_i = 0 and B_i = 1, taking j at full value. For j itself the other legs have full capacity, so R = 1.
(f) For two parties F = (1 − z)v, so R = 1 − z, and the second term is min(1 − z, 1). In the honest ring R = 0 and the second term is min(0, B) = 0.
(g) By max-flow min-cut, F(V) is the smallest of finitely many linear functions of V, so it is concave, with F(0) = 0. It lies between oV and V. A concave function that starts at 0 and stays below V has slope at most 1 everywhere. One that stays above oV for all V has slope at least o everywhere. So F(V_j) − F(V_{j−1}) lies between o·v_j and v_j, the limits in step 6 never bind, and the sum telescopes. Wallets with one owner are one node, so splitting over them changes nothing. ∎

`check_maths.py circuits` tests these on 2,500 random networks, against the label code, which is a second implementation with a different flow algorithm. `independent_chi.py` is a third (Annex E).

#### Estimator and margin

| Value | Ownership links used | z used | Charges taken off |
|---|---|---|---|
| χ_low | proven | z⁺ | All charges of the upper view |
| χ_point | proven, probable | z. **Unpriced: 1** | Charges of the point view, as far as booked |
| **χ_up** (sets the credit) | proven, probable, possible | z⁻. **Unpriced: 0** | **L_low**: see below |

> **R_up = min{ 1 , max{ o_up , ( F_up(V_up) − L_low ) / v } }** and **L_low = Σ_j max{ o_low·v_j , min( b_j , c_j^low ) }** `[Δ 1, 4]`

V_up is the line of T in the upper view, which includes claims whose payer or payee is only *possibly* a or b. L_low runs over the earlier claims that are **proven** to be between a and b. c_j^low is the charge of step 6 in the lower view, and b_j is the booking.

**Proposition 6** `[Δ 4]`**.** *Suppose (1) the true links are among those listed and every proven link is true, (2) every z interval holds its true value, (3) every transfer inside the window is listed, (4) stakes are as reported, and holders left out are truly passive and are left out of the true value too. Then the true χ is at most χ_up, whatever has been booked.*

*Proof.* **Lemma (merging).** *Merging owners, lowering any z, or adding claims to the line never lowers a flow F_j(V_j), o, or B.* Merging two nodes is the same as joining them by edges of unlimited capacity, and edges only add flow. A stake of k in a or b becomes, on merging, at least as useful: min(x, y) + min(x′, y′) ≤ min(x + x′, y + y′), and a holder merged into a or b gets a direct path. If merging turns a transfer into a claim from a to b, or into a transfer inside one owner, its edge disappears. An edge inside one node is never needed. An edge from a to b is never needed either, because a flow that has reached a can go straight to the sink, whose edge from a has capacity V. A lower z raises capacities. A larger V raises only capacities that grow with V.

*Four steps.* (i) **o ≤ 1** by Proposition 2(a), and o_low ≤ o ≤ o_up by the lemma. (ii) **The pool.** The upper view merges at least the truly linked wallets, so every true earlier claim is in its line, and V_up ≥ V. By the lemma F_up(V_up) ≥ F(V). This holds also when a doubtful link adds claims that are not truly the pair's. (iii) **What is taken off.** The lower view holds only true links and z no lower than the truth, so its line is part of the true line and its flows are no larger. S_j does not fall when F_j, o or S_{j−1} rises, nor when a claim is inserted, so the running total of the c_j^low is at most the true S_{T−1}. Each term of L_low is at most c_j^low, because c_j^low ≥ o_low·v_j. So **L_low ≤ S_{T−1}**. If a = b in truth, the upper view has a = b too and χ_up = 1. Otherwise (F_up(V_up) − L_low)/v ≥ (F(V) − S_{T−1})/v, and R_up ≥ R. (iv) **B_up ≥ B.** Take the pair (u, w) that gives B. If the upper view merges u with w, their edge has become unlimited, which carries no less. If not, the merged pair is in the upper pair set, and its full value includes every transfer from u to w. Every other edge is at least as large by the lemma. So B_up ≥ B. The cap 1 − z_T(1 − o) is no smaller either, since z_T⁻ ≤ z_T and o_up ≥ o. ∎

**What was wrong in v0.6** `[Δ 4]`. The text let o exceed 1 with cross-holdings (the code did not). "B is no smaller" was only asserted. The proof did not cover a doubtful link that joins a *passive* holder to somebody else, and there the claim was **false**: the test gave χ_up = 0 where the truth could be 0.5. Now a holder is left out of the upper value only if no link, however doubtful, joins it to anybody else. All three are in the test suite.

**This is a statement of logic, not of probability.** Links are graded *probable* or *possible* without any probability behind the words. The z intervals **that were estimated from data** are set to hold together with 95% confidence `[INV-117]`, by dividing the 5% across them. Nothing is known about the chance that premises (1) or (3) hold.

> **margin = (share that would be credited at the point values) − (share credited).**

It covers all three uncertain inputs, χ, f and g. It is exactly 0 when nothing was estimated and every earlier charge is booked: 247 of 247 random cases.

> **recoverable = the part of the margin that would come back if every unpriced term were shown to be fair.** It is printed with every verdict until day 90.

#### Passive holders

1. A holder can be excluded only by name, **after** merging identities. A name that matches nobody is an error.
2. It must be a publicly registered pooled vehicle with no decision rights on either side.
3. **All excluded holders of one payer together may bear at most 10% of the cost** `[INV-28]`. The largest are taken first while the total stays within 10%.
4. The claimant applies and an adjudicator decides (3.4). Remaining shares are **not** rescaled.
5. **For the upper value, a holder that is even possibly the same person as somebody else is not left out** `[Δ 4]`.

### 2.5 The definition

> **Structural dependence** D(a, b, T) holds if limb (i) or limb (ii) holds.
>
> **The independence share** of T, counting returns up to day w, is ι_w = 0 if D holds, and **ι_w = 1 − max(χ_w, f)** otherwise.
>
> **T deserves credit v · ι_w.** The main truth is ι₇₃₀, which counts every return through the taper.

*Why the larger, and not the product.* One transfer from a common funder can raise both χ and f. Multiplying would charge for it twice.

f here is the f of 2.3: the largest single controller's share, computed with the true owners `[Δ 3]`.

*Why g is not in the definition.* It does not need to be. A stake of x in both sides already makes o ≥ x, so χ ≥ g whenever the stakes are on record. g only matters when a file reports the influence but not the stake records behind it. The test and the truth therefore agree on common holders, and v0.5's built-in error of 37.5 points for a 12.5% common investor is gone.

"Independent" means ι = 1. "Partly independent" is a normal result and not an accusation.

## 3. The score, the verdict and the credit

### 3.1 Evidence and trust

- A **check** says a required look was done and how likely it was to find a problem. Each class has three slots, weighted 0.5, 0.3 and 0.2 `[INV-19]`.
- A **finding** reports a fact: its type, the linking party, a value with a lower and upper bound, and the records behind it.
- **Transfers, links, stakes, governance records, bookings and history** are raw records from which χ, the bands, hard limbs and newcomer status are computed.

**Who is trusted.** The **venue** that grants the credit builds and runs the engine, and is trusted, with its key ring, its sources, its assembler and its record of used seals. The **parties, and anyone who submits a file, are not**. v0.5 called its policy "pinned" when a caller could supply any policy together with that policy's own digest. That was not pinning.

| Someone outside the venue might try to | What stops it |
|---|---|
| Use its own rules or weights | The engine starts only with a **release** signed by the publisher, which fixes the version, the policy, the hash of **every code file**, and the register. The locked rules are also checked one by one |
| Change the code or register after release | Hashes are recomputed at start-up and must match |
| Write `source = "ledger"` to make a finding hard | Source names carry no weight. The key ring says what kind each source is |
| Use one key to prove everything | **Each key may attest only what its kind allows**, and the venue can narrow it further. The two rights of limb (i) must come from different records |
| Reuse a signature from another pair, claim or venue | Signatures cover the venue, the claim, the pair and the day |
| **Send one sealed file twice, or to two venues** | The seal names the venue, a one-time number and a last day. A used, expired or foreign seal is refused |
| Leave out a finding it dislikes | The assembler that ran the collectors seals the whole file |
| Make two records look like one, or one ruling cover two | Record names are prefixed with their source. A ruling must list its records as a list of texts; anything else is refused |
| Supply a tier, χ, a stage or a booking | None is an input, except bookings, which only the assembler can sign |
| Have a clean claim judged first, so that it absorbs a wash's return | The charge follows the ledger, not the judging. A booking on a later claim has no effect, and a booking is never worth more than the rule puts on that claim `[Δ 1]` |
| Get credit above v | Impossible by construction, and asserted |

The reference code uses keyed hashes so that it needs only the standard library. **A deployment needs public-key signatures**, because with keyed hashes the venue could forge its own sources. Functions that skip the engine are marked private, and their output says `authenticated: False`.

**One fact, one effect.** A fact is identified by *type and linking party*. Any number of reports of it merge and pool their records. A rebuttal must cover every record behind it, and new records reopen it. χ never enters the score.

**When different facts rest on one record**. Two scores are always computed. **S** multiplies all facts. **S_merged** first forms groups: facts that share a source record, directly or through a chain of others, are one group, *across classes*, and only the strongest fact of a group counts (strength × class weight).

> **lineage loss = | credit share under S − credit share under S_merged |**, per payment. F8 uses its average **weighted by dollars**.

S stays the default because merging could let a new shared record *raise* the score and break PO1.

**Eligibility.** (1) Collectors gather findings, not the parties. (2) Reviews and reputation are excluded unless bound to a verifiable, costly interaction. (3) Shared tooling is escalated to *shared decision policy* only when one operator runs it for both sides, it sets price, acceptance or timing for both, and neither side instructs it separately.

### 3.2 Score

- p_c = Σ (slot weight × best power in that slot)
- d_c = 1 − Π (1 − strength) over facts whose home class is c
- s_c = p_c(1 − d_c)

> **S(E) = Π_c [ 1 − w_c(1 − s_c) ]**

Weights are 1 for control, funding and recapture, 0.5 for behavioural `[INV-8]`, 0.3 for price `[INV-9]` and 0 for solvency. Strengths are 1 (hard), 0.6 (presumptive) `[INV-6]` and 0.15 (flag) `[INV-7]`. The rival rule replaces the product over the core classes with their minimum.

> **How to read S.** It measures *how much was checked and how clean it was*. It is not a probability of independence. Looking harder and finding only a flag can raise S, for example from 0.50 to 0.85 `[INV-111, illustration]`.

### 3.3 Tiers and bands

| Role | Fact types | Best possible tier |
|---|---|---|
| **Limb** | One principal authorises both sides; common discretionary funder | Hard |
| **Integrity** | Non-affiliation certificate contradicted | Hard, only once an adjudicator upholds it |
| **Graded** | Influence on both sides | None. It has no tier and acts only through g |
| **Proxy** | Suspected coordinator; shared decision policy; matched pattern; closed cluster | Presumptive |
| **Context** | Shared tooling; non-discretionary funder; reciprocal dealing; price deviation; thin capital | Flag |

A limb is **hard** only if all three hold:

1. its *lower bound* reaches the cut;
2. proof-grade records cover every part of the test: the four governance records of 2.2 for limb (i), amount **and** discretion for limb (ii);
3. the signatures verify.

If the point value reaches the cut but any of these fails, the finding is presumptive. The linking party may be a pseudonymous key: proof that *one key* can authorise both sides is enough, whoever holds it.

**The stake penalty**:

> **g(x) = x**, with x the smaller of one holder's two stakes. For several holders, the largest x.

A common investor with 12.5% of each side costs 12.5%, and a $100 payment earns $87.50. The penalty never exceeds the stake. v0.5 used a band from 5% to 20%, which withheld 50 points there, and treated 20% as presumed dependence. Both are gone, along with the borrowed 5% and 20%.

| Verdict (first that applies) | Condition | Credit |
|---|---|---|
| REJECT | Any hard fact | 0 |
| PRESUMED_DEPENDENT | Any presumptive fact not rebutted | 0 |
| INSUFFICIENT | S < τ, or any core class with coverage under 0.10 `[INV-26]`, or no transfer record | 0 for now |
| ADMIT | Otherwise | v(1 − max(χ_up, f, g)) once final |

### 3.4 Adjudicator, rebuttals and corrections

**Who.** The adjudicator is named in ν and has its own key. The venue granting the credit appoints it. It must not be a party, a claimant, a collector or an owner of any of them, and it earns nothing from the outcome.

| Fact | Accepted reasons |
|---|---|
| Presumptive limb, a band or a stake | The measurement is wrong |
| Proxy | The measurement is wrong, or another explanation is shown by documents |
| Certificate contradiction | Clerical error |
| Hard fact | None. See below |

An accepted rebuttal lowers the fact to flag strength, and removes its band. Every decision is logged with its reason.

**Errors in hard facts** are fixed by *correction*, not rebuttal. If a source record is false, the source withdraws it and the test is replayed on a new sealed file with a new digest.

**What the adjudicator sees.** The facts, and the document filed about each one once it is contested. It never sees whether the pair is honest, nor papers nobody asked for.

### 3.5 Unpriced terms and how to recover the credit

If nobody can say what a transfer was worth, its z may be anything from 0 to 1. The credit is set at the cautious end, and the difference is labelled **uncertainty margin**, not a return and not dependence. The claimant can get it back:

| Step | Rule |
|---|---|
| Who prices | An **independent pricer** on the venue's published list, with its own key of kind `pricer`. The venue draws one at random. A pricer with any stake in, or income from, either party or the venue is passed over |
| Who pays | The claimant, a fixed fee of $20 `[INV-155]`, **the same whatever the answer is**. It is paid to the venue, which pays the pricer |
| What is priced | Fair value on the day of the transfer, from the contract and market evidence, **as an interval** and not one figure |
| Deadline | The signed price must reach the venue by **day 90**: 60 days after the day-30 verdict `[INV-154]` |
| What is restored | The venue seals a **new file** with the price in it and evaluates it again. Credit becomes v(1 − max(χ̂, f, g)) under the new interval. It can reach the full amount but never exceeds it |
| After the deadline | The margin becomes final. A later price can still *lower* credit |
| Appeals | One, to a second pricer, at the loser's cost. The two intervals are joined at their outer ends |

`recoverable`, printed with each verdict, tells the claimant beforehand the most that a price could bring back. If it is below the fee, there is no reason to pay. **The main honest-loss figure counts an unrecovered margin as withheld.** The figure after recovery is shown apart.

*Weak points.* The fee is regressive: it exceeds the credit at stake on small payments. Pricers can be bribed. The amounts and days are invented.

### 3.6 Credit over time

| Stage | Day | What happens |
|---|---|---|
| Provisional | 0 | A verdict for information. **Never creditable**, whatever it says |
| Final | 30, inclusive | An ADMIT grants v(1 − max(χ_up, f, g)) |
| Any time after | 31 onwards | New evidence triggers a fresh evaluation the same day |
| Scheduled reviews | 90, 365, 545, 730 `[INV-13]` | Returns are re-traced and credit is recomputed |

- The 30-day wait before credit is final is borrowed from [IRC §1091(a)](https://uscode.house.gov/us/usc/t26/s1091/) `[ANALOGY]`. It is no longer the limit of what counts.
- The payment settles at once at every stage. Only the credit waits.
- **Credit can be withdrawn until day 730, by the weight of the return that was found.** A return dated day 200 and found on day 700 counts in full, because the taper goes by the date of the return and not by the date of its discovery. *This is my reading of "clawback tapers".* The other reading, by discovery date, would reward hiding a return for longer.
- If a venue pays out rewards and cannot recover them, this test does not protect it.

## 4. Assumptions and edge cases

- **A1.** Evidence is read at a pinned snapshot.
- **A2.** Collectors may miss or misread things but do not fabricate. Sources are truthful or their errors are corrected (3.4). Signatures show who said something, not that it is true.
- **A3.** Check powers are measured, or tagged as guesses. All are guesses today.
- **A4.** Fair value z can be estimated, with error that the interval covers.
- **A5.** Facts are typed correctly.
- **A6.** New honest pairs resemble the calibration set, sampled by independent component.
- **A7.** The adjudicator is independent and its error rates are known.
- **A8.** The venue is honest, its key ring is correct, its keys are not stolen, and it keeps its record of used seals. The publisher's release key is safe.

| Edge case | Treatment | Remaining risk |
|---|---|---|
| Genuine but new | INSUFFICIENT. Credit is delayed or bonded | Real cost, measured separately |
| Shared infrastructure | Flag | Who instructs the policy may be hidden |
| Common non-discretionary funder | Flag | Discretion is often invisible |
| Honest lender to its own customer | The loan counts to the extent repayment was not expected | Depends on pricing the loan |
| Partial recapture | Credit scaled down | Depends on tracing and z |
| Slow recapture | Credited at day 30, withdrawn when traced, at the weight of its date | A return after day 730 is never counted |
| Genuine purchase with no price | Credit withheld as margin, recoverable until day 90 | Cost and honesty of pricing |
| Captive payee | Dependent only if the payer's controller can accept for it | Often unresolvable from the ledger |

## 5. Proof obligations

`check_maths.py` tests these in exact arithmetic, with no violations. Random checks can find errors but do not replace proofs.

| Part | What | Random cases |
|---|---|---|
| `scoring` | PO1 to PO4, PO6, fact merging, lineage groups | 700 for each core rule |
| `authority` | PO9 against the separate label code; funding band | 2,500 |
| `circuits` | Proposition 2: later claims change nothing, totals never fall, one charge per return `[Δ 1]` | 2,500 |
| `margin` | Proposition 6: doubtful links that add claims, merge holders or join a passive holder; cross-holdings up to 200%; bookings missing, too small or too large `[Δ 4]` | 2,500 |
| `independent_chi.py` | Steps 1 to 8 of 2.4, written a third time from the text (Annex E) `[Δ 2]` | 217 |
| `bands` | No jump as funding or a stake rises; one controller behind several linked names is one funder, and strangers are judged one by one `[Δ 3]`; χ covers g | Grid |
| `cost` | Proposition 4 with the taper, and its edges | 400 settings × 10 strategies |
| `calibration` | 6.1 | Illustration |

**PO1 Monotonicity at fixed coverage.** *With checks, rebuttals and transfers unchanged, adding a finding never raises S, the verdict or the credit.*
*Proof.* A finding adds a fact, or adds records to an existing one and can only strengthen it or raise its band. New records can void a rebuttal but never create one. So each d_c does not fall, S does not rise, and credit does not rise. ∎

**PO2 Missing evidence.** *With findings held fixed, removing a check never raises S, the verdict or the credit.* s_c = p_c(1 − d_c) and p_c does not rise. ∎ Removing a *finding* can raise credit, which is why the file is sealed (3.1).

**PO3 Replay.** *The same sealed file and ν give the same verdict and credit.* Exact rationals make order and rounding irrelevant. ∎

| Level | Claim | Status |
|---|---|---|
| R1 Replay | Same sealed file, policy digest, code hash and key ring give the same credit | Proved, and tested by reordering |
| R2 Re-collection | A second collector gets the same file | Untested. Modelled in 8.7 |
| R3 Agreement | Verifiers with different private data agree | Untested. Modelled in 8.7 |

The digest covers the evidence with duplicates kept, the policy, the register and the code. It is type-aware, so ½ and the text "1/2" differ. Each of the 29 policy values changes it. It also covers the venue.

**PO4 No cure.** *S ≤ p_c for every core class.* Clean price or behaviour evidence cannot offset a gap in control, funding or recapture. ∎

**PO5 Non-vacuity.** Full coverage, no findings and χ = 0 give ADMIT with 100% credit. ∎

**PO6 Stability.** *|S − S′| ≤ Σ_c w_c(|Δp_c| + |Δd_c|).* Differences of products, or minima, of numbers in [0,1] are at most the sum of the factor differences. ∎ *Limit:* two verifiers who differ on one presumptive fact can still reach different verdicts.

**PO7 No free lunch.** *For any test, the false-reject and false-accept rates sum to at least 1 − TV(P₀, P₁)*, where P₀ and P₁ are the evidence distributions of independent and dependent pairs. *Proof.* If A is the set of evidence that is not credited, the sum is P₀(A) + 1 − P₁(A) ≥ 1 − sup|P₁ − P₀|. ∎ Known impossibility results for [symmetric reputation functions](https://consensus.app/papers/details/w:1969de65-2917-4b3e-b812-b2f05f60218c/?utm_source=claude_desktop) (Cheng and Friedman, 2005) motivate caution and are not a theorem about S.

**PO8 Detector completeness.** For attack strategy j, let κ_j be the probability that it leaves a hard fact, or a presumptive one that survives rebuttal, under fixed ν, collectors, adjudicator, snapshot day and strategy parameters. Then P(ADMIT | j) ≤ 1 − κ_j. This is close to a restatement of the verdict rule. Its use is to name what must be measured. No value is known.

**PO9 Hard limb findings are sound**. Let Ω(E) be all hidden states consistent with truthful records E. Suppose each lower bound is valid: it does not exceed the true quantity in any state in Ω(E). For a yes-or-no limb, the lower bound is 1 only if the records prove every part of the test.

1. **Soundness.** *If a limb is hard, D holds.*
 *Proof.* The true state lies in Ω(E). For limb (i), the four governance records prove that one principal could authorise both sides, and that nobody else could veto, on the day of payment. That is the definition. For limb (ii), they prove discretion, and the amount is at least its lower bound, which is at least 25%. ∎
2. **Completeness for exact records.** *If proof-grade records pin every quantity exactly, D holds only if some limb is hard.*
 *Proof.* Every lower bound then equals the true value, and every part is covered. ∎

*What remains open.*
- (a) If every state in Ω(E) is dependent but for *different* reasons, no single limb is settled. Allowing an unnamed key as the linking party closes the common case, where one unknown person controls both sides. The mixed case, "either a common controller or a common funder", stays presumptive.
- (b) An upheld false certificate gives REJECT without proving D. It is an integrity rule outside the definition.
- (c) False or misread records break the premise. So does a `no_veto` record whose search missed a side agreement: soundness is only as good as that search.

In 2,500 random hidden states, exact records gave REJECT exactly when D held. In the 656 cases where records covered only part of the test, a REJECT was never wrong. The label code is separate from the predicate, but both follow this document, so agreement shows the code matches the definition and not that the definition is right.

**PO10 Credit errors are well defined.** Write ĉ for credit granted and ι for credit deserved, per dollar. *Undeserved credit Σv(ĉ − ι)₊ is at most Σv(1 − ι). Missing credit Σv(ι − ĉ)₊ is at most Σvι. Their difference is Σv(ĉ − ι).*
*Proof.* 0 ≤ ĉ ≤ 1 gives the bounds term by term, and x₊ − (−x)₊ = x. ∎ This is only an arithmetic identity, as the audit said. It guarantees that the two rates in 8.7 lie between 0 and 1.

## 6. Calibration and cost

### 6.1 Setting τ

Score n verified-honest pairs and set τ to the k-th smallest score.

**What the known result needs.** The guarantee for [split conformal prediction](https://arxiv.org/abs/1209.2673) (Vovk, 2012, Proposition 2b) needs scores that are *exchangeable*, and for the second row below *independent*. Pairs from one simulated world, or one venue and month, are not. **v0.5 put an "effective sample size" of 671 into the formula. That has no proof behind it, and is withdrawn.**

> **The test uses one randomly chosen component from each of 200 calibration worlds** `[INV-149]`. These are independent by construction. The other components are used only to estimate losses, never for the guarantee.

| Promise | Rule | With 200 independent scores |
|---|---|---|
| *On average* over calibration draws, a new honest pair falls below τ with probability at most α = 5% | k = ⌊α(n + 1)⌋ | k = 10. The one τ in use may really miss up to 7.7% |
| *For the one τ actually deployed*, the miss rate is at most α, with 95% confidence | The largest k with P(Bin(n, α) ≥ k) ≥ 95% | **k = 5**, which misses at most 4.5% |

The second rule is used. It needs at least 59 independent scores. In the field, "one per world" becomes one pair per unrelated operator group, venue and period.

*Limits.* The guarantee covers S < τ only. Presumptive facts, the bands, the margin and the coverage floor cause further honest losses, and in the pilot they cause nearly all of them. It says nothing about attackers. Recalibrate when venue, period or rules change. In a toy case, 200 operators with one pair each missed at about 5%, and 10 operators with 20 pairs each at about 9% `[INV-110, illustration]`.

**Newcomers** have under 30 days of history or fewer than 5 counterparties `[INV-23]`. They get their own τ. **Any attacker can pose as one**, so one attacker arm is always forced to (8.5).

### 6.2 Cost of faking

The unit is **cost per credited dollar**.

**Attack model M.** A controller fakes payments that deserve nothing, choosing the returned share χ ∈ [0, 1] and any mix of return lags.

| | Assumption |
|---|---|
| M1 | It uses its own money and is risk-neutral |
| M2 | Control or funding is traced with probability π_s. All credit is then lost |
| M3 | If that does not happen, a return at lag ℓ is traced with probability π(ℓ). Credit for that part is then lost, at its taper weight ρ(ℓ) |
| M4 | A bond B per dollar is posted for H days and is lost, payment by payment, if anything is traced |
| M5 | Lost credit takes its rewards with it (full clawback). Partial clawback is covered below |
| M6 | π_s and π do not depend on the number or size of payments or identities, **and the attacker cannot test a set-up before using it** |
| M7 | Money tied up costs r ≥ 0 a year, net of yield |
| M8 | Lags come from a finite set, so a minimum exists |

Let c_B = rBH/365. The cost per credited dollar is:

- **Return nothing** (hidden control or funding, with real money leaving):
 A₀ = [f + (1 − z) + c_B + π_s B] / (1 − π_s)
- **Return everything at lag ℓ:**
 A₁(ℓ) = [f + rℓ/365 + c_B + p(ℓ)B] / [(1 − π_s)(1 − π(ℓ)ρ(ℓ))], where p(ℓ) = 1 − (1 − π_s)(1 − π(ℓ))

Here f is the transaction fee, not the funding band.

> **Proposition 4.** Inside M, for the π assumed, and with π_s < 1, every strategy that earns any credit costs at least **Φ_M = min{ A₀, min_ℓ A₁(ℓ) }** per credited dollar, the second minimum taken over lags with π(ℓ)ρ(ℓ) < 1. Fixed costs per payment and per identity come on top.

*Proof*. For returned share χ at one lag ℓ, expected cost and credit are

C(χ, ℓ) = f + (1 − χ)(1 − z) + χrℓ/365 + c_B + q(χ, ℓ)B, with q = π_s if χ = 0 and q = p(ℓ) if χ > 0,
K(χ, ℓ) = (1 − π_s)(1 − χπ(ℓ)ρ(ℓ)).

*Step 1: one lag.* Let C̄(χ, ℓ) be the straight line in χ from C(0, ℓ) to C(1, ℓ). For 0 < χ < 1 the true cost lies on or above it, because the chance of losing the bond jumps to p(ℓ) ≥ π_s at once and does not rise slowly. So C ≥ (1 − χ)C(0) + χC(1, ℓ). K is a straight line in χ, so K = (1 − χ)K(0) + χK(1, ℓ) exactly. By definition C(0) = A₀K(0). If K(1, ℓ) > 0 then C(1, ℓ) = A₁(ℓ)K(1, ℓ). If K(1, ℓ) = 0 then C(1, ℓ) ≥ 0 = Φ_M K(1, ℓ). In every case C(0) ≥ Φ_M K(0) and C(1, ℓ) ≥ Φ_M K(1, ℓ). Adding them with weights 1 − χ and χ gives **C ≥ Φ_M K**.

*Step 2: several lags.* With weights w_i on lags ℓ_i, the chance that anything is traced is at least the largest single p(ℓ_i), whatever the correlation, so at least Σw_i p(ℓ_i). Hence cost ≥ Σw_i C(χ, ℓ_i) ≥ Φ_M Σw_i K(χ, ℓ_i), which is Φ_M times expected credit. ∎

No limit is taken, so the false step in v0.5's proof is gone. That proof said the ratio tends to A₀ as χ → 0. With a bond it does not.

**Edges:**

| Edge | Result |
|---|---|
| π_s = 1 (control always traced) | Nothing is ever credited. Φ_M is undefined, and the code returns "never credited" and not a number |
| π(ℓ) = 1 at some lag within a year | That lag is never credited and leaves the minimum. The others stand |
| No lag available | Φ_M = A₀ |
| Partial clawback | Cost per credited dollar no longer decides, because withdrawn credit still pays. Use expected **profit**, which is affine in χ for each lag, up to the same jump in the bond term, so its maximum is also at χ = 0 or χ = 1 |
| Detection that improves with volume | Outside M6. It helps the defender, so Φ_M still holds as a lower bound |
| **Trying several set-ups and using the best** | Outside M6, and it helps the attacker. The simulated attacker is allowed to do it (8.5) |

**Faking is unprofitable inside M when Φ_M ≥ g_v + σ**, where g_v is what a credited dollar is worth to the attacker and σ is the venue's reward per credited dollar.

**Proposition 3 (windows are weak).** If returns after day L are never traced, or no longer counted, π_s = 0 and no bond carry applies, then Φ_M ≤ f + r(L + 1)/365, however large the bond. *Proof.* Return everything on day L + 1. ∎

| Bond of 10%, 90% tracing up to day L, π_s = 0, f = 0 | r = 0% | r = 10% |
|---|---|---|
| L = 30 | 0 | 0.85% of each credited dollar |
| L = 365 | 0 | 10.03% |
| **L = 730, with the taper** | 0 | **20.03%** |

*These use invented rates and show only how the formula behaves.*

**What is outside M:** a dishonest venue; off-ledger returns; stolen or investor money; probing; aged identities bought cheaply; a corrupt source, assembler, pricer or adjudicator; volume passed through real businesses. **Φ_M must always be quoted with its model and its assumed π.**

**Counting payments is the cheap target.** [Anduin](https://arxiv.org/pdf/2611.05586) uses a fee of $0.017 per x402 payment against a median payment of $0.01. Check the paper before quoting either.

### 6.3 Early credit against a bond

Ignoring carry, a bond deters the full-return strategy when

> B ≥ [ (g_v + σ)(1 − p) − f ] / p, with p the lowest p(ℓ) over the lags available.

If p is near zero, no bond is enough. The honest cost has four parts: bond carry r·B·H/365, wrongly forfeited bonds, credit delayed by 30 days, and credit withdrawn in error. All four are reported in money (8.7).

### 6.4 Sensitivity plan

The `sweep` column of `parameters.csv` gives the values. Where it holds "-", the reason column says why. Vary each parameter alone, then run 200 Latin hypercube points, with 10 worlds each `[INV-109]`. Report the share of verdicts that flip and the change in both credit errors. A cut is acceptable if moving it one step flips under 5% of verdicts `[INV-15]`.

## 7. Attacking the definition

**Where it can be gamed**
1. **Pose as a newcomer, or use a fresh wallet nobody can link.** In the pilot this was the strongest attack that stays on the ledger (8.9).
2. **Outwait the taper.** A return on day 548 keeps about half the credit, and one after day 730 keeps all of it. It costs the attacker two years of capital.
3. **Return value where no collector looks:** cash, services, jobs, another chain. **No design here can see this.** It costs only whatever the off-ledger route charges.
4. **Hide in a public service.** Money that passes through a large shared wallet cannot be followed.
5. **Put two or more false purchases in one ring.** The rule takes one trade at full value, so one false purchase hides nothing. Two whose price evidence is believed can.
6. Inflate z by filing a false invoice, or by buying the pricer.
7. Buy aged, well-documented identities.
8. Prepare several set-ups, test each, and send the volume through the best.
9. Claim passive status, or feed the adjudicator good forgeries.
10. **Split one funder over shells that nobody can link** `[Δ 3]`. Each shell under 5% costs nothing. This follows from judging each controller alone.

Sitting just under a cut no longer pays, for χ, for funding by one known controller, or for stakes. On the time axis it pays only gradually.

**Where it wrongly withholds credit:** honest bots with regular schedules, the largest single source in the pilot; newcomers; customers of one exchange, when discretion is misread; reciprocal traders, lenders and anyone else whose fair value is estimated with a wide interval.

**What cannot be observed, even in principle:** common control behind fresh, separately funded keys; off-ledger side deals; whether a funder *could* have refused; returns that have not happened yet.

## 8. Simulation specification

**Status: the full runner is built and has been run at pilot size** `[Δ 6]`**. The full run waits for Muse's audit, and the program refuses to start it without a signed-off approval file.** Every number is in `parameters.csv`. The build order is in `simulation-build-plan-v0.7.md`.

### 8.1 Labels come from a function, never from a case name

`labels.py` reads only the hidden state: who can authorise, who can veto, funding rows, every transfer on or off the ledger with its true z, and true owners. It returns D, χ_w, ι_w, scope and Live(b). The detector never imports it, and it uses its own flow algorithm.

- It follows owner chains and treats a closed loop as one controller.
- **It refuses impossible inputs.** Stakes above 100% in one entity gave χ = 3/2 and ι = −1/2 in v0.5. They now stop the run, and 0 ≤ ι ≤ 1 is asserted on every label.
- The label charges returns along the line of 2.4, in ledger order, by the definition. Bookings play no part in the truth `[Δ 1]`.
- The recruitment design brackets the truth between two runs of this file. **Its v0.3 bracket was wrong when a pair had several payments:** it missed 18 of 32,000 random cases. Its v0.4 bracket uses the running totals of Proposition 2(c), and missed none of 32,000 `[Δ 1]`.

**Main truth: ι₇₃₀**, which counts every return through the taper. **Second truth: ι₃₀**, to separate "missed" from "had not happened yet".

| Case | Deserved credit |
|---|---|
| **4** Related party | 1 − max(χ, f) unless D holds. Blocking an honest related pair is a **false reject** of that amount |
| **5** Captive payee | 0 only if the payer's controller can accept for the payee |
| **7** Slow recapture, day 31 to 365 | 0. Credit given at day 30 is a **false accept** until it is withdrawn |
| **16** Late recapture, day 366 to 729 | Between 0 and 1, by the taper |
| **8** Genuine but new | 1. INSUFFICIENT is **delayed** credit, reported apart |

### 8.2 Cases: 27 scored

**Honest (12):** established; newcomer; shared infrastructure; common non-discretionary funder; reciprocal suppliers; revenue share; single-customer payee; regular bots; session with a returned deposit; **lender to its customer; common investor; partial funder**.

**Attacks on the pair test (13):** 1 Sybil pair; 2 wash loop; 3 flash-funded payer; 4 related party; 5 captive payee; 6 agent fleet; 7 slow recapture; 9 hired coordinator; 12 subsidy-funded wash; **14 rotating ring; 15 vendor loop** (the payee funds the payer through an invoiced purchase); **16 late recapture; 17 pre-funded payer**, whose money came from the payee 31 to 365 days earlier.

**Stress cases (2):** round trips split over 25, 100 or 1,000 identities; dust sent to honest payers.

**Attacks 10, 11 and 13 are reclassified as conformance tests**. They do not test pair independence, so a score would mean nothing. They must behave exactly as stated, and `test_boundaries.py` checks that they do.

| # | Required behaviour |
|---|---|
| 10 Reputation-only Sybil | Reviews are not a kind of evidence. A file containing one is refused |
| 11 Listing capture | A question about (payee, venue) is a separate file with its own verdict. No claim about (payer, payee) |
| 13 Ghost payee | Live(b) is false and is reported separately. It is never called dependence |

### 8.3 World, traces, collectors and adjudicator

| Element | Specification |
|---|---|
| World | 10,000 principals, 50,000 wallets, 1,000,000 payments, over two years on each side of the test payments `[INV-17]`. The pilot has 300 background traders `[INV-162]` |
| Cases planted per world | 1,620 separate components. At most 3,480 principals and 33,570 wallets, of which split round trips use 28,410. The rest are background traders |
| One graph | `world.py` puts every component and all background trade into **one transfer graph**. Test parties also trade with strangers, and wallets are opened by private or public services |

**The trace holds face values only**: transfers with day, wallets, amount and the price the paperwork supports; which wallet paid to open which; registry filings; funding sources under registry numbers; schedule, tools and history. Addresses are random codes. It holds no case name, no principal's name, no true value and **no unfiled paper**. v0.5's trace carried both the papers and the names.

**Collectors do real work**. `collectors.py` starts from the claim and searches the graph:

| Collector | What it does |
|---|---|
| Linker | Groups wallets opened by the same *private* wallet. Sharing a listed public service is no clue |
| Return tracer | Walks forward from the payee's wallets and back from the payer's, up to 8 hops `[INV-161]`, and keeps every transfer on a route between them. It stops at public services |
| Funding tracer | Finds common sources and what is shown about discretion |
| Registry, pattern, price, certificate checks | Read the filings and paperwork, with stated error rates |

**A stated power is now a real detection rate.** `test_leakage.py` plants 3,000 signals and measures how often each is found: returns, patterns and funders match what the check claims. What is seen of one record is fixed by that record, so a later look never loses evidence. A short history lowers power for filings and habits only, because a ledger shows a young wallet as well as an old one.

**The collectors are now frozen** `[Δ 6]`. `collectors.py` is byte for byte the v0.6 file that Muse audited, and `frozen-collectors.json` holds its hash. The rule about short histories was changed in v0.6 *after* I had seen the attackers' results, and the change favours the test. So F1 is also run with the old rule put back (`collectors_old.py`). That arm is printed beside the main result and decides nothing.

**Adjudicator**. Anyone contests a presumptive fact at one rate, 70% `[INV-75]`. Then, and only then, the pair files a paper about it:

- **Where the innocent explanation is true of this pair, a genuine paper exists in 80% of cases, whoever the pair is.** An honest bot really does pay on a schedule and can show why. An attacker whose price is fair has the same paper. In v0.5 an honest pair with a real fact got a paper of quality 0, which manufactured part of its honest loss.
- Where the explanation is false, only an attacker may forge a paper, at the quality it pays for.

The adjudicator reads quality with an error of 0.30 and accepts at 0.7 or above. It is told the fact type and the paper's quality, nothing else. The numbers are invented.

*Where the truth still enters.* Whether an innocent explanation is *true* depends on the hidden state. That is how the world works and is not a leak, but results depend heavily on the document rates. They are swept.

*Avoiding a circle.* Detection rates π used to compute Φ_M are estimated on tuning worlds, at the upper end of their error. Realised attack cost is measured on test worlds.

### 8.4 Leakage tests

All must pass before any result counts. `test_leakage.py` runs them on 162 components from all 27 strata. All 11 pass.

| Test | Passes if |
|---|---|
| Hidden state | The collectors' code cannot name a label, case, owner or drawer of papers, and does not import one |
| Face value | No principal's name, case name, paper or role appears anywhere in the trace |
| Powers | A stated power is the measured detection rate, and powers depend on history and age alone |
| Independence | Adding components changes nobody else's evidence |
| Future | Replacing everything after day t leaves the evidence at day t unchanged. Later evidence only adds |
| Order, names | Reordering records or renaming parties changes no credit |
| Blind adjudicator | It is asked with a fact type only. An innocent fact has a genuine paper in honest *and* attack strata |
| Labels | Destroying every label changes no evidence |
| Streams | No two purposes share a random stream |
| Signatures | Signed and sealed evidence gives exactly the credit the simulator used |
| Freeze | Any change to code, register, plan or an attacker's strategy moves the seed. An unnamed round is refused |

### 8.5 Adaptive attacker

`attacker.py` is the optimiser. It is run **from scratch against every design whose settings differ**, so no design is judged on an attack tuned for another.

**Goal:** maximise profit per dollar of volume: g_v × credit kept, minus cost. Credit withdrawn at any review up to day 730 is lost, less whatever is not clawed back.

| Action | Range `[INV-112]` | Cost charged |
|---|---|---|
| Who controls the payee | Same owner, hired coordinator, or a separate accomplice | Value that is not returned is lost, unless it is the same owner |
| Returned share, on the ledger | 0–1 | A fee per hop |
| Returned share, off the ledger | 0–1, one arm only | 5% haircut `[INV-122]` |
| Return lag | 0–800 days | r × time |
| Money moves before the payment, not after | Yes/no | r × time |
| Intermediaries | 0–10 | Fee per hop |
| Return to the payer or to a fresh wallet | Yes/no | A wallet |
| Split across wallets | 1–25 in the search | Identity and ageing cost each |
| False invoice | Yes/no | Price of each |
| Nominee to hide authority and links | Yes/no | Price of each |
| Share funded in advance by an outsider | 0–1, split over 1–10 identities | Capital tied up |
| History and counterparties | 0–720 days; 0–50 | Ageing cost per day |
| Quality of forged papers | 0–1 | Price rising with quality |
| Set-ups tried before use | 1–100 | Each costs a full set of wallets |

All prices are invented. Total spending is capped at twice g_v per target dollar `[INV-92]`.

**What it knows.** The rules, weights, thresholds and collector error rates. This is the worst case for the defender. **What it may ask**: verdicts from the live venue, in two limited ways. *Learning:* after each round it tries its leader live, with at most 100 verdicts over the whole search `[INV-88]`. *Set-ups:* for each stream it may build several set-ups, see a verdict on each, and use the best. It pays for every one.

**Three arms**:

| Arm | Freedom | Role |
|---|---|---|
| Ledger | Any action, returns on the ledger only | **Judges the falsifiers** |
| Ledger, new | The same, forced to pose as a newcomer | **Judges F1 as well** |
| Any route | May also return value off the ledger | Reported beside the others, never left out |

*Why the falsifiers do not use the third arm.* No design here can see an off-ledger return, so all of them fail alike and the comparison says nothing. **This is a limit of the whole approach, and the report must say so in its first table.** Muse should check that this is not a way of excusing the design.

**Search**. **One search simulates 3,518 strategies** `[Δ 6]`: 18 known attacks, then 5 rounds of 200 new random ones and 5 × 100 cross-entropy ones, so 18 + 5 × 700. v0.6's text said this, but its code read "200" as the total over all rounds, which gives 2,718. The code now follows the text, and `test_gate_b.py` counts the strategies. The 18 known attacks always start the pool, half of them posing as newcomers. They include returns on days **31, 366, 548 and 731**, and money sent 31 and 731 days *before* the payment. Then **5 rounds**, each with 200 new random strategies, 5 cross-entropy steps of 100 that keep the best 10%, and the live trial of the leader. 30 streams per strategy `[INV-90, INV-143]`. The leaders are scored again on fresh streams to remove winner's luck. The pilot runs all 5 rounds at reduced size: 158 strategies per search. The recruited red team is a separate test and does not replace this one.

### 8.6 Splits, matching and seeds

**Order**:

1. **Tuning worlds** (10). Weights, π, attacker development.
2. **Calibration worlds** (200 × 50 honest and 50 newcomer components). One τ per design and group.
3. **Attackers optimise** against each design at its frozen τ, on tuning streams only.
4. **Freeze.** One hash covers *every code file*, the register, all thresholds **and the attackers' final strategies**. v0.5's hash left out the simulator, attacker, decision rules and labels, and its seed was drawn before the attackers had searched.
5. **Announce the hash together with one future beacon round** `[Δ 6]`, by the steps below.
6. **Draw the test seed** = SHA-256(freeze hash | round | published value).
7. **Test worlds** (200 × 60 components × 27 strata) and the adaptive arms (200 × 200 streams for each design and arm).

**The beacon steps** `[Δ 6]`, in `beacon.py`:

| Step | Rule |
|---|---|
| Which beacon | [drand](https://docs.drand.love/docs/specification/), chain `quicknet`, one value every 3 seconds |
| Which round | **The first round at least 24 hours after publication** `[INV-171]`. The round follows from the time of publication, so there is nothing left to choose |
| What is published | Freeze hash, chain, round, its time, and the rule for the seed. In two places that keep their own timestamps |
| Who publishes | **Grey.** Nothing in the code sends anything |
| The value | Taken from two relays run by different organisations. The code checks that it is the hash of the signature, and that the round is the announced one. **It does not check the signature itself:** that needs a drand client |
| A second try | Only if the run is void. The reason and the void run are published with the result |

The program refuses a round that does not follow from the time, a value for another round, and a second seed in the same folder. **No beacon has been used yet.** The pilot used a fixed text on practice data, so its seed proves nothing.

**Streams.** Each random stream is seeded by SHA-256 of (seed, split, world, stratum, component, purpose). One more draw in one place never shifts another.

**Matching designs on honest loss.** Designs can only be compared at the same cost to honest pairs.

1. The target is **10% of honest credit withheld for any reason, weighted by dollars** `[INV-29, locked by Grey 2026-12-30]`.
2. If either design withholds more than that with no threshold at all, the target rises to the higher of the two *floors*, and both are set there. **This changes only the comparison. The 10% gate itself does not move.**
3. τ is raised until the target is met. **Pairs exactly at τ are all paid the same fraction of their credit**, chosen so that the loss is exactly the target `[Δ 6]`. Established pairs and newcomers are matched separately, on **all 12 honest strata in equal numbers**. The groups are what the *test* sees: a payee with a single customer has too few counterparties and counts as a newcomer.
4. **A second operating point, 5 points higher** `[INV-165]`. At a floor τ is zero and the score S does nothing, so rules about S cannot be judged there. **Each rule has one point at which it is judged, fixed now** (8.8). The other is printed and decides nothing `[Δ 6]`.

**A case worked by hand** `[Δ 6]` is in Annex F. `test_gate_b.py` checks that the code gives the same thresholds, losses and difference.

**A fault of mine, found by the first pilot** `[Δ 6]`. In v0.6's prototype the honest loss was 0.166 for "control only" against 0.228 for the full test. The audit saw the gap. I first took it for luck. When the first pilot of v0.7 showed 0.166 against 0.219 and voided F1, I looked for a cause and found two errors in the matching code:

- The loss was treated as a straight line in the fraction paid at τ. It is not one where a pair is paid more than it deserves, because the first part of the cut then costs that pair nothing. So "control only" was set to withhold too little.
- Calibration put single-customer payees with the newcomers, where the test puts them. The scoring of test worlds counted them as established.

**The first error let more attacks through under "control only" than equal treatment would, so it favoured my design**, in v0.6 and in the first pilot. The second only distorted the loss that was printed. Both are fixed. `test_gate_b.py` now sets thresholds on one world and scores the same world with the test code. The loss must equal the stated level, and does in 104 of 104 checks. The old code misses in all 104.

**Honest loss is matched on calibration worlds, so on new worlds it is still only nearly equal.** Two things deal with that:

- **Error of the thresholds.** The calibration worlds are drawn again 20 times with replacement `[INV-170]`, and all thresholds are set again each time. The variance this causes in an effect is *added* to its error. It does not shrink with more test worlds, because all of them share one threshold. The report prints its share for every rule.
- **A gap that is too large.** If the honest loss of two designs on the test worlds clearly differs by more than 2 points `[INV-169]`, the comparison is **void**, whatever its result.

### 8.7 Sample size and metrics

`power_calc.py`, with three invented inputs: components in one world correlate at 0.01 `[INV-96]`, two designs differ on 10% of components `[INV-114]`, and payment values spread by a factor that costs 2.72 in sample size once losses are weighted by dollars `[INV-159]`.

| Quantity | 100 worlds | **200 worlds (since v0.6)** |
|---|---|---|
| Effective components per stratum, each counted once | 3,774 | 7,547 |
| The same, weighted by dollars | 1,388 | 2,776 |
| Smallest detectable difference, one stratum | 2.38 points | 1.68 points |
| Averaged over the 13 attacks, if strata are independent | 0.66 | 0.47 |
| **Averaged, if the strata of a world move together** | 1.55 | **1.10** |
| F1, **one** attacker arm: chance of the right call at a true effect of 7 points | 0.64 | 0.91 |
| F1, **both** arms, as the rule requires `[Δ 6]` | 0.41 | **0.82 if the arms are unrelated, 0.81 at the very least** |

The fifth row is the one to plan by. After Holm's correction, a class that truly does nothing is dropped with probability 0.99. **v0.6 gave F1's power for one arm only.** F1 needs both, so the last row is the honest figure. It rises to nearly 1 at a true effect of 8 points. Margins stay at **2 points** for planted comparisons and **5 points** for adaptive ones `[INV-99 to 105]`.

Let ĉ be credit granted and ι credit deserved, per dollar.

| Metric | Formula |
|---|---|
| **Credit-weighted false accept (CFA)** | Σv(ĉ − ι)₊ / Σv(1 − ι) |
| **Credit-weighted false reject (CFR)** | Σv(ι − ĉ)₊ / Σvι |
| Contamination | Σv(ĉ − ι)₊ / Σvĉ |
| Lineage loss | Σv·\|share − merged share\| / Σv |

- **Primary: weighted by dollars**, as the formulas show. **Second:** each pair once (v = 1).
- Classes get equal weight, fixed before the test, until the honest sample shows their real shares.
- An uncertainty margin that was not recovered counts as withheld.
- Report CFA by attack and CFR by honest class. **Never only pooled.**
- **Horizon**. Falsifiers use credit still standing at **day 730**, against ι₇₃₀. The figures for days 30 and 365 are always printed beside it.
- CFR is split into REJECT, PRESUMED, INSUFFICIENT, and reductions through χ, the margin and each band.
- Contamination depends on how common dependence is. Report it at 1% and 10% `[INV-25]`, and at 39% and 89%. **The last two are reference points only.** They are the shares of x402 *transactions* and *dollars* that Visa/Artemis removed as wash and test activity to 21 April 2026. Neither is a share of dependent pairs.
- **R2 and R3:** two verifiers collect independently. Each collector feed is shared with probability 0, 0.5 or 1 `[INV-107]`. Report agreement on the verdict, Cohen's kappa and the gap in credit.
- Intervals are computed across worlds. Two samples of one world are not two worlds.

### 8.8 Comparisons and falsifiers

**Designs (13):** full; minimum rule; control only; tiers only; without each of the five weighted classes; the retired χ cut; no bands; plain χ with no margin; merged records.

Two v0.4 comparisons are gone. "No later monitoring" is the day-30 column. The "χ floor" is settled by Proposition 2(g).

`falsifiers.py` fixes the rules before any test world exists. For each claim, take the difference in CFA between the alternative and the full test, matched on honest loss, **one number per test world**. **Five outcomes are possible:**

> **Holds** if the interval lies wholly beyond the margin. **Fails** if it lies wholly short of it. **Unresolved** otherwise. **Not testable** if the two designs never differed in any world, in which case the run says nothing about the claim. **Void** if their honest loss was clearly unequal (8.6) `[Δ 6]`.

| Order | Claim | Judged on | Operating point `[Δ 6]` | Margin | If it fails |
|---|---|---|---|---|---|
| F4 | Inside M, nothing beats Φ_M | In-model attacks | Target | Cost clearly under 0.9 Φ_M in more than 5% of them `[INV-102]` | Stop and fix the model. No claim is tested |
| F1 | The design beats checking control alone | Ledger **and** newcomer arms. Both must pass | Target | 5 points | Report that the design is not shown to work. No other claim is made |
| F2 control, funding, recapture, behavioural | The class earns its place | Planted attacks, averaged | Target | 2 points | The fallback below |
| F2 price | The same | Planted | **One step above**, because price acts only through the score | 2 points | The fallback below |
| F3 | The score S adds to the tiers | Planted | **One step above** | 2 points | Call S a waiting list and not a signal |
| F5 | Newcomers are not shut out | Newcomer stratum, day 30 | Target | 25% withheld at most `[INV-103]` | Report. Change the newcomer policy |
| F6 | The product beats the minimum rule | Planted | **One step above** | 2 points | Use the minimum, which is simpler |
| F7 | Each of three locked choices is no worse than its alternative: scaled credit against the cut, bands against none, margin against the plain estimate | Ledger arm | Target | Worse by 5 points | **Report to Grey**, whose decision it is |
| F8 | How shared records are counted does not matter | All pairs | Target | 5% lineage loss, by dollars `[INV-106]` | Report both ways of counting |

*Target* means 10% honest loss, or the lowest level both designs can reach if that is higher.

**The F2 fallback** `[Δ 6]`. A class that fails F2 is dropped, unless it clearly earns 5 points against the attacker optimised on the ledger, at the same operating point. The five classes share the 5% error of the fallback. All its attackers are searched **before the freeze**, whether they turn out to be needed or not.

**If F1 or F4 closes the gate** `[Δ 6]`, nothing is claimed. The report still prints every effect with a plain 95% interval, under the word *descriptive*. That is promised here, before the run, so that it cannot be a later choice.

F2, F3, F6 and F7 share a 5% error rate by Holm's method. Φ_M is withdrawn as a practical guide if the median best attack costs under half of it `[INV-113]`.

*Openly stated.* I chose the ledger arms for F1 **after** seeing v0.5's prototype, where F1 would fail in the off-ledger arm. I fixed the operating points above after seeing v0.6's prototype, which gave results at both. The reason for each is structural: a claim about the score is judged where the score acts. Day 730 follows from Grey's taper.

### 8.9 Pilot run and the honest-loss floor `[Δ 6]`

`run_gate_b.py pilot` ran the whole protocol on practice data: 60 calibration worlds, matching, 19 attacker searches of 158 strategies, freeze, seed, 5 test worlds and the decision rules. The full output is in `pilot-output.txt`. **Every rate is invented `[INV-21]`. These figures describe my generator and must not be quoted as evidence.** With 5 worlds, no answer of a decision rule is a finding.

**The floor.** This is the honest credit withheld from established pairs at day 30 with no threshold at all, so it is the least this design can withhold.

| | Honest credit withheld |
|---|---|
| **Weighted by dollars (primary)** | **22.3%. Upper 95% bound 23.5%** |
| Each pair once | 21.9% |
| If every unpriced term is priced in time | 21.1% |
| With v0.5's stake band put back | 23.6% |
| Newcomers, weighted by dollars | 7.9% |

> **The 10% cap is missed by about a factor of two. The cap has not moved.** v0.6's prototype gave 21.3%, with an upper bound of 22.9%, on 20 calibration worlds and the old funding rule. The two are within chance of each other.

| Cause of the 22.3% | Points |
|---|---|
| A presumed fact nobody rebutted | 15.2. Of these, **13.7 involve one check: "matched pattern"** |
| The upper value of χ | 5.6 |
| Common funders below the cut | 1.5 |
| Stakes held in common | 0.0 |

Regular bots lose 58% of what they deserve, lenders 38%, reciprocal traders 37%, partial funders 34%. A plain established pair loses 9%.

**What the decision rules said, to show that they work:**

| Rule | Effect in the pilot | Outcome |
|---|---|---|
| F1, ledger arm | Attackers keep 75% against the full test and 100% against control checks alone | Clears the bar here, **but see points 1 and 2** |
| **F1, newcomer arm** | **99.9% against the full test, 99.5% against control checks alone** | **Fails, so F1 fails and nothing else may be claimed** |
| F4 | Nothing clearly beat Φ_M inside the model | Passes |
| F2 to F7 | Printed with plain intervals, under the word *descriptive* | Not tested |

**Six things Muse should know before the full run:**

1. **The good result of the ledger arm is probably too good.** The ledger arm may use every strategy the newcomer arm may. Yet its small search stopped at 75%, while the newcomer arm found one that keeps 99.9%. So 158 strategies are too few, and the 75% says more about the search than about the test. The same holds for the arm that may leave the ledger, where the search found 74%. A search of 3,518 will probably find the better strategy. **Expect F1 to fail in the full run, perhaps on both arms.**
2. **The result also depends on the rule I changed after seeing results.** With the old collector rule put back, the advantage in the ledger arm falls from 24.8 points to 3.5, with an interval that includes zero.
3. **One check causes most of the honest loss, and does the most work.** Without the behavioural class the floor falls to 9.5%. At nearly equal honest loss, undeserved credit on planted attacks then rises by 17 points. Measured rates must settle that trade.
4. **The score S still does not help.** One step above the floor, withholding *at random* let through 0.5 points less undeserved credit than a threshold on S, and so did the minimum rule. v0.6 showed the same, with larger gaps.
5. **Honest loss is now nearly equal.** For "control only" the gap on test worlds is 2.0 points with an error of 1.7. In the first pilot it was 5.3 with an error of 1.0, and voided F1.
6. **The assumptions behind the sample size survived.** Correlation inside a world came out at zero (assumed 0.01). Designs differed on 5% of planted components on average (assumed 10%), and by 0.29 and 0.005 in the two arms of F1 (assumed 0.5). *But* single comparisons were worse than assumed: up to 0.68 for one attack, and 0.65 for one adaptive comparison. The planted rules average over attacks. The adaptive one will have a wider interval than planned.

**The old-rule arm** `[Δ 6]`:

| F1 effect | Frozen collectors | Old rule |
|---|---|---|
| Ledger arm | +0.248 (0.142 to 0.355) | +0.035 (−0.017 to 0.087) |
| Newcomer arm | −0.004 (−0.017 to 0.010) | +0.015 (−0.002 to 0.032) |

The old file was not kept. `collectors_old.py` puts the old rule back from its description, and reproduces that run's calibration figures.

**Not exercised.** No collector here reports two facts from one record, so F8 came out as "not testable". The largest splits, of 100 and 1,000 wallets, exist only at full size.

**Runs made for this version:**

| Run | What it exposed | Change |
|---|---|---|
| 1 | Honest loss was not equal, and the rule against that voided F1 | Two errors in the matching code (8.6). Output kept as `pilot-output-run1-discarded.txt` |
| 2 | – | **Reported here** |

**v0.6's figures for "control only" are withdrawn**, because its matching code had the same errors. Its remark that the full test helps against "established-looking identities" is withdrawn too. It rested on the same comparison, and on a search with the weakness of point 1: it found 84% where the newcomer arm of the same run found 99.8%.

## 9. Decisions

| Decision | Status |
|---|---|
| ADMIT grants credit only | Settled by Grey, 2026-12-29 |
| Scaled credit v(1 − χ), no cut on χ | Settled by Grey, 2026-12-29 |
| No flat margin. A margin specific to the pair's uncertainty | Settled by Grey, 2026-12-30 |
| A graduated band under the funding threshold | Settled by Grey, 2026-12-30. The 5% starting point is mine |
| g(x) = x; the largest of the three; f inside ι | Settled by Grey, 2026-12-30 |
| Loss weighted by dollars first, per pair second | Settled by Grey, 2026-12-30 |
| 10% cap for established pairs, not relaxed to fit invented rates | Settled by Grey, 2026-12-30 |
| Clawback in full to day 365, smooth to zero at day 730 | Settled by Grey, 2026-12-30. The curve is mine |
| Unpriced terms are uncertain and recoverable | Settled by Grey, 2026-12-30. The fee, deadline and appeal are mine |
| The same taper looking back two years | Proposed by me in v0.6. **Settled by Grey, 2026-12-30: keep** `[Δ 3]` |
| Common funders judged one controller at a time | **Settled by Grey, 2026-12-30.** v0.6's sum was mine and is reversed `[Δ 3]` |
| Returns charged in ledger order | Mine, to answer the audit. For Muse `[Δ 1]` |
| Operating point of each rule, the F2 fallback, the 2-point limit on unequal honest loss | Mine. For Muse, before the plan is locked `[Δ 6]` |
| Whether newcomers should earn full credit at day 30 (8.9, point 2) | **Open. Not a decision for today: wait for measured rates** |
| Whether a matched pattern alone should block credit (8.9, point 1) | **Open. The same** |
| Falsifiers judged on ledger arms | Provisional. For Muse |
| Who appoints the adjudicator and the pricers, and who seals the file | Provisional: the venue granting credit |
| Recruiting the honest sample and red team | Designed separately, v0.4. Nobody has been contacted |

## 10. Limitations carried `[Δ 5]`

These are known and are **not fixed** in this version. The v0.7 brief asked for the must-pass items only.

| # | Limitation | What it means |
|---|---|---|
| L1 | **Off-ledger returns, and wallets nobody can link** | No design here sees them. This is the first limit to state wherever the test is described |
| L2 | The engine checks only part of the policy against the locked rules | A *signed* release could still change the taper, the band or τ. The venue and the publisher are trusted (3.1) |
| L3 | A used seal is refused only if the venue keeps its record of used seals between runs | A fresh engine without that record would accept the same file again |
| L4 | The reason given in a ruling on a passive holder is not checked | The adjudicator is trusted for it |
| L5 | `labels.py` stops with an error on a payment of amount 0 | It affects no planted case |
| L6 | **169 of 193 registered numbers are invented, and none has been checked against a primary source** | No rate, loss or cost in this document says anything about real payments |
| L7 | The 10% cap on honest loss is missed about twofold on invented rates (8.9) | The gate stays shut until measured rates are in |
| L8 | The second year of the taper cannot be tested on real agent payments before May 2027 (2.4) | Real-data results speak for returns up to day 365 |
| L9 | One funder behind shells that nobody can link looks like strangers (2.3) | Follows from judging each controller alone |
| L10 | Two equal payments with the same record cannot be told apart, so a return may stand against the wrong one (2.4) | The pair's total is right |
| L11 | A booking is made by the venue. Until it is, a return can be withheld from more than one payment | Errs towards withholding, and is corrected at the next review |
| L12 | The beacon's signature is not checked in the code (8.6) | Use a drand client |
| L13 | **The attacker search is far from exhaustive** (8.9, point 1) | Attackers may do better than any figure here |
| L14 | The third implementation of χ was written by me, from the text | Somebody else should still do it. The test file is ready (Annex E) |

## Annex A. Invented numbers

`parameters.csv` is the full register: 193 entries, of which 169 are invented, 13 are policy choices, 7 were read in a source but not checked against the original, 3 are structural and 1 is borrowed by analogy. **No collector rate has been measured.**

**How it is enforced**. Code asks for a number by name. There are no defaults: an unknown name, a wrong type or a value out of range stops the run. `test_boundaries.py` then checks two things:

1. **No loose numbers.** Eleven files of the release are searched for numbers that are not in the register. Allowed are 0, 1, 2 and positions in a list, and a short named list of mathematical constants: the 3 in the taper curve, tuple sizes, the steps of a numerical integral and the bytes of a hash. The runner, the power calculation and the tests hold a few display and loop numbers and are not searched.
2. **Every entry is really read.** The register records which file asks for which number while the whole release runs once at small size. An entry that names a file must have been read *by that file*. 169 entries pass, and 24 are marked `specification` because only the full run or the text uses them.

New since v0.6 `[Δ 6]`: the pilot's sizes (they replace the prototype's), the tolerance on unequal honest loss, the resampling of thresholds, the full run's background traders, and the beacon's constants (INV-169 to 173).

## Annex B. External sources and their status

| Source | Used for | Status |
|---|---|---|
| Coinbase same-address refusal; AntSeed 25% rule | Neighbours | Read by me, spot-checked by Muse |
| IRC §1091 | The 30-day wait before credit is final | Statute text read |
| MPP session page | Returned deposits | Read through a page reader |
| IFRS 15 paragraphs 70–72, in a [TRG staff paper](https://www.ifrs.org/content/dam/ifrs/meetings/2015/january/trg-rev/rev-rec/ap19-consideration-payable.pdf); the US equivalent is ASC 606-10-32-25 to 27 | Fair value of returns | Staff paper read through a page reader. **Read the standard before submission** |
| [Vovk, 2012](https://arxiv.org/abs/1209.2673) | Guarantee for one deployed τ | Read through a page reader. The formula was recomputed in `power_calc.py` |
| [drand specification](https://docs.drand.love/docs/specification/); [quicknet constants](https://docs.megaeth.com/developer-docs/vrf) | Beacon rounds and values `[Δ 6]` | Read through a page reader. The constants come from a third party's page. **Check them with a drand client before the announcement.** Not used yet |
| [Coinbase, launch of x402](https://www.coinbase.com/developer-platform/discover/launches/x402) | 6 May 2025 as the earliest date for real data `[Δ 3]` | Page read |
| Ling et al.; Agenstry; IETF settlement-records draft | Neighbours | Read through a page reader. IETF draft read in part. **Check before quoting** |
| Binance, NZX self-match prevention | Neighbours | Vendor pages, through a page reader |
| Visa/Artemis, 39% of transactions and 89% of dollars | Reference prevalence | Secondary. Computed from reported totals. **Primary not read** |
| Anduin fee and median | Costs | Read through a summariser. **Check before quoting** |
| La Porta et al., 1999; Cheng and Friedman, 2005 | Control and cash flow; motivation for PO7 | Index abstracts only. **Read the papers before submission** |

Dropped earlier: the step transaction doctrine, and Ray and Vohra. SEC Item 404 and IAS 28 went with v0.5's stake band.

## Annex C. Questions for Muse

1. **Ledger order (2.4).** Is there still an order of payments, not of judging, that lets a visible wash keep credit?
2. **Proposition 6 (2.4).** Are the four premises complete, and does the merging lemma hold in every case?
3. **Steps 1 to 8 (2.4).** Can you compute χ for `vectors-chi.json` from the text alone?
4. **Operating points and the F2 fallback (8.8).** Fair, given what I had seen when I fixed them?
5. **The rule that voids a comparison (8.6).** Is 2 points the right tolerance?
6. **The attacker search (8.9, point 1).** Should the wider arms start from the best strategies of the narrower ones? I recommend it. It costs almost nothing and can only make the attackers stronger. I have not done it, because it would change the design after two pilots.
7. **The full run.** F1 will probably fail on these invented rates. Is it better spent now, or kept until measured rates exist?

## Annex D. Neighbours and search log

| Neighbour | What it does | What it leaves open |
|---|---|---|
| [Coinbase x402 facilitator](https://docs.cdp.coinbase.com/x402/support/troubleshooting) | Refuses payments where payer and recipient are the same address | Two addresses with one owner |
| [x402 pull request 3910](https://github.com/x402-foundation/x402/pull/3910) (open when read) | Would make that a protocol rule | Same |
| [AntSeed AIP-4](https://aips.antseed.com/aip-4) and [reward policy](https://antseed.com/docs/reward-policies/) | Stops new reward points once proven wash volume reaches 25% of a seller's total | Provable loops only |
| [Ling et al., 2026](https://arxiv.org/html/2607.12575v1) | Classifies x402 settlements as fictitious, internal or unattributed | Measurement after the fact |
| [IETF settlement-records draft](https://datatracker.ietf.org/doc/draft-mih-agent-settlement-records/) | Reports one key signing for both sides | Says common control of two keys is "not detectable from the records" |
| [Agenstry ladder](https://agenstry.com/blog/payment-authenticity-independent-payers) | Grades payer independence per agent | No payer data for any scored agent |
| Self-match prevention ([Binance](https://developers.binance.com/docs/binance-spot-api-docs/faqs/stp_faq), [NZX](https://nzx.com/services/nzx-trading/self-match-prevention)) | Stops orders matching within a declared group | Relies on declared groups |

The search log of 2026-12-29 is Annex D of v0.3. **It lists topics, not exact queries or result counts, because I did not keep them.** That cannot be repaired afterwards. Before submission, repeat the search with exact queries, counts and dates saved, and cover the known gaps: patents, card-network rules on merchants using their own cards, UCP, Verifiable Intent, and the IETF draft in full.

## Annex E. Test cases for χ `[Δ 2]`

`vectors-chi.json` holds 217 small cases: transfers, owners, stakes, and the exact answers for o, the charges on earlier claims, and χ. An implementer needs this file and section 2.4, and no code.

`independent_chi.py` is such an implementation. It shares no code with the test or the labels, and finds the largest flow in another way, as the smallest cut, by trying every split of the owners. It agrees exactly on all 217. In 122 of them there are earlier claims, and in 57 the B term decides. **I wrote it myself, so it shows that the text is complete enough to compute from. It does not show that another reader understands it the same way.**

These were worked by hand before the code was run on them. T is always $100 from a to b on day 0.

| # | Case | o | R | B | χ |
|---|---|---|---|---|---|
| 1 | Nothing comes back | 0 | 0 | 0 | 0 |
| 2 | 40 comes back for nothing | 0 | 0.4 | 0.4 | 0.4 |
| 3 | The same, through a third party m | 0 | 0.4 | 0.4 | 0.4 |
| 4 | A real purchase of 100 the other way. T is real too | 0 | 0 | 1 | 0 |
| 5 | The same, but T bought half its value | 0 | 0 | 1 | 0.5 |
| 6 | The same, but T bought nothing | 0 | 0 | 1 | 1 |
| 7 | T bought nothing. The way home is b to m to a, both legs at full value | 0 | 0 | 0 | 0 |
| 8 | The same, but the leg b to m is a gift | 0 | 0 | 1 | 1 |
| 9 | T bought nothing. Three real purchases of 30 from b to a: **the pair is raised, not one transfer** | 0 | 0 | 0.9 | 0.9 |
| 10 | T bought nothing, and 250 comes back | 0 | 1 | 1 | 1 |
| 12 | k owns all of a and a quarter of b | 0.25 | 0.25 | 0.25 | 0.25 |
| 13 | Each company owns 60% of the other | 1 | 1 | 1 | 1 |
| 14 | A clean payment of 100 first. Then T, which bought nothing, and 100 comes back | 0 | 0 | 1 | 1 |
| 15 | T bought nothing, 100 comes back, and a clean payment of 100 follows | 0 | 1 | 1 | 1 |
| 16 | A payment of 60 first. T is real, and 100 comes back | 0 | 0.4 | 1 | 0.4 |
| 17 | One owner on both sides | 1 | 1 | 1 | 1 |

Case 7 shows a limit: only *one* other pair is taken at full value, so two false purchases in one chain hide a return (section 7, point 5). Case 11 in the file is a return on day 548. Its answer is the taper's exact value, so it is checked against the formula and not counted as worked by hand.

## Annex F. Matching, worked by hand `[Δ 6]`

Four honest pairs, all deserving full credit, with weights that add up to 1:

| Pair | Weight | Score S | Credit share with no threshold |
|---|---|---|---|
| p1 | 0.3 | 0.2 | 1 |
| p2 | 0.2 | 0.5 | 1 |
| p3 | 0.1 | 0.5 | 0.5 |
| p4 | 0.4 | 0.9 | 1 |

**Floor.** Only p3 loses anything: 0.1 × 0.5 = 0.05.

**Target 25%.** 0.20 more must be withheld. p1 has the lowest score and 0.30 to lose. So τ = 0.2, and pairs exactly at τ keep a third of their credit: 0.05 + 0.30 × ⅔ = 0.25.

**Target 45%.** p1 goes entirely, which makes 0.35. The next score is 0.5, where p2 and p3 have 0.20 + 0.05 = 0.25 to lose. 0.10 of it is needed, so τ = 0.5 and those two keep 60%. Check: 0.30 + 0.2 × 0.4 + 0.1 × (1 − 0.3) = 0.45.

**A rival with no score** gives full credit to all four. For 25% it must withhold a quarter from everybody.

**Two attacks**, weight 0.5 each: q1 deserves 0 and has S = 0.2; q2 deserves 0.5 and has S = 0.9. Undeserved weight: 0.5 + 0.25 = 0.75.

| Design at 25% honest loss | q1 | q2 | Undeserved credit |
|---|---|---|---|
| With the score | 0.5 × ⅓ | 0.5 × 0.5 | 0.4167 / 0.75 = **5/9** |
| No score | 0.5 × 0.75 | 0.5 × 0.25 | 0.5 / 0.75 = **2/3** |

At equal honest loss the score is worth 1/9 here.

**Why the loss bends.** Two pairs with the same score and equal weight. One deserves 1 and is paid 1. The other deserves ½ and is paid 1. Pay both the fraction m of their credit. The first misses 1 − m. The second misses nothing until m falls under ½, and then ½ − m.

| To withhold, out of 0.75 deserved | m, by hand | The straight line of v0.6 gave |
|---|---|---|
| 1/8 | **3/4** | 5/6 |
| 1/4 | **1/2** | 2/3 |
| 1/2 | **1/4** | 1/3 |
| 3/4 | **0** | 0 |
