
import json

from pathlib import Path
from flask import Flask, jsonify, request, render_template_string


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MATRIX_DIR = BASE_DIR / "Data" / "Matrix"

HOST = "0.0.0.0"
PORT = 5000

SERVERS = ["eu", "na", "asia"]
FIGHT_TYPES = ["1vs1", "2vs2", "others"]

MIN_IP_VALUES = [1200, 1300, 1400, 1500, 1600]
MAX_IP_DIFF_VALUES = [0, 100, 200, 300, 400]

app = Flask(__name__)

# Cache: filename -> (modification time, matrix data)
MATRIX_CACHE = {}


# --------------------------------------------------
# MATRIX LOADING
# --------------------------------------------------

def get_matrix_filename(server, fight_type, min_ip, max_ip_diff):

    return (
        f"matrix.{server}.{fight_type}."
        f"min{min_ip}.diff{max_ip_diff}.json"
    )


def load_matrix(server, fight_type, min_ip, max_ip_diff):

    filename = get_matrix_filename(
        server,
        fight_type,
        min_ip,
        max_ip_diff
    )

    file_path = MATRIX_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(
            f"Matrix file not found: {filename}"
        )

    modified_time = file_path.stat().st_mtime

    cached = MATRIX_CACHE.get(filename)

    # Reuse cached data if the file has not changed.
    if cached and cached[0] == modified_time:
        return cached[1]

    with open(file_path, "r", encoding="utf-8") as file:
        matrix = json.load(file)

    MATRIX_CACHE[filename] = (
        modified_time,
        matrix
    )

    return matrix


# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

def validate_filters(data):

    server = str(data.get("server", "eu")).lower()
    fight_type = str(data.get("fightType", "1vs1")).lower()

    try:
        min_ip = int(data.get("minIP", 1200))
        max_ip_diff = int(data.get("maxIPDiff", 0))
    except (TypeError, ValueError):
        raise ValueError("Invalid IP filter values.")

    if server not in SERVERS:
        raise ValueError("Invalid server.")

    if fight_type not in FIGHT_TYPES:
        raise ValueError("Invalid fight type.")

    if min_ip not in MIN_IP_VALUES:
        raise ValueError("Invalid minimum IP.")

    if max_ip_diff not in MAX_IP_DIFF_VALUES:
        raise ValueError("Invalid maximum IP difference.")

    return server, fight_type, min_ip, max_ip_diff


# --------------------------------------------------
# HTML
# --------------------------------------------------

HTML = r"""
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>Albion Online - Weapon Matchup Matrix</title>

    <style>

        :root {
            --bg: #101218;
            --panel: #191d27;
            --panel-light: #222735;
            --border: #303746;
            --text: #e8eaf0;
            --muted: #929aaa;
            --accent: #e5a83b;
            --green: #42bd82;
            --red: #e56c6c;
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            padding: 24px;
            background: var(--bg);
            color: var(--text);
            font-family: Arial, sans-serif;
        }

        .container {
            max-width: 1800px;
            margin: auto;
        }

        header {
            margin-bottom: 24px;
        }

        h1 {
            margin: 0 0 8px;
            font-size: 28px;
        }

        .subtitle {
            color: var(--muted);
            font-size: 14px;
        }

        .panel {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 18px;
            margin-bottom: 20px;
        }

        .filters {
            display: grid;
            grid-template-columns: repeat(4, minmax(140px, 1fr)) auto;
            gap: 14px;
            align-items: end;
        }

        .filter label {
            display: block;
            color: var(--muted);
            font-size: 12px;
            margin-bottom: 8px;
        }

        select {
            width: 100%;
            padding: 11px;
            background: var(--panel-light);
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 6px;
            font-size: 14px;
        }

        button {
            cursor: pointer;
            border: none;
            border-radius: 6px;
            padding: 11px 18px;
            font-weight: bold;
        }

        .apply-button {
            background: var(--accent);
            color: #171717;
            min-width: 120px;
        }

        .apply-button:disabled {
            opacity: 0.5;
            cursor: wait;
        }

        .status {
            margin-top: 12px;
            color: var(--muted);
            font-size: 12px;
        }

        .stats {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 14px;
            margin-bottom: 20px;
        }

        .stat {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 18px;
        }

        .stat-label {
            color: var(--muted);
            font-size: 12px;
            margin-bottom: 8px;
        }

        .stat-value {
            font-size: 24px;
            font-weight: bold;
        }

        .content {
            display: grid;
            grid-template-columns: minmax(0, 1fr) 350px;
            gap: 20px;
            align-items: start;
        }

        .matrix-panel {
            overflow: hidden;
        }

        .matrix-scroll {
            overflow: auto;
            max-height: 75vh;
        }

        table {
            border-collapse: separate;
            border-spacing: 3px;
            width: max-content;
            min-width: 100%;
        }

        th, td {
            text-align: center;
            min-width: 82px;
            height: 65px;
            padding: 5px;
            background: var(--panel-light);
            border-radius: 5px;
        }

        th {
            position: sticky;
            top: 0;
            z-index: 2;
            font-size: 11px;
            color: var(--muted);
        }

        th:first-child {
            left: 0;
            z-index: 3;
        }

        .weapon-header {
            position: sticky;
            left: 0;
            z-index: 1;
            min-width: 130px;
            text-align: left;
            background: var(--panel);
        }

        .weapon-label {
            display: flex;
            align-items: center;
            gap: 7px;
            font-size: 12px;
            font-weight: bold;
        }

        .weapon-label img {
            width: 34px;
            height: 34px;
            object-fit: contain;
        }

        .weapon-column img {
            width: 38px;
            height: 38px;
            object-fit: contain;
        }

        .weapon-column {
            vertical-align: middle;
        }

        .matchup {
            width: 100%;
            height: 100%;
            min-height: 55px;
            padding: 5px;
            background: transparent;
            color: var(--text);
            border-radius: 4px;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            gap: 4px;
        }

        .matchup:hover {
            background: #394253;
        }

        .winrate {
            font-size: 15px;
            font-weight: bold;
        }

        .winrate.good {
            color: var(--green);
        }

        .winrate.bad {
            color: var(--red);
        }

        .fight-count {
            font-size: 10px;
            color: var(--muted);
        }

        .mirror {
            color: var(--muted);
            font-size: 13px;
            font-weight: bold;
        }

        .empty {
            color: #505968;
        }

        .details {
            position: sticky;
            top: 20px;
        }

        .details h2 {
            margin: 0 0 16px;
            font-size: 18px;
        }

        .details-placeholder {
            color: var(--muted);
            font-size: 13px;
            line-height: 1.6;
        }

        .matchup-title {
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 18px;
        }

        .matchup-title img {
            width: 48px;
            height: 48px;
            object-fit: contain;
        }

        .matchup-title strong {
            display: block;
            font-size: 14px;
        }

        .matchup-title span {
            color: var(--muted);
            font-size: 12px;
        }

        .detail-stats {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 8px;
            margin-bottom: 18px;
        }

        .detail-stat {
            background: var(--panel-light);
            padding: 12px;
            border-radius: 6px;
        }

        .detail-stat span {
            display: block;
            color: var(--muted);
            font-size: 11px;
            margin-bottom: 6px;
        }

        .detail-stat strong {
            font-size: 17px;
        }

        .gear-section {
            margin-top: 18px;
        }

        .gear-section h3 {
            font-size: 13px;
            margin-bottom: 12px;
        }

        .gear-slot {
            margin-bottom: 14px;
        }

        .gear-slot-title {
            color: var(--muted);
            font-size: 11px;
            margin-bottom: 7px;
        }

        .gear-item {
            display: flex;
            align-items: center;
            gap: 9px;
            margin-bottom: 6px;
            background: var(--panel-light);
            padding: 6px;
            border-radius: 5px;
        }

        .gear-item img {
            width: 38px;
            height: 38px;
            object-fit: contain;
        }

        .gear-info {
            flex: 1;
            min-width: 0;
        }

        .gear-name {
            font-size: 11px;
            overflow-wrap: anywhere;
        }

        .gear-count {
            color: var(--muted);
            font-size: 11px;
            margin-top: 3px;
        }

        .error {
            color: var(--red);
        }

        @media (max-width: 1050px) {

            .content {
                grid-template-columns: 1fr;
            }

            .details {
                position: static;
            }

        }

        @media (max-width: 750px) {

            body {
                padding: 12px;
            }

            .filters {
                grid-template-columns: repeat(2, 1fr);
            }

            .apply-button {
                grid-column: span 2;
            }

            .stats {
                grid-template-columns: repeat(2, 1fr);
            }

        }

    </style>
</head>

<body>

<div class="container">

    <header>
        <h1>Albion Online - Weapon Matrix</h1>
        <div class="subtitle">
            Weapon matchup statistics based on collected kill data
        </div>
    </header>

    <section class="panel">

        <div class="filters">

            <div class="filter">
                <label for="server">Server</label>
                <select id="server">
                    <option value="eu">Europe</option>
                    <option value="na">North America</option>
                    <option value="asia">Asia</option>
                </select>
            </div>

            <div class="filter">
                <label for="fightType">Fight type</label>
                <select id="fightType">
                    <option value="1vs1">1 vs 1</option>
                    <option value="2vs2">2 vs 2</option>
                    <option value="others">Others</option>
                </select>
            </div>

            <div class="filter">
                <label for="minIP">Minimum IP (both players)</label>
                <select id="minIP">
                    <option value="1200">1200 IP</option>
                    <option value="1300">1300 IP</option>
                    <option value="1400">1400 IP</option>
                    <option value="1500">1500 IP</option>
                    <option value="1600">1600 IP</option>
                </select>
            </div>

            <div class="filter">
                <label for="maxIPDiff">Maximum IP difference</label>
                <select id="maxIPDiff">
                    <option value="0">Unlimited</option>
                    <option value="100">100 IP</option>
                    <option value="200">200 IP</option>
                    <option value="300">300 IP</option>
                    <option value="400">400 IP</option>
                </select>
            </div>

            <button
                class="apply-button"
                id="applyButton"
                onclick="applyFilters()"
            >
                Apply
            </button>

        </div>

        <div class="status" id="status">
            Select filters and click Apply.
        </div>

    </section>

    <section class="stats">

        <div class="stat">
            <div class="stat-label">Total kills</div>
            <div class="stat-value" id="totalKills">-</div>
        </div>

        <div class="stat">
            <div class="stat-label">Weapons</div>
            <div class="stat-value" id="totalWeapons">-</div>
        </div>

        <div class="stat">
            <div class="stat-label">Server</div>
            <div class="stat-value" id="selectedServer">-</div>
        </div>

        <div class="stat">
            <div class="stat-label">Fight type</div>
            <div class="stat-value" id="selectedFightType">-</div>
        </div>

    </section>

    <div class="content">

        <section class="panel matrix-panel">

            <h2>Weapon Matchups</h2>

            <div class="matrix-scroll">
                <table id="matrixTable">
                    <tbody>
                        <tr>
                            <td class="empty">
                                No matrix loaded.
                            </td>
                        </tr>
                    </tbody>
                </table>
            </div>

        </section>

        <aside class="panel details">

            <h2>Matchup Details</h2>

            <div id="detailsContent" class="details-placeholder">
                Select a matchup in the matrix to see its statistics
                and commonly used equipment.
            </div>

        </aside>

    </div>

</div>


<script>

let currentMatrix = null;


function formatNumber(value) {

    return Number(value || 0).toLocaleString("en-US", {
        maximumFractionDigits: 2
    });

}


function escapeHtml(value) {

    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);

}


// --------------------------------------------------
// LOAD MATRIX
// --------------------------------------------------

async function applyFilters() {

    const button = document.getElementById("applyButton");
    const status = document.getElementById("status");

    const filters = {
        server: document.getElementById("server").value,
        fightType: document.getElementById("fightType").value,
        minIP: Number(document.getElementById("minIP").value),
        maxIPDiff: Number(document.getElementById("maxIPDiff").value)
    };

    button.disabled = true;
    button.textContent = "Loading...";
    status.textContent = "Loading pre-generated matrix...";

    try {

        const response = await fetch("/api/matrix", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(filters)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Could not load matrix.");
        }

        currentMatrix = result;

        renderMatrix(result);
        renderStats(result);

        status.textContent =
            `Loaded ${result.server.toUpperCase()} / ` +
            `${result.fightSize} / ` +
            `${result.minIP} IP / ` +
            `${result.maxIPDiff === 0 ? "Unlimited" : result.maxIPDiff + " IP difference"}`;

        document.getElementById("detailsContent").innerHTML =
            "Select a matchup in the matrix to see its statistics and equipment.";

    } catch (error) {

        status.innerHTML =
            `<span class="error">${escapeHtml(error.message)}</span>`;

        document.getElementById("matrixTable").innerHTML =
            `<tbody><tr><td class="empty">Could not load matrix.</td></tr></tbody>`;

        currentMatrix = null;

    } finally {

        button.disabled = false;
        button.textContent = "Apply";

    }

}


// --------------------------------------------------
// STATISTICS
// --------------------------------------------------

function renderStats(data) {

    document.getElementById("totalKills").textContent =
        formatNumber(data.totalKills);

    document.getElementById("totalWeapons").textContent =
        formatNumber(data.totalWeapons);

    document.getElementById("selectedServer").textContent =
        data.server.toUpperCase();

    document.getElementById("selectedFightType").textContent =
        data.fightSize;

}


// --------------------------------------------------
// MATRIX TABLE
// --------------------------------------------------

function renderMatrix(data) {

    const weapons = Object.values(data.weapons || {})
        .sort((a, b) => a.name.localeCompare(b.name));

    const table = document.getElementById("matrixTable");

    if (!weapons.length) {

        table.innerHTML = `
            <tbody>
                <tr>
                    <td class="empty">No weapon data available for these filters.</td>
                </tr>
            </tbody>
        `;

        return;
    }

    let html = "<thead><tr>";
    html += '<th class="weapon-header">Weapon</th>';

    for (const weapon of weapons) {

        html += `
            <th class="weapon-column" title="${escapeHtml(weapon.name)}">
                <img
                    src="${escapeHtml(weapon.image || "")}"
                    alt="${escapeHtml(weapon.name)}"
                    loading="lazy"
                >
            </th>
        `;

    }

    html += "</tr></thead><tbody>";

    for (const weapon of weapons) {

        html += "<tr>";

        html += `
            <td class="weapon-header">
                <div class="weapon-label">
                    <img
                        src="${escapeHtml(weapon.image || "")}"
                        alt=""
                        loading="lazy"
                    >
                    <span>${escapeHtml(weapon.name)}</span>
                </div>
            </td>
        `;

        for (const opponent of weapons) {

            if (weapon.name === opponent.name) {

                const mirror =
                    weapon.matchups?.[opponent.name]?.fights || 0;

                html += `
                    <td>
                        <div class="mirror">
                            ${formatNumber(mirror)}
                        </div>
                    </td>
                `;

                continue;
            }

            const matchup = weapon.matchups?.[opponent.name];

            if (!matchup || matchup.fights === 0) {

                html += `
                    <td>
                        <div class="empty">-</div>
                    </td>
                `;

                continue;
            }

            const winrate = Number(matchup.winrate || 0);

            const colorClass =
                winrate >= 50 ? "good" : "bad";

            html += `
                <td>
                    <button
                        class="matchup"
                        onclick="showMatchup('${encodeURIComponent(weapon.name)}', '${encodeURIComponent(opponent.name)}')"
                        title="${escapeHtml(weapon.name)} vs ${escapeHtml(opponent.name)}"
                    >
                        <span class="winrate ${colorClass}">
                            ${winrate.toFixed(1)}%
                        </span>

                        <span class="fight-count">
                            ${formatNumber(matchup.fights)} fights
                        </span>
                    </button>
                </td>
            `;

        }

        html += "</tr>";

    }

    html += "</tbody>";

    table.innerHTML = html;

}


// --------------------------------------------------
// MATCHUP DETAILS
// --------------------------------------------------

function showMatchup(encodedWeapon, encodedOpponent) {

    if (!currentMatrix) {
        return;
    }

    const weaponName = decodeURIComponent(encodedWeapon);
    const opponentName = decodeURIComponent(encodedOpponent);

    const weapon = currentMatrix.weapons[weaponName];

    const matchup = weapon?.matchups?.[opponentName];

    if (!matchup) {
        return;
    }

    const winrate = Number(matchup.winrate || 0);

    const html = `

        <div class="matchup-title">

            <img
                src="${escapeHtml(weapon.image || "")}"
                alt=""
            >

            <div>
                <strong>${escapeHtml(weaponName)}</strong>
                <span>vs ${escapeHtml(opponentName)}</span>
            </div>

        </div>

        <div class="detail-stats">

            <div class="detail-stat">
                <span>Winrate</span>
                <strong>${winrate.toFixed(2)}%</strong>
            </div>

            <div class="detail-stat">
                <span>Fights</span>
                <strong>${formatNumber(matchup.fights)}</strong>
            </div>

            <div class="detail-stat">
                <span>Wins</span>
                <strong>${formatNumber(matchup.wins)}</strong>
            </div>

            <div class="detail-stat">
                <span>Losses</span>
                <strong>${formatNumber(matchup.losses)}</strong>
            </div>

            <div class="detail-stat">
                <span>Average IP</span>
                <strong>${formatNumber(matchup.killerAvgIP)}</strong>
            </div>

            <div class="detail-stat">
                <span>Opponent average IP</span>
                <strong>${formatNumber(matchup.victimAvgIP)}</strong>
            </div>

        </div>

        <div class="gear-section">
            <h3>Commonly used equipment</h3>
            ${renderGear(matchup)}
        </div>

    `;

    document.getElementById("detailsContent").innerHTML = html;

}


// --------------------------------------------------
// GEAR
// --------------------------------------------------

function renderGear(matchup) {

    const gearUses = matchup.gearUses || {};
    const gearImages = matchup.gearImages || {};

    const slotOrder = [
        "Head",
        "Armor",
        "Shoes",
        "OffHand",
        "Cape",
        "Bag",
        "Mount",
        "Potion",
        "Food"
    ];

    let html = "";

    for (const slot of slotOrder) {

        const items = gearUses[slot];

        if (!items || Object.keys(items).length === 0) {
            continue;
        }

        const sortedItems = Object.entries(items)
            .sort((a, b) => b[1] - a[1]);

        html += `
            <div class="gear-slot">
                <div class="gear-slot-title">
                    ${escapeHtml(slot)}
                </div>
        `;

        for (const [itemName, count] of sortedItems) {

            const image = gearImages[slot]?.[itemName] || "";

            html += `
                <div class="gear-item">

                    <img
                        src="${escapeHtml(image)}"
                        alt=""
                        loading="lazy"
                    >

                    <div class="gear-info">
                        <div class="gear-name">
                            ${escapeHtml(itemName)}
                        </div>

                        <div class="gear-count">
                            Used ${formatNumber(count)} times
                        </div>
                    </div>

                </div>
            `;

        }

        html += "</div>";

    }

    return html || `
        <div class="details-placeholder">
            No equipment statistics available.
        </div>
    `;

}


// --------------------------------------------------
// INITIAL LOAD
// --------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
    applyFilters();
});

</script>

</body>
</html>
"""


# --------------------------------------------------
# ROUTES
# --------------------------------------------------

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/matrix", methods=["POST"])
def api_matrix():

    try:

        data = request.get_json(silent=True) or {}

        server, fight_type, min_ip, max_ip_diff = validate_filters(data)

        matrix = load_matrix(
            server,
            fight_type,
            min_ip,
            max_ip_diff
        )

        return jsonify(matrix)

    except FileNotFoundError as error:

        return jsonify({
            "error": str(error)
        }), 404

    except ValueError as error:

        return jsonify({
            "error": str(error)
        }), 400

    except (OSError, json.JSONDecodeError) as error:

        app.logger.exception("Could not load matrix")

        return jsonify({
            "error": f"Could not read matrix: {error}"
        }), 500


# --------------------------------------------------
# ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("              ALBION MATRIX DASHBOARD")
    print("=" * 60)

    print(f"Matrix directory: {MATRIX_DIR}")
    print(f"Address: http://127.0.0.1:{PORT}")
    print(f"Network: http://YOUR-RASPBERRY-PI-IP:{PORT}")

    app.run(
        host=HOST,
        port=PORT,
        debug=False,
        threaded=True
    )
