# External skill catalog and adaptation decisions

Core local workflow is written independently, adapted to this user's needs. The actual
Matt Pocock upstream SKILL.md files were inspected via GitHub; blob SHAs below identify
the inspected content, not installation. Do not load whole libraries into every task.

| Source | Use | Integration |
|---|---|---|
| [Matt Pocock grill-with-docs](https://github.com/mattpocock/skills/tree/main/skills/engineering/grill-with-docs) | Product questions only; remove domain-naming interview | Local adaptation, blob 62b9efb6f991d1b229adee7506962f13ced0c499 |
| [to-spec](https://github.com/mattpocock/skills/tree/main/skills/engineering/to-spec) | Synthesize specification; no routine human seam approval | Local adaptation, blob 3f52599ae2a4347aee5a07432c2707518e691a7f |
| [to-tickets](https://github.com/mattpocock/skills/tree/main/skills/engineering/to-tickets) | Vertical slices and blocking edges; local by default | Local adaptation, blob a31c1a46a74faf3c423578f8d5edd529f6be36d6 |
| [implement-spec](https://github.com/mattpocock/skills/tree/main/skills/engineering/implement-spec) | Ready tickets; independent review when supported | Local adaptation, blob df8aaa393c2e704f10fddff348fb4699d3d31887 |
| [prototype](https://github.com/mattpocock/skills/tree/main/skills/engineering/prototype) | Throwaway interactive artifact | Local adaptation, blob ef68f24204c3062ddf76c6450f7fa0713854f77d |
| [retro](https://github.com/mattpocock/skills/tree/main/skills/engineering/retro) | Measure and improve workflow | Local adaptation, blob 9b22ff709f52cb435371bf75dfafca6fd4d1220d |
| [GStack](https://github.com/garrytan/gstack) | Engineering review/review on significant changes | Optional; not vendored or verified here |
| [Superpowers](https://github.com/obra/superpowers) | Verification before completion/systematic debugging/TDD where useful | Optional; not vendored |
| [Vercel Dogfood](https://github.com/vercel-labs/agent-browser) | Exploratory browser QA | Optional; check exact skill availability |
| [OpenAI skills](https://github.com/openai/skills) | ASP.NET Core and security threat modeling when relevant | Optional; check exact skill availability |
| [Supabase agent skills](https://github.com/supabase/agent-skills) | PostgreSQL best practices | Optional; check exact skill availability |
| [Trail of Bits skills](https://github.com/trailofbits/skills) | Property-based tests and differential review | Optional; only for relevant risks |
| [Testcontainers .NET](https://dotnet.testcontainers.org/) | Real DB testing alternative; not mandatory | Documentation |
| [Microsoft Accordant](https://github.com/microsoft/accordant) | Model-based concurrency verification | Pilot before release on one critical module |
| [Cloudflare skills](https://github.com/cloudflare/skills) | Security/Cloudflare-specific guidance when applicable | Optional; no Cloudflare mandate |

API design and DDD are capabilities in engineering design, not another mandatory loaded skill.
User's existing Clean Code skill remains untouched. Do not execute upstream install scripts
until license, actual paths, dependencies, version, conflicts and trust are verified.
