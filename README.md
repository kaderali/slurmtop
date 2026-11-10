# slurmtop

`slurmtop` ist ein interaktiver Terminal-Monitor für Slurm-Cluster. Das
Programm zeigt den Zustand der Compute-Nodes sowie laufende oder wartende Jobs
in einer kompakten, automatisch aktualisierten curses-Oberfläche an.

## Funktionen

- Übersicht über Node-Zustände und CPU-Belegung
- Anzeige laufender und wartender Jobs
- CPU- und Speicherstatistiken laufender Jobs
- Filter nach Benutzer und Partition
- Sortierung nach CPU, Speicher, Laufzeit oder Job-ID
- Einstellbares Aktualisierungsintervall

## Voraussetzungen

- Python 3 mit dem Modul `curses`
- Slurm-Clientprogramme `sinfo`, `squeue` und `sstat`
- Zugriff auf einen Slurm-Controller beziehungsweise eine gültige
  Slurm-Konfiguration

Das Skript verwendet ausschließlich Module aus der Python-Standardbibliothek.

## Installation

Das Skript kann direkt aus dem Repository gestartet werden:

```bash
git clone <repository-url>
cd slurmtop
./slurmtop
```

Optional kann es systemweit installiert werden:

```bash
sudo install -m 0755 slurmtop /usr/local/bin/slurmtop
```

## Verwendung

```text
slurmtop [-h] [-i INTERVAL] [-r | -q | -n]
```

| Option | Bedeutung |
|---|---|
| `-i`, `--interval SEKUNDEN` | Aktualisierungsintervall; Standard: 2 Sekunden, Minimum: 0,2 Sekunden |
| `-r`, `--running` | Nur laufende Jobs anzeigen |
| `-q`, `--queued` | Nur wartende Jobs anzeigen |
| `-n`, `--nodes` | Nur die Node-Übersicht anzeigen |
| `-h`, `--help` | Hilfe anzeigen |

Ohne Modusoption startet die kombinierte Dashboard-Ansicht.

Beispiele:

```bash
# Kombinierte Übersicht
slurmtop

# Nur laufende Jobs, Aktualisierung alle fünf Sekunden
slurmtop --running --interval 5

# Nur Node-Zustände
slurmtop --nodes
```

## Tastaturbedienung

| Taste | Funktion |
|---|---|
| `q` | Programm beenden |
| `Tab` | Im Dashboard zwischen Node- und Jobbereich wechseln |
| `u` | Nach Benutzern filtern |
| `p` | Nach Partitionen filtern |
| `c` | Nach CPU-Nutzung sortieren; erneut drücken kehrt die Reihenfolge um |
| `m` | Nach Speichernutzung sortieren; erneut drücken kehrt die Reihenfolge um |
| `t` | Nach Laufzeit sortieren; erneut drücken kehrt die Reihenfolge um |
| `j` | Nach Job-ID sortieren; erneut drücken kehrt die Reihenfolge um |
| `s` | Ursprüngliche Slurm-Reihenfolge wiederherstellen |
| `r` | Daten sofort aktualisieren |
| Pfeiltasten | Zeilenweise scrollen |
| `Page Up`, `Page Down` | Seitenweise scrollen |
| `Home`, `End` | Zum Anfang beziehungsweise Ende springen |

Benutzer- und Partitionsfilter akzeptieren mehrere, durch Kommata getrennte
Werte. Eine leere Eingabe entfernt den jeweiligen Filter.

## Node-Symbole

| Symbol | Bedeutung |
|---|---|
| `.` | CPU im Leerlauf |
| `#` | CPU belegt |
| `!` | CPU in einem sonstigen Zustand |
| `X` | Node nicht verfügbar |
| `D` | CPU auf einem gedrainten Node nicht mehr neu belegbar |
| `M` | Node in Wartung |
