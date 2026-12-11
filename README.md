# Albion Online PvP Analytics

## Project Goal

Build a Python-based data collection and analytics project that gathers Albion Online kill data directly from the official Game Info API.

The goal is to create a comprehensive PvP database that allows us to analyze fights, compare player performance, and eventually generate a weapon and build tier list based on actual PvP results.

## Core Features

### 1. Kill Data Collection
- Retrieve recent kill events from Albion Online servers.
- Collect as much information as possible about each kill.
- Store events permanently in a local database.
- Prevent duplicate entries.
- Continuously collect new events to build a historical dataset.

### 2. Fight Analysis
- Identify fights involving multiple players.
- Compare killer and victim equipment, IP, and builds.
- Analyze kill fame, gear value, participants, and fight outcomes.
- Identify recurring players and matchups.
- Group related kill events into individual fights where possible.

### 3. Fair Fight Detection
A major focus is identifying fair fights to avoid misleading statistics.

Potential criteria:
- Similar average Item Power (IP).
- Similar number of participants on both sides.
- Comparable total equipment value.
- Similar group sizes (1v1, 2v2, 5v5, etc.).
- Exclude third-party interference where detectable.
- Exclude heavily one-sided fights.

The goal is to distinguish actual build performance from situations where one side simply had a significant advantage.

### 4. PvP Statistics
Generate statistics based on collected and filtered fights:

- Win rate per weapon and build.
- Win rate against specific weapons.
- Average Item Power.
- Average kill fame.
- Average gear value.
- Number of fights analyzed.
- Performance in different IP brackets.
- Performance in different fight formats.
- Matchup statistics.

### 5. Weapon & Build Tier List
Use the collected data to generate an objective PvP tier list.

Rankings should consider:
- Win rate in fair fights.
- Number of fights (sample size).
- Average opponent Item Power.
- Performance against different builds.
- Consistency across multiple matchups.
- Performance in different IP brackets.

A weapon should not receive a high ranking simply because it has a high win rate from a small or heavily biased sample.

## Planned Architecture

```text
Albion Online Game Info API
            |
            v
     Kill Data Collector
            |
            v
       SQLite Database
            |
            v
      Fight Detection
            |
            v
      Fair Fight Filter
            |
            v
      PvP Statistics
            |
            v
     Weapon Tier List
```

## Technology

- **Python** – Data collection and analysis.
- **Requests** – API communication.
- **JSON** – Persistent kill event storage.
- **Pandas** – Data processing and statistics.
- **Matplotlib / Plotly** – Data visualization.

## Development Roadmap

- [ ] Research Albion Online API and available endpoints.
- [ ] Build kill event collector.
- [ ] Implement permanent database storage.
- [ ] Prevent duplicate kill events.
- [ ] Retrieve and store detailed kill information.
- [ ] Implement player and equipment parsing.
- [ ] Calculate Item Power and equipment values.
- [ ] Develop fight detection and grouping.
- [ ] Implement fair fight classification.
- [ ] Calculate weapon and build statistics.
- [ ] Generate matchup comparisons.
- [ ] Create weapon and build tier lists.
- [ ] Build a dashboard for exploring results.

## Main Objective

Create a data-driven Albion Online PvP ranking system that answers:

**Which weapons and builds are actually the strongest when players fight on equal terms?**

The ranking should be based on real fight data, statistically meaningful sample sizes, and fair comparisons rather than popularity, kill fame, or isolated high-profile kills.