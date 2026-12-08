# Factory Architecture

Leitbild der agentischen Software-Fabrik für **Tracewerk**: einfache Strukturen, physische Grenzen, null Daten-Rot, dauerhaft autarker Betrieb.

---

## 1. Repository- & Isolations-Architektur (Verzeichnisebene)

![Repository Layout and Container Isolation](assets/repo-and-isolation.jpg)

Alle Artefakte leben in **einem einzigen GitHub-Repo** (`hgn/tracewerk`, SHA-256), getrennt in genau **6 Top-Level-Ordner auf `main`** und einen historienfreien **Orphan-Branch `holdout/main`**:

```text
tracewerk/                          # Branch: main
├── AGENTS.md                       # <= 80 Zeilen: Einstieg, Rangfolge, Kommandos
├── README.md                       # <= 50 Zeilen: Kurzüberblick für Menschen
├── .agents/                        # Standard: agentskills.io + Antigravity
│   ├── rules/                      # 3 immer aktive Basisregeln (<= 50 Zeilen/Datei)
│   ├── roles/                      # 13 Rollenkarten (YAML-Mounts + <= 40 Zeilen)
│   └── skills/<name>/SKILL.md      # 15 progressive Skills (<= 150 Zeilen, on-demand)
├── .github/                        # Control-Plane: Issue Forms, CODEOWNERS, 5 CI-Workflows
├── specs/                          # Einziger :ro-Vertragsordner (HLR, Req, Glossar, Spec, ADRs, Lock)
├── factory/                        # Deterministische Engine (Python / uv), Container, Config, Register
├── product/                        # Produktcode + Unit-Tests (Umsetzer :rw; erst nach Factory-TÜV)
└── tests/component/                # Unabhängige Komponententests (Umsetzer :ro, ausführbar)

Branch holdout/main                 # Orphan-Branch ohne gemeinsame Git-Historie mit main
├── manifest.yaml                   # test_id -> req_ids (teils nur aus HLR)
└── tests/                          # Gesperrte E2E-Abnahmetests (nur am Ausgangstor gemountet)
```

### Warum genau diese Struktur?
- **Kein `docs/`-Friedhof & keine Log-Ablagerungen in Git:** ADRs liegen unter `specs/adr/` (Teil des `:ro`-Vertrags); Telemetrie und Release-Snapshots wandern in GitHub Actions / Release Artifacts.
- **YAML/JSON vor Prosa:** `hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `roles.toml`, `budgets.toml` und `ratchet.json` sind eindeutig und zu 100 % maschinenvalidierbar.
- **Physische Sperre trotz Single-Repo:** Nur der Host-Orchestrator (`factory`) besitzt `.git` und `GH_TOKEN`. Jeder Rootless-Podman-Container startet gehärtet (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`) auf einem `.git`-freien Snapshot mit strikten `:ro`/`:rw`-Mounts. Verbotene Pfade existieren im Container physisch nicht.

---

## 2. Rollen, Modell-Unabhängigkeit & Interaktion

![Roles, Model Independence and Loops](assets/roles-and-loops.jpg)

Grundregel: **Autor ≠ Prüfer ≠ Merger** und **Umsetzer-Modellfamilie ≠ Prüfer-/Test-Autor-Modellfamilie** (erzwungen durch `factory validate` anhand von `factory/config/roles.toml`).

| Rolle | Motor / Familie | Mount `:ro` | Mount `:rw` | Unsichtbar | Übergibt an |
| --- | --- | --- | --- | --- | --- |
| **Mensch** | Mensch | alles | `specs/hlr.yaml`, Tore | – | `req-reviewer`, `specifier`, Tor 1 & Tor 4 |
| **Koordinator / Tore / CI** | Deterministisch (*kein KI*) | alles | GitHub / Locks | – | Startet Rollen, erzwingt 3-Strikes, Ratchet & Auto-Merge |
| `req-reviewer` | `agy` / Claude 5.5 | `specs` | – | `product`, `tests`, `holdout` | Mensch (`clarification`-Issues) |
| `specifier` | `agy` / Gemini 4 | `specs/hlr.yaml` | `glossary`, `adr`, `spec.md` | `product`, `tests`, `holdout` | `req-author` (ohne Kontext-Reset) |
| `req-author` | `agy` / Gemini 4 | `hlr`, `glossary`, `adr`, `spec` | `specs/requirements.yaml` | `product`, `tests`, `holdout` | `consistency-checker` |
| `consistency-checker` | `agy` / Claude 5.5 | `specs` | – | `product`, `tests`, `holdout` | Mensch (Tor 1: Baseline-Abnahme) |
| `ticket-slicer` | `agy` / Gemini 4 | `specs` | – | `product`, `tests`, `holdout` | GitHub Issues (`type:slice`) |
| `planner` | `agy` / Gemini 4 | `specs`, `product`, `tests/component` | – | `holdout` | `implementer` (Plan-JSON, frischer Kontext) |
| `implementer` | `agy` / Gemini 4 | `specs`, `tests/component` | `product` | `holdout` | Host-Diff-Check → PR → `reviewer` & CI |
| `reviewer` | `agy` / Claude 5.5 | `specs`, `product`, `tests/component` | – | `holdout` | Auto-Merge (bei `ok`) oder Befund an `implementer` |
| `component-test-author` | `agy` / Claude 5.5 | `specs` | `tests/component` | `product`, `holdout` | `main` (für `implementer` danach `:ro`) |
| `holdout-test-author` | `agy` / Claude 5.5 | `specs` | `holdout` | `product`, `tests/component` | `holdout/main` (nur im Ausgangstor ausgeführt) |
| `escape-analyst` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory` | `factory/registry` | `holdout` | Doppelter Fix: Produkt-Ticket + Fabrik-Validator/Regel |
| `role-auditor` | `agy` / Claude 5.5 | `specs`, `product`, `tests`, `factory`, `.agents` | – | `holdout` | Mensch (`type:audit`-Entscheidungs-Issues) |
| `exploratory-qa` *(opt.)* | `agy` / Gemini 4 | `specs/hlr.yaml`, `specs/spec.md` | – | `product`, `tests`, `holdout` | Mensch / `defect`-Issues gegen Release-Kandidat |

*(Über `AgentAdapter` lassen sich einzelne Rollen in `factory/config/roles.toml` jederzeit ohne Code-Änderung auf `claude` oder `codex` umstellen.)*

---

## 3. Kernprinzipien & Qualitäts-Schutzschilde

- **$\text{Agent} = \text{Model} + \text{Harness}$.** Qualität entsteht im deterministischen Harness (Validatoren, Mount-Grenzen, Ratchet), nicht durch lange Prosa-Prompts.
- **Frischer Kontext je Schritt.** Jeder Container-Lauf erhält per Least-Privilege nur `AGENTS.md`, `.agents/rules/`, seine eigene Rollenkarte und seine eigenen Skills (bleibt in der 40–60-%-Smart-Zone).
- **Widerspruch heißt `HALT`.** Rangfolge: `specs/hlr.yaml` > `specs/requirements.yaml` > `specs/adr/` > `specs/spec.md` > GitHub Issue > Plan. Kein Agent löst Widersprüche selbst auf.
- **Halb-autonome Schleifen & 4 Tore:**
  1. **Tor 1 (Eingangstor):** Mensch nimmt Konsistenzbericht & `specs/` ab → `factory gate entry` erzeugt `specs/baseline.lock.json` (SHA256).
  2. **Tor 2 (Ticket-Tor):** Gesperrte Baseline unverändert, `## Offene Fragen` leer.
  3. **Innere Schleife:** Ticket-Level Test-First → CI + Komponententests + Zweitmodell-Reviewer → **Auto-Merge** bei Grün; **HALT** nach 3 identischen Befunden oder Budget-Ende.
  4. **Tor 3 (Ausgangstor, `--network=none`) & Tor 4 (Release):** Unit + Component + Holdout + Ratchet → bei Holdout-Rot wird nur `{test_id, req_ids, status, observed_behavior}` gemeldet (nie Testcode); bei Grün folgt menschliche Release-Freigabe mit Nachweispaket.
- **Anti-Rot ab Tag 1:** Harte Zeilenlimits (`AGENTS.md` ≤ 80, Rules ≤ 50, Roles ≤ 40, Skills ≤ 150, ADRs ≤ 60), Ratchet (`factory/config/ratchet.json`), Pflicht-Escape-Analyse bei jedem Defect und `factory selftest` (8-Punkte-Factory-TÜV).
