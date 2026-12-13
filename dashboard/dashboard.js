
let currentMatrix = null;

const SLOT_ORDER = [
    "MainHand",
    "OffHand",
    "Head",
    "Armor",
    "Shoes",
    "Cape",
    "Potion",
    "Food"
];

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

function setStatus(message, isError = false) {
    const status = document.getElementById("status");
    status.textContent = message;
    status.classList.toggle("error", isError);
}

// --------------------------------------------------
// LOAD MATRIX
// --------------------------------------------------

async function applyFilters() {
    const button = document.getElementById("applyButton");

    const filters = {
        server: document.getElementById("server").value,
        fightType: document.getElementById("fightType").value,
        minIP: Number(document.getElementById("minIP").value),
        maxIPDiff: Number(document.getElementById("maxIPDiff").value)
    };

    const filename =
        `matrix.${filters.server}.${filters.fightType}.` +
        `min${filters.minIP}.diff${filters.maxIPDiff}.json`;

    // Relative URL is important for GitHub Pages project sites.
    const matrixUrl = `./Data/Matrix/${filename}`;

    button.disabled = true;
    button.textContent = "Loading...";
    setStatus(`Loading ${filename} ...`);

    try {
        const response = await fetch(matrixUrl, {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error(
                `Could not load ${filename} (HTTP ${response.status}).`
            );
        }

        const result = await response.json();

        if (!result || typeof result.weapons !== "object") {
            throw new Error("Unexpected matrix JSON format.");
        }

        currentMatrix = result;

        renderMatrix(result);
        renderStats(result);
        renderTierList(result);

        document.getElementById("detailsContent").textContent =
            "Select a matchup in the matrix to see its statistics and equipment.";

        const diffText = result.maxIPDiff === 0
            ? "Unlimited IP difference"
            : `${result.maxIPDiff} IP maximum difference`;

        setStatus(
            `Loaded ${String(result.server).toUpperCase()} / ` +
            `${result.fightSize} / ${result.minIP} minimum IP / ${diffText}.`
        );

    } catch (error) {
        currentMatrix = null;

        document.getElementById("matrixTable").innerHTML =
            '<tbody><tr><td class="empty">Could not load matrix.</td></tr></tbody>';

        document.getElementById("detailsContent").textContent =
            "Matchup details are unavailable until a matrix has loaded.";

        document.getElementById("totalKills").textContent = "-";
        document.getElementById("totalWeapons").textContent = "-";

        setStatus(error.message, true);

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
        String(data.server || "").toUpperCase();

    document.getElementById("selectedFightType").textContent =
        data.fightSize || "-";
}

// --------------------------------------------------
// MATRIX TABLE
// --------------------------------------------------

function renderMatrix(data) {
    const weapons = Object.values(data.weapons || {})
        .sort((a, b) => {
            const winrateA = Number(a.overall?.winrate ?? -1);
            const winrateB = Number(b.overall?.winrate ?? -1);

            // Highest overall winrate first.
            return winrateB - winrateA;
        });

    const table = document.getElementById("matrixTable");

    if (!weapons.length) {
        table.innerHTML =
            '<tbody><tr><td class="empty">No weapon data available for these filters.</td></tr></tbody>';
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
                    <div class="weapon-info">
                        <span class="weapon-name">
                            ${escapeHtml(weapon.name)}
                        </span>
                        <div class="weapon-overall-stats">
                            <span class="weapon-overall-winrate ${
                                Number(weapon.overall?.winrate || 0) >= 50 ? "good" : "bad"
                            }">
                               Winrate: ${Number(weapon.overall?.winrate || 0).toFixed(1)}%
                            </span>
                            <span class="weapon-overall-pickrate">
                                - Pickrate ${Number(weapon.overall?.pickrate || 0).toFixed(1)}%
                            </span>
                        </div>
                    </div>
                </div>
            </td>
        `;

        for (const opponent of weapons) {
            if (weapon.name === opponent.name) {
                const mirror =
                    weapon.matchups?.[opponent.name]?.fights || 0;

                html += `
                    <td>
                        <div class="mirror">${formatNumber(mirror)}</div>
                    </td>
                `;
                continue;
            }

            const matchup = weapon.matchups?.[opponent.name];

            if (!matchup || Number(matchup.fights) === 0) {
                html += `
                    <td><div class="empty">-</div></td>
                `;
                continue;
            }

            const winrate = Number(matchup.winrate || 0);
            const colorClass = winrate >= 50 ? "good" : "bad";

            html += `
                <td>
                    <button
                        class="matchup"
                        type="button"
                        data-weapon="${escapeHtml(weapon.name)}"
                        data-opponent="${escapeHtml(opponent.name)}"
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
// WEAPON TIER LIST
// --------------------------------------------------

let currentTierMetric = "winrate";

const TIER_ORDER = ["S", "A", "B", "C", "D", "E"];

function setTierMetric(metric) {

    currentTierMetric = metric;

    document.getElementById("tierWinrate")
        .classList.toggle("active", metric === "winrate");

    document.getElementById("tierPickrate")
        .classList.toggle("active", metric === "pickrate");

    if (currentMatrix) {
        renderTierList(currentMatrix);
    }
}


function renderTierList(data) {

    const container = document.getElementById("tierlist");

    if (!container) return;

    const weapons = Object.values(data.weapons || {})
        .map(weapon => ({
            ...weapon,
            score: Number(
                weapon.overall?.[currentTierMetric] ?? 0
            )
        }))
        .filter(weapon => Number.isFinite(weapon.score));

    if (!weapons.length) {
        container.innerHTML =
            '<p class="empty">No weapon data available.</p>';
        return;
    }

    // Highest value first.
    weapons.sort((a, b) => b.score - a.score);

    // --------------------------------------------------
    // S TIER: TOP 3 INCLUDING TIES
    // --------------------------------------------------

    const thirdScore = weapons.length >= 3
        ? weapons[2].score
        : null;

    const tiers = {
        S: [],
        A: [],
        B: [],
        C: [],
        D: [],
        E: []
    };

    const remaining = [];

    weapons.forEach(weapon => {

        if (
            thirdScore !== null &&
            weapon.score >= thirdScore &&
            tiers.S.length >= 3
        ) {
            tiers.S.push(weapon);
        } else if (tiers.S.length < 3) {
            tiers.S.push(weapon);
        } else {
            remaining.push(weapon);
        }
    });

    // --------------------------------------------------
    // A-E TIER RANGES
    // --------------------------------------------------

    if (remaining.length > 0) {

        const maxValue = remaining[0].score;
        const minValue = remaining[remaining.length - 1].score;

        const range = maxValue - minValue;

        // A has the smallest range, E the largest.
        // Relative widths: A=1, B=2, C=3, D=4, E=5.
        const weights = [1, 2, 3, 4, 5];
        const totalWeight = weights.reduce((a, b) => a + b, 0);

        let boundary = maxValue;

        const thresholds = [];

        for (let i = 0; i < weights.length; i++) {

            boundary -= range * weights[i] / totalWeight;

            thresholds.push(boundary);
        }

        remaining.forEach(weapon => {

            const score = weapon.score;

            if (score >= thresholds[0]) {
                tiers.A.push(weapon);
            } else if (score >= thresholds[1]) {
                tiers.B.push(weapon);
            } else if (score >= thresholds[2]) {
                tiers.C.push(weapon);
            } else if (score >= thresholds[3]) {
                tiers.D.push(weapon);
            } else {
                tiers.E.push(weapon);
            }
        });
    }

    // --------------------------------------------------
    // RENDER
    // --------------------------------------------------

    let html = "";

    const metricLabel = currentTierMetric === "winrate"
        ? "Winrate"
        : "Pickrate";

    for (const tier of TIER_ORDER) {

        const tierWeapons = tiers[tier];

        html += `
            <div class="tier-row tier-${tier.toLowerCase()}">

                <div class="tier-label">
                    ${tier}
                </div>

                <div class="tier-weapons">
        `;

        if (tierWeapons.length === 0) {

            html += `
                <span class="tier-empty">-</span>
            `;

        } else {

            for (const weapon of tierWeapons) {

                html += `
                    <div class="tier-weapon"
                         title="${escapeHtml(weapon.name)} - ${weapon.score.toFixed(2)}%">

                        <img
                            src="${escapeHtml(weapon.image || "")}"
                            alt="${escapeHtml(weapon.name)}"
                            loading="lazy"
                        >

                        <span class="tier-weapon-name">
                            ${escapeHtml(weapon.name)}
                        </span>

                        <span class="tier-weapon-score">
                            ${weapon.score.toFixed(1)}%
                        </span>

                    </div>
                `;
            }
        }

        html += `
                </div>
            </div>
        `;
    }

    container.innerHTML = html;
}


// --------------------------------------------------
// MATCHUP DETAILS
// --------------------------------------------------

function showMatchup(weaponName, opponentName) {
    if (!currentMatrix) return;

    const weapon = currentMatrix.weapons?.[weaponName];
    const matchup = weapon?.matchups?.[opponentName];

    if (!weapon || !matchup) return;

    const winrate = Number(matchup.winrate || 0);

    const html = `
        <div class="matchup-title">
            <img src="${escapeHtml(weapon.image || "")}" alt="">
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

    const TOP_ITEMS = 3;

    let html = "";

    for (const slot of SLOT_ORDER) {
        const items = gearUses[slot];

        if (!items || Object.keys(items).length === 0) {
            continue;
        }

        // Sort by usage count and keep only the top 3.
        const sortedItems = Object.entries(items)
            .sort((a, b) => Number(b[1]) - Number(a[1]))
            .slice(0, TOP_ITEMS);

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
// INITIALIZATION
// --------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("applyButton")
        .addEventListener("click", applyFilters);

    document.getElementById("matrixTable")
        .addEventListener("click", event => {
            const button = event.target.closest(
                "button[data-weapon][data-opponent]"
            );

            if (!button) return;

            showMatchup(
                button.dataset.weapon,
                button.dataset.opponent
            );
        });

    applyFilters();
});
