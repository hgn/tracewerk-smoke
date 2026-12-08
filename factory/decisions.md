# Factory Decisions

Append-only Protokoll aller Grundsatzentscheidungen der Software-Fabrik.
Format: Kontext → Entscheidung → Begründung / Abweichung von Vorlagen → Konsequenz.

---

## FD-001: Produktive Langzeit-Fabrik ohne Spielleitung
- **Entscheidung:** Die Fabrik wird für den dauerhaften AAA-Betrieb von *Tracewerk* gebaut – ohne fiktive „Spielleitung“. Ein Mensch steuert aktuell alle Menschentore; Rollen bleiben teamfähig getrennt. Optional prüft ein explorativer QA-Agent fertige Releases.
- **Warum anders als Ausgangspapier:** Das ursprüngliche Konzept enthielt eine Spielleitung für eine zeitlich begrenzte Workshop-Verprobung. Für ein reales Langzeitprojekt erzeugt Simulations-Overhead nur Daten-Rot.
- **Konsequenz:** Keine verdeckten Spielleitungs-Artefakte; echte Defects kommen von Nutzern, CI-Regressionen oder dem explorativen QA-Agenten.

## FD-002: Strikt ein GitHub-Repo + Orphan-Branch `holdout/main`
- **Entscheidung:** Alle Artefakte leben in **einem** Repo (`tracewerk`). Gesperrte Abnahmetests liegen auf einem Orphan-Branch `holdout/main` ohne gemeinsame Historie mit `main`.
- **Warum anders als Ausgangspapier:** Das Ausgangspapier sah getrennte Repos für Code, Komponententests und Holdout vor. Ein Repo vereinfacht GitHub-Issues, PRs, Actions und Pflege drastisch.
- **Konsequenz:** Damit `holdout/main` trotzdem physisch dicht bleibt, erhalten Agenten-Container weder `.git` noch `GH_TOKEN`; der Host-Orchestrator synct Diffs außerhalb des Containers.

## FD-003: Rootless Podman als Isolationsschicht
- **Entscheidung:** Jeder Agenten-Lauf und jeder Exit-Gate-Check läuft in einem gehärteten Rootless-Podman-Container mit strikter Mount-Matrix (`:ro`/`:rw`/nicht gemountet).
- **Warum:** Echte Kernel-Grenzen statt Prompt-Verbote, kein Root-Daemon, reproduzierbar zwischen lokalem Host und CI.
- **Konsequenz:** `podman` ist Host-Voraussetzung (`factory doctor` prüft Verfügbarkeit; `factory selftest` verifiziert Sperren live).

## FD-004: `agy` als Haupt-Ökosystem mit schlankem `AgentAdapter`
- **Entscheidung:** Primärer Motor ist die Antigravity CLI (`agy`), da sie nativ sowohl Gemini 4 als auch Claude 5.5 sowie `--json-schema` bietet. Ein minimales `AgentAdapter`-Protokoll erlaubt optional `codex` oder `claude` für einzelne Prüfer-Rollen.
- **Warum:** Verhindert Multi-CLI-Wartungs-Rot bei voller Anbieter-Unabhängigkeit zwischen Umsetzer und Prüfern.
- **Konsequenz:** `.agents/` ist die einzige Skill-/Regel-Quelle; Modell-Wechsel geschehen rein deklarativ in `factory/config/roles.toml`.

## FD-005: GitHub Control-Plane statt lokaler `feature_list.json`
- **Entscheidung:** GitHub Issues (YAML Forms), Milestones, Labels, Projects v2 und PRs sind die führende Quelle für Tickets, Defects und Leitstand. Unveränderliche `feature_list.json`-Snapshots wandern erst beim Release in GitHub Release Artifacts.
- **Warum anders als Ausgangspapier:** Doppelte Pflege von lokaler JSON-Liste und GitHub-Tickets erzeugt Drift und Daten-Rot; GitHub liefert Leitstand, History und Governance nativ.
- **Konsequenz:** Keine wachsenden Run-Logs oder Snapshot-Ordner im Git-Repo.

## FD-006: Halb-autonomer Betrieb (Auto-Merge je Ticket)
- **Entscheidung:** Grüne Tickets (deterministische CI + Komponententests + unabhängiger KI-Reviewer + Pfadschutz) mergen automatisch in `main`. Der Mensch entscheidet an Baseline-Tor, Release-Tor und 3-Strikes-Eskalationen.
- **Warum anders als Ausgangspapier:** Manuelles Mergen jedes Einzel-Tickets skaliert schlecht; menschliche Aufmerksamkeit gehört an die hochhebeligen Tore (Intent, Baseline, Eskalation, Release).
- **Konsequenz:** Branch Protection und unabhängiges Review-Gate sind nicht verhandelbare Pflicht.

## FD-007: Ticket-Level Test-First statt striktem Mikro-TDD
- **Entscheidung:** Der Umsetzer schreibt zuerst fehlschlagende Tests für die Abnahmekriterien des gesamten Tickets, implementiert danach die Lösung sauber am Stück und verifiziert gegen eigene + unabhängige Komponententests + Mutationstests.
- **Warum anders als Ausgangspapier:** Empirische Evaluationen (2026) zeigen, dass rigides Micro-TDD im Agent-Loop 3–8× mehr Token verbraucht und oft lokal-kurzsichtiges Design erzeugt.
- **Konsequenz:** Hohe Designqualität bei gleichzeitig harter Test-Absicherung durch unabhängige Tests und Mutationstests.

## FD-008: Python-CLI (`uv`) + 6-Ordner-Layout + harte Zeilenlimits
- **Entscheidung:** Die deterministische Engine entsteht als strikt typisiertes Python-Paket (`factory/`). Das Repo beschränkt sich auf 6 Top-Level-Ordner (`specs/adr/` statt separatem `docs/`). Alle Agenten-Texte unterliegen harten CI-Zeilenlimits; Daten liegen als YAML/JSON vor.
- **Warum:** Verhindert Prosa-Wucherung, Daten-Rot und ungetestete Bash-Skript-Haufen.
- **Konsequenz:** `factory validate` bricht CI bei jeder Überschreitung von Zeilen-, Schema-, Link- oder Pfadregeln sofort ab.
