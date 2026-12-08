# Factory Architecture

Leitbild der agentischen Software-Fabrik für **Tracewerk**: dauerhaft wartbar, skalierbar, rot-frei, autark.

## 1. Kernprinzipien
- **$\text{Agent} = \text{Model} + \text{Harness}$.** Qualität entsteht im deterministischen Harness (Grenzen, Sensoren, Tore), nicht durch lange Prompts.
- **Ausführbarer Vertrag statt Prosa.** Jede prüfbare Regel lebt als Code/Validator in `factory/` und CI, nicht nur als Markdown-Bitte.
- **Physische Isolation statt Vertrauen.** Verbotene Daten sind im Container nicht gemountet; geschützte Pfade sind Kernel-`:ro`.
- **Zustand außerhalb des Kontexts.** Kein Wissen lebt nur in Chat-Sitzungen; Wahrheit liegt in `specs/`, `factory/` und GitHub.
- **Anti-Rot als First-Class-Ziel.** Harte Zeilenlimits, maschinenlesbares YAML/JSON, keine Log-Ablagerungen in Git, aktive Regel-Bereinigung.
- **Doppelter Fix.** Jeder durchgerutschte Fehler wird im Produkt *und* in der Fabrik (Test, Validator oder Regel) behoben.

## 2. Warum diese Verzeichnisstruktur (6 Ordner + 1 Orphan-Branch)
- **Root-Disziplin:** Genau 6 Top-Level-Ordner (`.agents/`, `.github/`, `specs/`, `factory/`, `product/`, `tests/`) plus `AGENTS.md` und `README.md`. Kein loser `docs/`-Friedhof.
- **`.agents/`** folgt dem offenen `agentskills.io`- & Antigravity-Standard (`rules/`, `roles/`, `skills/<name>/SKILL.md`) mit Progressive Disclosure.
- **`.github/`** kapselt die komplette Control-Plane (Issue Forms, Projects-v2-Leitstand, `CODEOWNERS`, deterministische CI-/Gate-Workflows ohne KI).
- **`specs/`** bündelt den gesamten verbindlichen Vertrag (`hlr.yaml`, `requirements.yaml`, `glossary.yaml`, `spec.md`, `adr/`, `baseline.lock.json`) in **einem** `:ro`-Mount.
- **`factory/`** hält die Engine (`uv`, striktes Python), Containerfiles, Configs (`roles.toml`, `budgets.toml`, `ratchet.json`), langlebige Register (`error-classes.yaml`, `experiments.yaml`) und den Factory-TÜV.
- **`product/` & `tests/component/`** trennen Code/Unit-Tests (`:rw`) sauber von unabhängigen Komponententests (`:ro`).
- **Orphan-Branch `holdout/main`** trennt gesperrte E2E-Abnahmetests physisch von der `main`-Historie, ohne ein zweites GitHub-Repo pflegen zu müssen.

## 3. Sicherheits- & Isolationsmodell (Rootless Podman)
1. **Host-Orchestrator (`factory`)** ist der einzige Prozess mit Git-Historie und `GH_TOKEN`.
2. Vor jedem Agenten-Lauf exportiert `factory` einen **`.git`-freien Snapshot** der erlaubten Pfade in ein ephemeres Arbeitsverzeichnis.
3. Der Rootless-Podman-Container startet gehärtet (`--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, Memory-/CPU-/Zeit-Limits, kein `GH_TOKEN`).
4. **Mount-Grenzen:**
   - `implementer`: `specs/:ro`, `tests/component/:ro`, `product/:rw`, `holdout/main` unsichtbar.
   - `component-test-author`: `specs/:ro`, `tests/component/:rw`, `product/` unsichtbar.
   - `holdout-test-author`: `specs/:ro`, `holdout/:rw`, `product/` & `tests/component/` unsichtbar.
   - `reviewer`: alles `:ro` + PR-Diff, kein Schreibzugriff.
5. Nach Container-Ende validiert der Host den Diff gegen die Rollen-Whitelist, committet in einen Worktree-Branch und öffnet/aktualisiert den PR via `gh`.
6. **Ausgangstor (ohne KI):** Führt Build + Unit + Component + Holdout in einem Netzwerk-isolierten Container aus (`--network=none`) und liefert bei Holdout-Fehlern ausschließlich `{req_id, test_id, status, observed_behavior}` zurück.

## 4. Rollen-, Modell- & Skill-Design
- **Ein Ökosystem (`agy`) + Adapter:** `agy` bedient nativ Gemini 4 und Claude 5.5 inkl. `--json-schema`. Der schlanke `AgentAdapter` erlaubt bei Bedarf punktuelle Zweitmeinungen über `codex` oder `claude`.
- **Modell-Unabhängigkeit:** Umsetzer-Modell ≠ Reviewer-/Konsistenzprüfer-/Test-Autor-Modell (konfiguriert in `factory/config/roles.toml`).
- **Progressive Skills:** Jeder Workflow-Schritt hat einen schmalen Skill (≤ 150 Zeilen, Imperativ, klares Output-Schema), damit Agenten immer in der 40–60-%-Smart-Zone ihres Kontextfensters bleiben.

## 5. Drei Schleifen, vier Tore, halb-autonomer Betrieb
- **Äußere Schleife (Baseline):** HLR (Mensch) → Grilling/Glossar/ADRs → abg. Req & Spec → unabhängige Konsistenzprüfung → **Tor 1 (Baseline-Abnahme + SHA256-Lock)** → Tickets + parallele Test-Autoren → **Tor 2 (Ticket-Tor)**.
- **Innere Schleife (Ticket):** Nächstes Ticket → Plan → Umsetzer (Ticket-Level Test-First) → deterministische CI + Komponententests + unabhängiger Reviewer → **Auto-Merge** bei Grün; **HALT-Issue** nach 3 identischen Fehlversuchen oder Budget-Ende.
- **Ausgang & Betrieb:** **Tor 3 (Ausgangstor: alle Tests + Holdout + Ratchet + Traceability)** → **Tor 4 (menschliche Release-Freigabe)** → Rückschleife für Defects/Features (Pflicht-Escape-Analyse).
