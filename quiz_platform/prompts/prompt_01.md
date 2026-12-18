# Technical feasibility study: Extensible browser-based team quiz platform

## Objective

We organize a team-based quiz with nine distinct categories, several of which require unconventional input interfaces, scoring algorithms and game mechanics.

I want to investigate whether an existing open-source quiz platform can be extended to accommodate our requirements or whether developing a dedicated application from scratch would be more appropriate.

Your task is to conduct this investigation independently, based on actual source code, documentation, architectural analysis and small technical experiments where useful.

**This is an investigation and evaluation task, not yet an implementation project.**

## 1. Working instructions

Work as autonomously as possible.

- Do not ask for confirmation before routine steps.
- Make reasonable technical decisions independently.
- If requirements are ambiguous but do not prevent meaningful progress, document your assumptions and continue.
- Investigate alternative solutions when you encounter technical blockers.
- You may clone repositories, create isolated development environments, install project-local dependencies, run tests and build small proof-of-concept implementations.
- Do not make unnecessary system-wide changes, install global dependencies or modify unrelated existing projects.
- Do not deploy anything publicly, purchase services or use paid APIs without explicit approval.
- Keep external repositories separate from your own analysis and prototype code.
- Record relevant findings as you progress.
- Only interrupt me if an essential decision, missing permission or technical blocker genuinely prevents further meaningful progress.

Do not stop after presenting an investigation plan. Execute the investigation.

## 2. Candidate platforms

Initially investigate the following projects:

- QuizDock: https://github.com/quizdock/quizdock
- Buzrr: https://github.com/buzrr/buzrr
- Quaesito: https://ggirelli.github.io/quaesito/
- Quizz: https://github.com/Lawndlwd/quizz

These candidates were identified during a preliminary discussion. Their availability, documented features and suitability have not yet been independently verified.

Verify the repositories and their actual functionality. If a link is incorrect, try to locate the correct project. If a project does not exist, is abandoned or is clearly unsuitable, document this and move on.

Also independently search for additional promising open-source alternatives. Do not restrict the investigation to the four initial candidates.

Include a dedicated implementation from scratch as a reference alternative, particularly using:

- Python and NiceGUI
- Python with FastAPI and a separate frontend
- Other architectures if you identify compelling advantages

Do not assume that Python is necessarily the best choice. However, I have substantial Python experience and would prefer an architecture that I can understand, maintain and extend myself.

## 3. General application requirements

The intended application is a browser-based quiz system for an in-person event with multiple competing teams.

The application should ideally provide three interfaces:

### Team interface

- Accessible through a standard mobile browser.
- One device per team should be sufficient.
- Teams join using a session code, link or QR code.
- No mandatory personal accounts.
- Category-specific answer interfaces.
- Secret submission of answers where required.
- Clear feedback on submission status.
- Protection against accidentally submitting multiple answers.
- Reconnection after temporary connection loss.

### Quizmaster interface

- Create and manage quiz sessions.
- Register and manage teams.
- Select and start questions and categories.
- Control submission deadlines.
- Open and close answer submission.
- Inspect submitted answers.
- Manually assess answers and assign points.
- Override automatic scoring decisions.
- Correct previous decisions and recalculate scores.
- Display intermediate and final rankings.

### Presentation interface

- Optional separate browser window for a projector or large screen.
- Display questions, timers, solutions and rankings.
- Reveal answers and results at the discretion of the quizmaster.
- Never reveal secret answers prematurely.

The application should preferably be self-hostable using Docker or another straightforward deployment mechanism.

It should be possible to run it on a Linux laptop, local server or potentially a Raspberry Pi.

A fully local deployment without an internet connection would be desirable, except for optional external AI services.

The existing quiz presentation should remain usable. Replacing the complete presentation workflow is desirable but not a strict requirement.

## 4. Quiz categories and scoring requirements

### 4.1 Estimation — Schätzen

Teams submit numerical answers independently and simultaneously.

There are two variants.

**Linear estimation**

The error of team i is:

`error_i = abs(answer_i - correct_answer)`

**Logarithmic estimation**

The error of team i is:

`error_i = abs(log(answer_i) - log(correct_answer))`

Logarithmic estimation requires strictly positive values.

For both variants:

- Rank teams by their errors.
- Assign points based on ranking, not the numerical magnitude of the error.
- Make the mapping from ranking to points configurable.
- Handle ties consistently.
- Do not reward submission speed.
- Keep answers secret until submissions are closed.

Exact tie-breaking and point-distribution rules have not yet been finalized and should therefore be configurable.

### 4.2 Ordering — Ordnen

Teams receive a set of elements and must arrange them in the correct order.

The intended game has two phases:

**Phase 1: Initial ordering**

Teams arrange all elements, preferably using a drag-and-drop interface, and submit their ordering.

**Phase 2: Correction by deletion**

After the correct ordering has been revealed, teams may remove elements from their original submission until all remaining elements are in the correct relative order.

Teams must not be allowed to rearrange elements or add previously unsubmitted elements during this phase.

Each remaining element earns one point.

Example:

- Correct order: A, B, C, D, E
- Submitted order: B, A, C, E, D
- Valid remaining subsequence: B, C, E
- Score: 3 points

The interactive second phase is desirable because it is part of the game experience.

However, if supporting it requires disproportionately large modifications to an otherwise suitable platform, we could replace it with an automatic calculation of the longest correctly ordered subsequence.

For distinct elements, this can be implemented by mapping elements to their positions in the correct ordering and calculating the longest increasing subsequence (LIS).

Distinguish between the interactive implementation and the automatic alternative in your evaluation.

### 4.3 Google

This category is evaluated manually by the quizmaster.

No category-specific automatic scoring functionality is required.

However, the platform must support manual point assignment, including points that are independent of automatically evaluated questions.

### 4.4 Round it goes

This is a turn-based elimination game.

Teams take turns naming elements belonging to a specified category.

Requirements:

- Maintain a cyclic turn order among active teams.
- Each team has 60 seconds to provide a valid answer.
- An answer must belong to the requested category.
- Previously accepted answers must not be repeated.
- Teams that cannot provide a valid answer within the time limit, or submit an invalid or repeated answer, are eliminated.
- Eliminated teams are removed from the turn order.
- Points are assigned according to elimination order.
- The final remaining team wins.
- Maintain a visible history of previously accepted answers.

Answer validation is potentially complicated because we want to accept spelling variations, typos, synonyms and equivalent names.

A simple exact-string comparison is insufficient.

Investigate the following implementation levels:

1. Fully manual category scoring.
2. Automated turn management, timer, answer history, elimination and ranking, with manual answer validation.
3. AI-assisted validation, including semantic duplicate detection.
4. Fully automated validation, if genuinely feasible and reliable.

Option 2 is currently the preferred practical solution, but this is not a final decision.

The quizmaster should retain control over elimination decisions.

Evaluate how well each platform supports stateful, turn-based game mechanics as opposed to conventional independent quiz questions.

### 4.5 Keynes’ Beauty Contest

All teams simultaneously and secretly submit a numerical answer.

After submissions close, calculate:

`target = (2 / 3) * mean(all_submitted_answers)`

Then calculate for every team:

`error_i = abs(answer_i - target)`

Rank teams according to their errors and assign points based on ranking.

Requirements:

- The correct target depends on all submitted answers.
- Scoring must only happen after submissions close.
- Submitted answers remain secret until the quizmaster reveals them.
- Configurable ranking-based point distribution.
- Display the calculated mean, target, individual answers and ranking.
- Missing submissions must be handled explicitly.

This category is an important architectural test: the scoring system must be able to access the answers of all teams, rather than evaluating each submission independently.

### 4.6 Compression Challenge

Each team selects a champion.

The champion is shown a binary pixel-art pattern, for example a 5 × 5 grid of black and white pixels.

The champion must describe the pattern to their team within a fixed time or using a limited number of words.

The remaining team members reconstruct the original pattern.

All teams reconstruct the same original pattern simultaneously.

The team interface should provide an interactive grid:

- Each pixel can be toggled between black and white by tapping or clicking.
- Grid dimensions should be configurable.
- The original pattern must not be visible or otherwise accessible through the normal team interface.
- The reconstructed pattern is submitted as a binary matrix.
- The quizmaster can control the submission deadline.

Scoring:

`score = number_of_matching_pixels(original, reconstruction)`

For a 5 × 5 grid, the maximum score is 25.

The algorithm is equivalent to the total number of pixels minus the Hamming distance.

After scoring, it would be desirable to display the original pattern, each reconstruction, incorrect pixels and the resulting scores.

A separate digital champion interface is optional. The original pattern could also be distributed through external means.

This category is an important test of whether a platform supports fundamentally new interactive answer components, rather than merely additional scoring functions.

### 4.7 Clip Quiz

A video clip is shown.

Teams subsequently answer several questions about details appearing in the video.

Requirements:

- Multiple subquestions per clip or round.
- Free-text and potentially numerical answers.
- One point per correct answer.
- Manual assessment of answers.
- Optional AI-assisted assessment.

Even though numerical questions could be scored automatically, a consistent manual assessment workflow for the entire category is acceptable and currently preferred.

The video itself may be presented externally. Native video playback is desirable but not mandatory.

### 4.8 Mystery Shot

Teams receive a mixed shot consisting of three ingredients and must identify those ingredients.

Each correctly identified ingredient earns points.

Requirements:

- Multiple free-text answers per team.
- The order of the ingredients does not matter.
- Each correct ingredient can only earn points once.
- Accept spelling variants, alternative names and equivalent ingredient descriptions.
- Manual assessment and optional AI assistance.

Do not assume that exact-string equality is a sufficient scoring mechanism.

### 4.9 Music Quiz

A medley of songs is played.

Teams must identify the song titles and artists in the correct sequence.

Requirements:

- Multiple structured answers per team.
- Each song has at least two answer fields: title and artist.
- Preserve the ordering of the songs.
- Award separate points for correctly identified titles and artists.
- Accept reasonable spelling variations and typos.
- Support configurable acceptance of individual artists in collaborations and featured performances.
- Manual assessment and optional AI assistance.
- Flexible correction of automatically suggested scores.

The exact acceptance policy for partially identified collaborations should be configurable rather than hardcoded.

Native audio playback is desirable but not mandatory.

## 5. Flexible and fair free-text evaluation

Several categories require semantic rather than purely syntactic answer assessment.

Examples include:

- Spelling mistakes.
- Alternative spellings.
- Abbreviations.
- Synonyms.
- Translated terms.
- Alternative names for ingredients.
- Artist names and collaborations.
- Semantically equivalent answers.
- Detection of repeated answers in Round it goes.

Investigate the feasibility of a layered assessment system:

1. Text normalization.
2. Explicit accepted aliases.
3. Exact matching after normalization.
4. Fuzzy matching, for example using RapidFuzz.
5. Optional semantic matching or LLM-assisted evaluation.
6. Manual review and correction.

Do not assume that fuzzy matching alone is sufficient. Orthographically similar answers may refer to different entities, while semantically equivalent answers may have very different spellings.

### AI-assisted evaluation

Investigate whether the platforms could integrate an optional LLM-based assessment module.

The primary goal is fairness and consistency across teams, not maximizing the degree of automation.

An appropriate workflow could involve:

- Collecting all teams' answers to a question.
- Removing team identities and existing scores.
- Normalizing and deduplicating identical answers.
- Submitting the answers together with the reference solution and explicit assessment criteria.
- Receiving structured assessment results.
- Applying identical decisions to identical or explicitly equivalent answers.
- Presenting uncertain or disputed cases to the quizmaster.
- Allowing the quizmaster to approve or override all decisions.
- Persisting the assessment decisions and their rationales.

Consider:

- Model nondeterminism.
- Sensitivity to answer ordering.
- Inconsistent treatment of semantically equivalent answers.
- False positives and false negatives.
- Hallucinations.
- Prompt injection through team-submitted answers.
- Structured model outputs.
- Reproducibility and caching.
- Response latency.
- API costs.
- Local models versus external APIs.
- Internet connectivity requirements.
- Privacy.
- Human review workflows.

For Round it goes, distinguish between real-time answer validation and retrospective batch assessment. The requirements and potential consequences of incorrect decisions are different.

AI integration is optional. A platform should not be rejected solely because it lacks native AI support, provided that manual assessment works well and AI assistance could reasonably be integrated later.

Do not call paid AI services during this investigation.

## 6. Technical investigation

For each promising candidate, inspect the actual repository and determine:

### Project health

- License and implications for modifying and redistributing the project.
- Recent development activity.
- Release history.
- Maintenance status.
- Community and contributor activity.
- Documentation quality.
- Test coverage and test infrastructure.
- Dependency health.
- Ease of installation.
- Docker support.

### Architecture

- Programming languages and frameworks.
- Frontend and backend architecture.
- Database and persistence layer.
- Communication protocol.
- Real-time synchronization mechanism.
- Session and team management.
- Authentication requirements.
- Separation between game logic and presentation.
- Question definitions and data models.
- Answer representation.
- Scoring architecture.
- Game state representation.
- Support for multi-phase and turn-based games.
- Extensibility mechanisms.
- Manual scoring functionality.
- Separation of quizmaster, participant and presentation interfaces.

### Extension effort

Identify the actual source files, classes, functions, database models and frontend components that would need modification to implement our categories.

In particular, investigate whether the architecture supports:

- New question types without modifying the entire game engine.
- Custom frontend input components.
- Arbitrary structured answer payloads.
- Custom scoring functions.
- Access to all teams' answers during scoring.
- Deferred scoring.
- Ranking-based rather than correctness-based points.
- Scoring independent of submission speed.
- Multi-stage questions.
- Persistent state across multiple game stages.
- Turn-based elimination mechanics.
- Manual overrides.
- Recalculation of scores.
- Optional external assessment services.
- Server-side protection of secret solutions and submissions.

Distinguish between an architecture that is theoretically extensible and one that is practically easy to extend.

Identify architectural assumptions that conflict with our requirements.

Do not rely solely on README files, marketing descriptions or screenshots.

## 7. Practical experiments

Use a staged investigation to avoid spending excessive time on unsuitable platforms.

### Stage A: Initial screening

Investigate all initial candidates and any additional promising projects.

Identify obvious architectural, licensing or maintenance problems.

Shortlist the strongest candidates.

### Stage B: Source-code analysis

Perform a deeper architectural analysis of the shortlisted candidates.

Where feasible, install and run them locally and execute their existing tests.

### Stage C: Targeted proof of concept

For the strongest candidates, investigate uncertain or particularly important extension points through small isolated experiments where useful.

Prioritize:

1. **Keynes’ Beauty Contest:** Can scoring access all submitted answers and derive a shared target before assigning points?
2. **Compression Challenge:** Can a new interactive grid component submit a binary matrix and receive a custom score?
3. **Ordering:** Can a question contain two distinct phases, with restricted modifications to the original submission?
4. **Round it goes:** Can the game engine support persistent turn-based state, timeouts and elimination?
5. **Manual assessment:** Can the quizmaster review, override and recalculate scoring decisions?

It is not necessary to fully implement these categories during the investigation.

Only build prototypes when they provide meaningful evidence or resolve architectural uncertainties.

Keep all experimental modifications isolated and documented.

If practical execution is blocked, continue with static source-code analysis and clearly distinguish verified functionality from inferred feasibility.

## 8. Comparison with a dedicated implementation

Evaluate the alternative of developing our own application.

Propose a suitable high-level architecture covering:

- Browser-based team clients.
- Quizmaster interface.
- Presentation interface.
- Session management.
- Shared game state.
- Real-time communication.
- Persistent storage.
- Modular category implementations.
- Scoring functions.
- Manual review workflows.
- Optional AI assessment.

Consider NiceGUI, FastAPI with a separate frontend, and other appropriate alternatives.

Assess which existing components and libraries could eliminate the need to develop common infrastructure from scratch.

Investigate whether a minimal initial application focused exclusively on answer submission and scoring would be significantly simpler than a full quiz presentation platform.

Distinguish between:

- Minimal viable scoring application.
- Full browser-based quiz platform.
- Long-term maintainable application supporting future categories.

Do not implement the dedicated application yet.

## 9. Evaluation criteria

Create a feature matrix with candidates as columns and requirements as rows.

Evaluate each quiz category individually, including the distinction between mandatory and optional functionality.

Use the following classifications:

- **Native:** Supported directly.
- **Configuration:** Can be implemented through existing configuration.
- **Minor extension:** Small, localized code changes.
- **Moderate extension:** New modules or components with limited architectural changes.
- **Major extension:** Significant changes across multiple parts of the application.
- **Architectural conflict:** Existing assumptions make implementation particularly difficult.
- **Unverified:** Insufficient evidence to assess reliably.

For every nontrivial assessment, explain the reasoning and reference the relevant implementation.

Additionally, compare candidates regarding:

- Initial development effort.
- Long-term maintenance effort.
- Complexity of adding future categories.
- Risk of diverging from upstream development.
- Suitability for a Python-experienced developer.
- Suitability for AI-assisted development with Codex.
- Reliability during a live event.
- Ease of deployment.
- Offline operation.
- User experience on mobile devices.
- Manual assessment workflow.
- Licensing.
- Overall architectural suitability.

Provide approximate implementation effort in developer-days or developer-hours, distinguishing between:

- Initial setup.
- Individual category implementations.
- General infrastructure changes.
- Manual assessment workflows.
- Optional AI integration.
- Testing and reliability improvements.

Use ranges and explicitly state the assumptions and uncertainty behind estimates. Avoid artificial precision.

If you use a weighted numerical ranking, make the weights transparent and explain whether reasonable changes to them would change the recommendation.

## 10. Deliverables

Create a clearly organized investigation directory with at least the following deliverables:

- `README.md`: Purpose, structure and instructions for navigating the investigation.
- `REPORT.md`: Comprehensive technical analysis and comparison.
- `FEATURE_MATRIX.md`: Detailed feature and category comparison.
- `EFFORT_ESTIMATES.md`: Estimated implementation and maintenance effort.
- `AI_ASSESSMENT.md`: Analysis of fair and consistent free-text assessment.
- `RECOMMENDATION.md`: Final recommendation and reasoning.
- `experiments/`: Any relevant proof-of-concept code and experiment documentation.

You may reorganize these deliverables if another structure is more appropriate.

Record repository URLs, analyzed commit hashes, relevant source-code locations and experiment results so that the findings are reproducible.

Clearly distinguish:

- Facts verified by running the software.
- Facts verified through source-code inspection.
- Claims from documentation.
- Architectural inferences.
- Unverified assumptions.

## 11. Final recommendation

At the end of the investigation, provide a concrete recommendation:

- Which existing platform is most suitable, if any?
- Which requirements make other platforms unsuitable?
- Which categories would be particularly difficult to implement?
- Is extending an existing platform preferable to developing our own?
- Should we initially build only an answer submission and scoring application?
- Which architecture would you recommend for a dedicated implementation?
- What would a sensible MVP contain?
- Which features should be postponed?
- What are the major technical risks?
- What approximate development effort should we expect?

Provide a concise decision-oriented summary in the terminal at the end, in addition to the detailed written deliverables.

Be prepared to recommend a dedicated implementation if the existing platforms' architectural restrictions outweigh the benefits of reusing their infrastructure.

Remain objective and evidence-driven.

**Start the investigation now. Work independently until you have completed a meaningful technical comparison and documented your recommendation. Do not begin implementing the final quiz application.**
