---
name: write-adr
description: >-
  Create an immutable Architecture Decision Record in specs/adr/ from a settled
  design decision. Use whenever structure, stack, or interfaces are decided.
---

# Skill: ADR schreiben

## Regeln
- Dateiname: `specs/adr/NNNN-kurzer-slug.md` (vierstellig aufsteigend).
- Eine `status: accepted`-ADR wird **nie** inhaltlich geändert — nur durch eine neue ADR mit `supersedes: NNNN` ersetzt.
- Maximal 60 Zeilen, keine Prosa-Exkurse.

## Pflicht-Vorlage
```markdown
---
id: ADR-NNNN
status: proposed # proposed | accepted | superseded
date: YYYY-MM-DD
supersedes: null
---

# ADR-NNNN: <Titel>

## Kontext
<2–4 Sätze: welches Problem / welche Rahmenbedingung erzwingt eine Entscheidung?>

## Entscheidung
<Klare, prüfbare Festlegung im Imperativ.>

## Verworfene Alternativen
- <Alternative A>: <konkreter Grund für Ablehnung>

## Konsequenzen
- <Positive / negative Folgen, Auswirkungen auf Tests oder Betrieb>
```

## Prüfung
- Führe `uv run --directory factory factory validate` aus (prüft Schema & Immutability).
