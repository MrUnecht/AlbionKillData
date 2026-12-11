# Albion Online PvP Analytics

A data-driven PvP analytics project for **Albion Online**, collecting real kill events from the official Game Info API and turning them into weapon matchup statistics.

The project focuses on comparing weapons in similar PvP situations using actual kill data rather than popularity, isolated kills, or anecdotal opinions.

## Project Goal

Build a comprehensive PvP dataset covering all three Albion Online regions:

- **EU** – Europe
- **NA** – Americas
- **Asia** – Asia-Pacific

Use the collected data to analyze weapon performance, compare individual matchups, and identify which weapons perform best under comparable conditions.

The results are presented through a web dashboard with configurable filters for server, fight type, Item Power, and IP difference.

## Core Features

### 1. Kill Data Collection

Collect recent kill events directly from the official Albion Online Game Info API.

- Collect data from EU, NA, and Asia.
- Retrieve recent kill events automatically.
- Prevent duplicate events using their unique Event ID.
- Store kill data in JSON files.
- Retain the most recent 30 days of data.
- Store event dates in `YYYY-MM-DD` format.
- Continuously update the dataset through automated collection.

The collector currently retrieves up to 51 recent events per server per execution.

### 2. Fight Classification

Every collected kill is assigned to one of three categories:

| Category | Classification |
|---|---|
| 1vs1 | 1 participant and 1 group member |
| 2vs2 | 2 participants and 2 group members |
| Others | All remaining events |

This separates individual fights from larger or differently structured encounters.

### 3. Equipment Filtering

To avoid including low-tier equipment in the statistics, kills are excluded if either the killer or victim has T2 or T3 equipment in a tracked equipment slot.

Tracked equipment slots:

- MainHand
- OffHand
- Head
- Armor
- Shoes
- Cape
- Potion
- Food

Bag and Mount are intentionally ignored.

### 4. Fair Fight Detection

Fair-fight filtering helps reduce misleading results caused by significant Item Power differences.

The current fair-fight criterion is:

- The absolute difference between killer and victim IP must be below the configured maximum IP difference.

The dashboard supports configurable IP difference thresholds:

- 0 – Unlimited
- 100
- 200
- 300
- 400

A maximum IP difference of 0 disables the difference restriction.

Minimum Item Power can also be configured:

- 1200
- 1300
- 1400
- 1500
- 1600

These filters allow weapon matchups to be compared under different equipment conditions.

### 5. Weapon Matchup Statistics

The matrix generator calculates weapon-versus-weapon statistics for each server and fight category.

For every matchup, the generated data includes:

- Win rate
- Number of fights
- Wins
- Losses
- Average killer IP
- Average victim IP

The matrix is readable from right to left:

- Row weapon = opposing weapon
- Column weapon = weapon being evaluated

For example:

|  | Bow | Axe |
|---|---:|---:|
| Bow | — | 40% |
| Axe | 60% | — |

This means Axe won 60% of the recorded Bow-versus-Axe matchups.

### 6. Gear Usage Statistics

The project also tracks equipment usage among killers.

The generated statistics include:

- Most frequently used gear items.
- Gear usage counts.
- Item images for dashboard presentation.

This makes it possible to identify common builds and equipment combinations associated with weapon matchups.

### 7. Interactive Dashboard

A static web dashboard allows users to explore the generated statistics.

Available filters:

- Server: EU, NA, Asia
- Fight type: 1vs1, 2vs2, Others
- Minimum IP: 1200–1600
- Maximum IP difference: 0–400

The dashboard displays weapon matchup win rates, fight counts, detailed matchup statistics, and common gear.

The dashboard is hosted using GitHub Pages and loads the generated JSON files directly.

## Project Architecture

```text
Albion Online Game Info API
             |
             v
       Kill Collector
             |
             v
     Data/KillData/kills.json
             |
             v
       Matrix Builder
             |
             v
      Data/Matrix/
             |
             v
      Static Dashboard
             |
             v
         GitHub Pages
```

## Project Structure

```text
AlbionKillData/
│
├── .github/
│   └── workflows/
│       └── update-kills.yml
│
├── Data/
│   ├── KillData/
│   │   └── kills.json
│   │
│   └── Matrix/
│       ├── matrix.eu.1vs1.min1200.diff0.json
│       ├── matrix.eu.2vs2.min1200.diff0.json
│       └── ...
│
├── scripts/
│   ├── kill_collector.py
│   ├── matrix_builder.py
│   ├── item_names.py
│   └── item_images.py
│
├── dashboard/
│   ├── index.html
│   ├── style.css
│   └── dashboard.js
│
├── main.py
└── test_getkilldata.py
```

## Matrix Generation

The matrix builder generates statistics for every combination of:

- 3 servers
- 3 fight categories
- 5 minimum IP values
- 5 maximum IP difference values

This results in **225 individual matrix JSON files**.

Filename format:

```text
matrix.{server}.{fight_type}.min{min_ip}.diff{max_ip_diff}.json
```

Example:

```text
matrix.eu.1vs1.min1400.diff200.json
```

Each matrix contains the matchup statistics and supporting weapon and gear information required by the dashboard.

## Automation

GitHub Actions handles the recurring data collection and dashboard deployment.

The automated workflow:

1. Retrieves new kill events from all three servers.
2. Updates the persistent kill database.
3. Removes expired entries older than 30 days.
4. Generates all matchup matrices.
5. Commits updated JSON files to the repository.
6. Deploys the dashboard through GitHub Pages.

The workflow is scheduled to run every five minutes and can also be triggered manually.

## Technology

- **Python** – Data collection, processing, and statistics.
- **Requests** – Communication with the Albion Online API.
- **JSON** – Persistent data storage and dashboard data.
- **HTML / CSS / JavaScript** – Interactive dashboard.
- **GitHub Actions** – Automated collection and matrix generation.
- **GitHub Pages** – Dashboard hosting.

## Development Roadmap

- [x] Research Albion Online Game Info API.
- [x] Build kill event collector.
- [x] Collect data from EU, NA, and Asia.
- [x] Implement duplicate prevention.
- [x] Implement persistent JSON storage.
- [x] Implement 30-day data retention.
- [x] Implement 1vs1, 2vs2, and Others classification.
- [x] Implement T2/T3 equipment filtering.
- [x] Generate weapon-versus-weapon matchup matrices.
- [x] Calculate matchup win rates and fight counts.
- [x] Generate matrices for different IP brackets.
- [x] Track gear usage and item images.
- [x] Build interactive dashboard.
- [x] Automate collection and deployment with GitHub Actions.
- [ ] Expand statistical analysis and weapon rankings.
- [ ] Improve fight detection and identification of third-party interference.
- [ ] Develop a statistically weighted weapon tier list.
- [x] Add Tests
- [ ] Add a way to Change Data without reseting Collection
- [x] Add below Table Tierlist 
- [x] Add Calucation on Winrate against each other weapon, add info to table

## Main Objective

**Which weapons and builds are actually the strongest when players fight on equal terms?**

The ultimate goal is to create a reliable, data-driven Albion Online PvP ranking system based on real kill events, meaningful sample sizes, and comparable fight conditions.

Rather than simply ranking weapons by popularity or raw win rate, the project aims to identify consistent performance across different matchups, servers, Item Power brackets, and fight formats.