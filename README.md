<p align="center">
  <img src="https://raw.githubusercontent.com/Rai09Tejas/Rai09Tejas/main/assets/profile-hero.svg" width="100%" alt="Tejas Rai — Engineering Portfolio" />
</p>

<p align="center">
  <a href="https://github.com/Rai09Tejas/KnowledgeMapper">01 · Knowledge Mapper</a>
  &nbsp; / &nbsp;
  <a href="https://github.com/Rai09Tejas/Automatic-Enquiry-Follow-up">02 · Enquiry Follow-Up</a>
  &nbsp; / &nbsp;
  <a href="https://doi.org/10.1007/978-981-96-5604-2_19">03 · Published Research</a>
</p>

<h1 align="center">THE ENGINEERING WORKBENCH</h1>

<p align="center">
  This profile is a portfolio, not a second CV. Start with a problem, follow the architecture, inspect the implementation, and look at the trade-offs. I want the code and the decisions around it to do the talking.
</p>

## Development metrics

<p align="center">
  <img src="./profile/development-metrics.svg" width="100%" alt="GitHub development metrics: only positive repository statistics, language distribution and contribution activity; zero-valued metrics are hidden" />
</p>

<p align="center">
  <sub>Repository metrics cover public repos; contribution totals follow GitHub's profile-visible calendar · refreshed daily by <a href="https://github.com/Rai09Tejas/Rai09Tejas/actions/workflows/profile-metrics.yml">GitHub Actions</a> · activity streaks use a rolling 90-day public-event window.</sub>
</p>

---


## Start here · Two builds worth opening

<table>
  <tr>
    <td width="50%" valign="top">
      <p><img src="https://raw.githubusercontent.com/Rai09Tejas/KnowledgeMapper/main/docs/architecture.svg" width="100%" alt="Knowledge Mapper architecture diagram" /></p>
      <h2>01 / Knowledge Mapper</h2>
      <p><strong>Go · GraphQL · Neo4j · Docker</strong></p>
      <p>A graph API for capturing entities and typed relationships, searching concepts, and retrieving the neighbourhood around a node.</p>
      <p><strong>The engineering question</strong><br />How can the API stay independent from the persistence choice?</p>
      <p><strong>What to inspect</strong></p>
      <ul>
        <li>A storage boundary with memory and Neo4j implementations.</li>
        <li>GraphQL resolvers that use the same storage contract.</li>
        <li>Parameterized Cypher and tests for graph neighbourhoods and dangling relationships.</li>
      </ul>
      <p><strong>Design choice</strong><br />Memory mode removes the database requirement for local development and tests; configure Neo4j when persistence matters.</p>
      <p><a href="https://github.com/Rai09Tejas/KnowledgeMapper">Open repository →</a> · <a href="https://github.com/Rai09Tejas/KnowledgeMapper/blob/main/docs/PRD.md">Read the product brief</a></p>
    </td>
    <td width="50%" valign="top">
      <p><img src="https://raw.githubusercontent.com/Rai09Tejas/Automatic-Enquiry-Follow-up/main/docs/architecture.svg" width="100%" alt="Club enquiry follow-up architecture diagram" /></p>
      <h2>02 / Club Enquiry Follow-Up</h2>
      <p><strong>Go · React · Vite · SQLite</strong></p>
      <p>A small operational workflow: visitors submit enquiries, staff review them, mark contact status, and identify items that need a follow-up.</p>
      <p><strong>The engineering question</strong><br />How should a time-based workflow represent what is due without storing stale derived state?</p>
      <p><strong>What to inspect</strong></p>
      <ul>
        <li>Go HTTP handlers and server-side input validation.</li>
        <li>Parameterized SQLite operations and a compact relational model.</li>
        <li>The 48-hour follow-up rule, derived when enquiries are listed.</li>
      </ul>
      <p><strong>Design choice</strong><br />Follow-up due is calculated from creation time and status at read time, rather than saved as a flag that can go stale.</p>
      <p><a href="https://github.com/Rai09Tejas/Automatic-Enquiry-Follow-up">Open repository →</a> · <a href="https://github.com/user-attachments/assets/4a454bed-f1e8-4e28-9dce-7ad24be74563">Watch the walkthrough</a></p>
    </td>
  </tr>
</table>

## Follow the implementation

These are the files I would open during a technical review. Each link takes you to the code rather than another list of technologies.

| If you want to examine… | Start with… | What it shows |
|---|---|---|
| API contract and request handling | [GraphQL handler](https://github.com/Rai09Tejas/KnowledgeMapper/blob/main/internal/api/graphql.go) | HTTP boundary, schema, resolvers and request context |
| Persistence abstraction | [Store interface](https://github.com/Rai09Tejas/KnowledgeMapper/blob/main/internal/graph/store.go) | A small contract shared by different storage implementations |
| Graph persistence | [Neo4j adapter](https://github.com/Rai09Tejas/KnowledgeMapper/blob/main/internal/graph/neo4j.go) | Parameterized Cypher and graph reads/writes |
| Graph invariants | [Memory store tests](https://github.com/Rai09Tejas/KnowledgeMapper/blob/main/internal/graph/memory_test.go) | Neighbourhood retrieval and rejection of dangling relationships |
| Workflow rules | [SQLite/data layer](https://github.com/Rai09Tejas/Automatic-Enquiry-Follow-up/blob/main/server/db.go) | Parameterized statements and derived follow-up state |
| Input contracts | [HTTP handlers](https://github.com/Rai09Tejas/Automatic-Enquiry-Follow-up/blob/main/server/handlers.go) | Validation, status transitions and response handling |
| User-facing flow | [React UI](https://github.com/Rai09Tejas/Automatic-Enquiry-Follow-up/blob/main/client/src/main.jsx) | Form submission and staff-side workflow |

## Engineering notes

- **Model the problem first.** Choose data structures and boundaries that match the domain, not just the framework.
- **Keep seams visible.** Transport, domain behavior and persistence should be understandable and replaceable.
- **Make local development useful.** A reviewer should be able to run a project and follow one request end to end.
- **Show the unfinished edges.** A prototype should state its security, testing and operational limits instead of presenting itself as production-ready.

## Research · Applied machine learning

**[Brain Tumor Classification System — Springer, ICTCS 2024 proceedings](https://doi.org/10.1007/978-981-96-5604-2_19)**

A comparative transfer-learning study using VGG-16, EfficientNet-B3 and Inception v3 on MRI images. The chapter reports 97% test accuracy for EfficientNet-B3. This is a research result, separate from the software projects above.

---

<p align="center">
  <a href="https://www.linkedin.com/in/tejas09rai/">LinkedIn</a>
  &nbsp; · &nbsp;
  <a href="mailto:rai09tejas@gmail.com">Email</a>
  &nbsp; · &nbsp;
  <a href="https://leetcode.com/u/rai09tejas/">LeetCode</a>
</p>
