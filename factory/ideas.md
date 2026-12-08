# Factory Ideas (Backlog / Parkplatz)

Bewusster Parkplatz für spätere Ausbaustufen. Nichts hiervon gehört in den MVP der Fabrik – verhindert Feature-Creep und Daten-Rot im Kern.

## Ausbaustufen (nach erfolgreicher Baseline 1)
- **Dogfooding im Ausgangstor:** Sobald *Tracewerk* selbst stabil läuft, wird `tracewerk check` Teil von `ci.yml` und `exit-gate` – die Fabrik weist ihre eigene Traceability mit dem eigenen Werkzeug nach.
- **Parallele Worker-Schleife (Worktree-Pool):** Mehrere unabhängige Tickets parallel in getrennten Worktrees + Podman-Containern ausführen (inspiriert von Gas Town), sobald Ticket-Abhängigkeitsgraph und Merge-Queue stabil sind.
- **Digital-Twin-Adapter:** Verhaltensklone für externe Zielsysteme (z. B. Jira-, Jama-, GitLab- oder ReqIF-Schnittstellen), damit End-to-End-Holdout-Tests vollständig offline und deterministisch laufen.
- **LLM-gestützte Mutationstests:** Gezielte semantische Mutanten zusätzlich zu klassischer AST-Mutation, um blinde Flecken der Testsuite aufzudecken.
- **GHCR-Image-Caching:** Vorgebaute `Containerfile.agent`- und `Containerfile.verify`-Images über GitHub Container Registry automatisch versionieren und cachen.
- **Kosten-/Durchsatz-Dashboard:** Automatisierte Auswertung der GitHub-Actions-Artefakte (Token/Ticket, First-Pass-Yield, Eskalationsrate) ohne Logs ins Git-Repo zu committen.
