# What deserves to keep running?

Imagine a script that converts a weekly export into a report. The first week, someone runs it by hand. By the third week it runs on a schedule. By the sixth, someone has stopped checking the original export and makes decisions from the report.

The script might still be the same twenty lines. Somewhere along the way, a person took responsibility for noticing when the numbers went stale. **When did they agree to that job?**

That is the question behind VibeGate. It is designed for one decision-maker who values the freedom to experiment and puts a high price on unexpected demands for attention. The [five checks](README.md) cover a few recurring sources of work. This essay explains the judgments around them. It adds no checks.

## What a label does to a decision

Call a retired script *abandonware* and its short life looks like a failure. Call it *disposable automation* and throwing it away sounds like good judgment. Both descriptions leave out what happened.

Suppose it took an hour to build, saved six hours and stopped working after two months. If the job had ended, it returned five hours. If the failure left a report silently out of date, the cost includes decisions made on stale information. Lifetime alone settles very little.

There are two questions here. The **axiological** question asks what makes the outcome valuable. Is it longevity, time saved, knowledge acquired, or the ability to walk away? The **phenomenological** question asks how the description changes the experience. A warning framed as a prediction of failure can make a promising experiment feel irresponsible. A reassuring GREEN can make an unresolved design choice feel settled. Either can change what gets built.

A useful test is to describe the same choice twice, once as a virtue and once as a vice. Try “disciplined simplicity” and “cutting corners.” Then name the consequence that would distinguish them. In the report example, can the reader tell which week the data covers?

## Attention has a schedule

An hour chosen for an experiment and an hour spread across six unexpected repairs have different costs. Each repair can require reconstructing a decision, finding a credential or remembering how a neglected service works. A small portfolio of tools can make competing claims on the same afternoon.

This makes paying for convenience a reasonable preference. It also makes “managed” a claim worth examining. Which recurring job disappears? Who handles a breaking change? What still interrupts the owner? A subscription that removes upgrades but requires frequent manual recovery may lose on the very measure that justified it.

The gate itself spends attention. If every warning takes a page to explain, dismissing warnings becomes a learned habit. The useful interruption is short enough to understand and specific enough to dispute.

## Give the work a term

A one-off assignment ends when the output is verified. A fixed-term contract might cover five months of reports. Permanent employment implies an ongoing responsibility even when the original work is finished. Software can move between these arrangements without anyone touching its code.

A deadline gives a tool a legitimate retirement date. Consequences still matter. A one-time conversion of the only copy of a file deserves a recovery plan. A permanent read-only display might be safe to ignore for weeks.

There is a practical way through the dilemma of needing reliability before trusting a tool and needing evidence of value before investing in reliability. Run it alongside the old workflow for a while. Before retiring the fallback, ask what happens if tomorrow’s run fails silently. That answer tells you where reliability work would pay off.

## Bulk, then cut

Exploration and commitment reward different behavior. During exploration, spend cheap effort on alternatives that might change the decision. During contraction, keep the knowledge and discard implementation that has no continuing purpose.

For the weekly report, start by checking whether an export already exists. Try a difficult sample before designing storage. Compare a manual import with a scheduled one. If a date printed on the report and a manual command solve the problem, the scheduler can go. If a missed report has serious consequences, test the failure path before depending on automation.

The stopping rule matters. Another experiment earns its time when a plausible result would change the choice. Curiosity is also a valid reason to continue. In that case, learning is the goal and the experiment can stay separate from the daily workflow.

## What becomes cheaper when an agent writes code?

A power tool may save enough human effort to justify its upkeep. If a pair of scissors could make the same precise cuts in seconds, the calculation would change. AI can change the labor cost of writing a narrow implementation. The cost of establishing that it stays correct can remain high.

A straightforward conversion with representative examples might be easier to own as a few local functions than as a configurable framework. A changing login protocol is a different proposition. Generating its current behavior leaves someone responsible for the next change.

**Generate what is cheap to specify and verify. Offload what is expensive to keep correct.** Count the updates, backups and recovery work that come with the offload. Either choice can leave the smaller obligation.

## Responsibility, trust and the cost of enforcement

A society can teach civic responsibility, ask people to declare income, check selected declarations against independent records and enforce a legal minimum. A perfectly accurate tax calculator can still process an inaccurate declaration. Auditing every transaction also imposes costs on people who already comply.

The analogy helps separate responsibilities in software. The [skill](skill/SKILL.md) teaches judgment. Project notes preserve commitments. Python applies rules to declared answers. A scan can challenge some claims. A successful build answers a narrower question about a particular environment. Default CI advises. A real prohibition, such as a limit on deployment authority, needs control over the action itself.

Trust runs both ways. An agent that overlooks costly obligations loses credibility. A gate that repeatedly interrupts harmless work teaches its owner to bypass it. Reduce supervision where comparable work has demonstrated reliability. Reconsider that evidence when the task, model or permissions change.

An incident can justify a local reminder, a better test or a general rule. Ask what evidence was available before the failure and whether the proposed intervention would have changed the action. Include the cost of applying it to ordinary work. An issue describing a consequential miss or an unnecessary warning can preserve that evidence without a ledger of every decision.

## An engineering counterpart should disagree

The owner can often recognize the value of a project more easily than a hidden maintenance obligation. An unnecessary warning may take seconds to correct. A missed obligation may surface months later, after other work depends on it. That asymmetry favors candid warnings while commitments are still reversible. It also puts a limit on them. A warning that deters learning has a real cost.

A useful disagreement sounds like this.

> The scheduled report will keep showing last week’s numbers if the export fails. A manual import with the source date visible would cover the next five reports. If unattended delivery matters, test a missed export before retiring the manual route.

The agent owns the work of investigating assumptions and explaining consequences. The human decides whether unattended delivery is worth the responsibility. Neither a passing check nor an unanswered question supplies consent.

## Why publish a design for one person?

Someone who enjoys operating infrastructure might make the opposite choice about the same service. Both decisions are more informative when the authors preserve the assumptions that led to them. If everyone generalizes first, readers may see the same compromise repeated and lose the alternatives that produced it.

Independent perspectives help when their reasoning can be compared and challenged. Distinctiveness alone gives no guarantee of accuracy. Make the preference explicit, expose factual assumptions to correction and let readers decide what transfers. The [decision history](DESIGN_RATIONALE.md) records how those judgments shaped this implementation.

**Would this still earn its place if nobody else ever cloned the repository?**
