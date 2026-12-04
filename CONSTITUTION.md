# Spicelab constitution

These are decision rules, not a checklist of patterns. A rule earns its place by changing a decision. Work inside a stable model needs no new modeling ritual.

## 1. Purpose and scope

Spicelab is a code-first laboratory for studying and experimenting with electronics. Its purpose is to make circuit construction, simulation, measurement, physical assembly and experimentation easier, reproducible and trustworthy.

- The laboratory serves the experiment, not the other way around. Implement capabilities in response to actual experimental needs.
- Keep reusable tooling in `spicelab/` and concrete circuits, models, experiments and their electrical tests in `electronics/`. The toolkit must not depend on a particular learning circuit.
- Preserve the owner's control of circuit design and learning. Do not invent or complete unrelated circuits merely to demonstrate tooling.
- Prefer ordinary Python and existing electronic-design and scientific-computing libraries. Do not build a new simulator, general-purpose CAD framework, DSL, optimizer or GUI editor without an explicit requirement and evidence that existing solutions are inadequate.

## 2. Design order and strategic design

Agree on the language and bounded context first; identify the model and its invariants; define the use cases and the ports they need; implement adapters last. Do not derive the domain from a framework's API, file format or data storage.

- **Ubiquitous language.** Code, tests and documentation use the same vocabulary within a bounded context. Name a concept before giving it a type. Resolve ambiguous meanings instead of encoding ambiguity.
- **Glossary.** Record consequential domain terms and meanings. Agents may propose terminology; the owner approves changes to domain meaning. Do not introduce a new glossary entry for routine implementation details.
- **Subdomains.** Invest modeling effort where the laboratory's rules and semantics justify it; delegate generic mechanisms such as numerical solving, plotting and routing where possible.
- **Bounded contexts.** Circuit topology, simulation, experimental measurement and physical realization have distinct responsibilities and potentially different representations. Identify actual semantic boundaries rather than assigning a bounded context to every folder. Do not force a single model where the meanings diverge.
- **Context map.** Where contexts interact, record who owns each contract and where translation occurs. Use an anti-corruption boundary when an external representation would otherwise distort the local model. Conform deliberately where translation adds no value.
- **Discovery.** Resolve new domain concepts, invariants and boundaries with the owner and appropriate technical evidence. Use lightweight discovery when understanding is missing, not as a ceremony for every change.

In particular, distinguish the device under test from its test bench; logical terminals from physical pins; electrical connectivity from physical geometry; a model from a manufactured component; nominal values from measured or sampled values; and a simulation result from an experimental observation.

## 3. Tactical design: behavior and invariants

- **Entities and value objects.** Use identity where it matters across changes (for example, a component instance); use values where equality by contents suffices. Introduce types to protect real rules, not to decorate primitive values.
- **Aggregates.** Use an aggregate only for a genuine transactional consistency boundary. Protect its invariants through one root, keep it small, reference other aggregates by identity and change one aggregate per transaction. Coordinate independent transactional boundaries explicitly. Revisit the boundaries if an invariant seems to require atomic changes across them. Do not impose aggregate or eventual-consistency machinery on numerical arrays, stateless calculations or ordinary circuit composition.
- **Behavior and invariants.** Put rules with the model that owns them. Use domain services or pure functions where a behavior belongs to no single entity. Do not hide domain policy in adapters or scatter it among entry points.
- **Events, policies, factories and repositories.** Use these patterns when meaningful domain facts, reactions, nontrivial construction rules or persistence requirements warrant them. An event is a domain fact, not a message-bus API; repositories are aggregate retrieval/persistence ports, not arbitrary query interfaces. Do not introduce any of these patterns by default.
- **Invalid states.** Prefer meaningful types, explicit alternatives and validation at the appropriate boundary. Unknown or unsupported states must remain distinguishable from valid ones.

## 4. Hexagonal architecture

1. Dependencies point inward. Domain rules do not depend on application frameworks, simulator APIs, plotting backends, storage or transport. Use cases depend on the domain and required ports; adapters implement those ports; the composition root wires them together.
2. The consumer owns the port. Define contracts in the language of the code that needs the capability. Translate external types at meaningful boundaries. Do not create a port merely to wrap every third-party function.
3. Adapters implement mechanisms, not policy. Keep SKiDL, InSpice/ngspice, bblayout and Matplotlib integrations inside the appropriate toolkit adapters, respecting the enforced import rules. Concrete circuit scripts may use SKiDL as intended. General-purpose scientific data structures and algorithms are allowed where they express domain calculations without introducing infrastructure coupling.
4. Use cases coordinate operations; the domain expresses scientific and electrical rules. Keep CLI and GUI entry points thin.
5. Prefer a functional core: supply observations, time and randomness explicitly where practical. Keep I/O and simulator lifecycle at the appropriate boundary. Do not promise isolation or concurrency that a dependency cannot provide.
6. Avoid infrastructure by default. No dependency-injection framework, event bus, service, database or new abstraction without a concrete need. Evaluate dependency API, maintenance, licensing and actual capability before adding or replacing a library.

## 5. Scientific and numerical integrity

- **Physical meaning is a contract.** Preserve units, independent variables, signal identity, sign conventions, complex-valued AC responses, and actual numerical sampling. Never substitute an index for a physical coordinate or silently discard information.
- **No imaginary guarantees.** Distinguish analytical results, numerical simulations, statistical estimates and physical measurements. A convergent simulation is not experimental validation. Identify approximations, operating assumptions, numerical error and model limitations.
- **Model provenance.** Distinguish idealized, generic, manufacturer-supplied and experimentally fitted models. Record provenance and applicable conditions. Never manufacture datasheet parameters or present approximate models as verified parts.
- **Explicit uncertainty.** Tolerances do not establish probability distributions. State distribution assumptions, correlations, seeds and relevant parameters. Preserve failed and nonconvergent trials. Do not equate modeled yield with manufacturing yield or sampled extrema with guaranteed bounds.
- **Measurement validity.** Account for nonuniform sampling, startup transients, missing signals and invalid measurements. An undefined measurement is not zero. Declare analysis windows and sign conventions where they affect interpretation.
- **Failure is information.** Missing models, invalid inputs, unsupported devices and convergence failures must be reported, not disguised by fallback values, fabricated results or silently relaxed constraints.

## 6. Electrical and physical invariants

- Circuit composition must preserve unique instance identities, intended connectivity and internal net isolation. Repeated builds under the same conditions must not accidentally inherit previous circuit state.
- The physical representation must include only physically intended components and interfaces. Simulation fixtures and behavioral elements cannot silently become real parts.
- A package name does not establish a pinout. Logical-to-physical pin mapping, polarity, lead geometry and board topology must be verified or explicitly reported as unknown.
- Electrical equivalence and physical realizability are hard constraints on layouts. No optimization score can compensate for a short, missing connection, invalid pin mapping or impossible placement.
- A successful plan must pass the supported verification checks. Clearly distinguish those checks from physical inspection and electrical safety or performance verification that has not been performed.
- Optimization must respect electrical ratings, inventory constraints and explicit objectives. Report infeasibility and the scope of the search. Do not claim global optimality without proof.

## 7. Execution, testing and evidence

- Start with the current implementation, contracts and tests. Reproduce defects when possible; identify the underlying cause before changing behavior.
- Test domain rules independently of infrastructure. Use fakes where they enable fast feedback; run representative behavioral contracts against the real adapters too.
- For numerical or electrical claims, prefer analytical reference circuits, physical laws, independently derived expectations and real ngspice integration tests. Use property tests when a genuine invariant can be stated.
- Regression baselines complement independent correctness tests; they do not establish that a circuit is correct. Change a baseline only for a justified, documented semantic change.
- Never weaken assertions, alter tolerances, disable checks, mock required integration behavior or conceal failures merely to obtain a passing test suite.
- Keep tests reproducible. Record the configuration and seed where stochastic behavior matters.
- Report commands actually executed and their outcomes. Distinguish static inspection, automated tests, manual inspection and physical measurements. Do not claim verification for an untested platform or GUI.

## 8. Model evolution and authority

- Investigate conflict before patching. If a requirement does not fit the model, determine whether the model is incomplete, an invariant changed or the requirement belongs elsewhere. Do not hide semantic conflicts behind flags or adapter workarounds.
- Change boundaries deliberately when language, ownership or consistency requirements change. Update relevant contracts and documentation alongside the model.
- Preserve published semantics and formats, or provide an explicit compatibility or migration strategy. Do not silently reinterpret existing results, units, identities or artifacts.
- The owner retains authority over scientific assumptions, domain meanings, scope and architectural trade-offs. Agents may propose and investigate alternatives, and make routine implementation decisions within approved contracts. Surface consequential unresolved decisions for review rather than presenting guesses as settled.
- Record consequential architectural decisions and rationale in an ADR or equivalent durable document when they affect future work. Avoid documentation rituals for minor changes.

## 9. Working rules and enforcement

- Triggers, not project size, determine modeling work: new concepts, changed meanings, challenged invariants or crossed boundaries. Routine work within a stable model requires no new modeling ceremony.
- Apply the smallest model and change that solve the actual problem. Keep changes focused. Do not create placeholders, speculative scaffolding or unrelated refactors.
- Block on evidence, not taste. Violated invariants, enforced dependency rules, approved decisions and published contracts are grounds to block a change. Stylistic or architectural preferences require a concrete reason. Unresolved semantic changes require owner review.
- Automate enforceable rules: forbidden imports, domain invariants, adapter contracts, numerical regression and layout connectivity. Assess vocabulary, context boundaries and design quality through concrete examples and human review.
- Read this constitution before work. Operational instructions in AGENTS.md and task descriptions implement it; they do not silently waive it. When a requested change conflicts with an article, identify the conflict and seek an explicit owner decision. Continue unaffected work where possible.
- Amend this constitution only as an explicit, reviewable change approved by the owner. Never weaken it as an incidental part of implementing a task.

