---
name: grill-me
description: >-
  Interview the human relentlessly down every branch of the design tree before
  writing specs, ADRs, or requirements. Use at the start of a new baseline.
---

# Skill: Grilling vor der Spezifikation

## Pflichtthemen (alle abarbeiten)
1. Zweck, Zielgruppe, harte Nicht-Ziele
2. Fachbegriffe und eindeutige Bedeutung (→ `specs/glossary.yaml`)
3. Datenmodelle, Formate, externe Schnittstellen
4. Fehler-, Grenz- und Randfälle
5. Qualitätsziele (Leistung, Determinismus, Plattformen, Sicherheit) mit messbaren Zahlen
6. Architektur- und Technologieentscheidungen (→ `specs/adr/`)
7. Teststrategie: welche Ebene prüft was, wo liegen Testnähte
8. Auslieferung, Installation, Betrieb
9. Offene Risiken

## Ablauf
1. Lies `specs/hlr.yaml` und bestehende Dateien in `specs/`.
2. Stelle **eine** präzise Frage pro Zweig — immer mit einer begründeten eigenen Empfehlung.
3. Kläre Unklarheiten und Widersprüche, bis jeder Zweig entschieden ist.
4. **Kontext nicht leeren:** Überführe Entscheidungen direkt im Anschluss in `specs/glossary.yaml`, `specs/adr/` und `specs/spec.md`.

## Abbruch- & Fertigkriterium
- Fertig, wenn alle 9 Pflichtthemen ohne offene Fragen entschieden sind.
- Jede Struktur-/Technik-Entscheidung wird als ADR (`write-adr`) dokumentiert.
