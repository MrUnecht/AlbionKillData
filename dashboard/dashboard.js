let currentMatrix = null;
let currentMatrixOrder = "winrate";

const SLOT_ORDER = [
    "MainHand", "OffHand", "Head", "Armor",
    "Shoes", "Cape", "Potion", "Food"
];

const TIER_ORDER = ["S", "A", "B", "C", "D", "E"];

function formatNumber(value) {
    return Number(value || 0).toLocaleString("en-US", {
        maximumFractionDigits: 2
    });
}

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;",
        '"': "&quot;", "'": "&#039;"
    })[character]);
}

function setStatus(message, isError = false) {
    const status = document.getElementById("status");
    status.textContent = message;
    status.classList.toggle("error", isError);
}

// --------------------------------------------------
// IMAGE HELPERS
// --------------------------------------------------

function getWeaponImage(data, weapon) {
    if (!data || !weapon || !weapon.name) return "";
    return data.gearImages?.MainHand?.[weapon.name] || "";
}

// --------------------------------------------------
// LOAD MATRIX
// --------------------------------------------------

async function applyFilters() {
    const filters = {
        server: document.getElementById("server").value,
        fightType: document.getElementById("fightType").value,
        minIP: Number(document.getElementById("minIP").value),
        maxIPDiff: Number(document.getElementById("maxIPDiff").value)
    };

    const filename =
        `matrix.${filters.server}.${filters.fightType}.` +
        `min${filters.minIP}.diff${filters.maxIPDiff}.json`;

    const matrixUrl = `./Data/Matrix/${filename}`;
    setStatus(`Loading ${filename} ...`);

    try {
        const response = await fetch(matrixUrl, { cache: "no-store" });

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
        hideWeaponOverview();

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

        document.getElementById("tierlist").innerHTML =
            '<p class="empty">Could not load tier list.</p>';

        document.getElementById("detailsContent").textContent =
            "Matchup details are unavailable until a matrix has loaded.";

        hideWeaponOverview();

        document.getElementById("totalKills").textContent = "-";
        document.getElementById("totalWeapons").textContent = "-";
        document.getElementById("selectedServer").textContent = "-";
        document.getElementById("selectedFightType").textContent = "-";

        setStatus(error.message, true);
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
    const weapons = Object.values(data.weapons || {}).sort((a, b) => {
        const scoreA = Number(a.overall?.[currentMatrixOrder] ?? -1);
        const scoreB = Number(b.overall?.[currentMatrixOrder] ?? -1);

        if (scoreB !== scoreA) return scoreB - scoreA;

        return Number(b.overall?.winrate ?? -1) -
               Number(a.overall?.winrate ?? -1);
    });

    const table = document.getElementById("matrixTable");

    if (!weapons.length) {
        table.innerHTML =
            '<tbody><tr><td class="empty">No weapon data available for these filters.</td></tr></tbody>';
        return;
    }

    let html = "<thead><tr><th class=\"weapon-header\">Weapon</th>";

    for (const weapon of weapons) {
        const weaponImage = getWeaponImage(data, weapon);

        html += `
            <th class="weapon-column" title="${escapeHtml(weapon.name)}">
                <img src="${escapeHtml(weaponImage)}"
                     alt="${escapeHtml(weapon.name)}" loading="lazy">
            </th>
        `;
    }

    html += "</tr></thead><tbody>";

    for (const weapon of weapons) {
        const weaponImage = getWeaponImage(data, weapon);
        html += "<tr>";

        html += `
            <td class="weapon-header">
                <div class="weapon-label">
                    <img src="${escapeHtml(weaponImage)}"
                         alt="" loading="lazy">
                    <div class="weapon-info">
                        <button class="weapon-name weapon-select"
                                type="button"
                                data-select-weapon="${escapeHtml(weapon.name)}"
                                title="Show ${escapeHtml(weapon.name)} overview">
                            ${escapeHtml(weapon.name)}
                        </button>
                        <div class="weapon-overall-stats">
                            <span class="weapon-overall-winrate ${
                                Number(weapon.overall?.winrate || 0) >= 50
                                    ? "good" : "bad"
                            }">
                                WR: ${Number(weapon.overall?.winrate || 0).toFixed(2)}%
                            </span>
                            <span class="weapon-overall-pickrate">
                                - Usages: ${Number(weapon.overall?.pickrate || 0).toFixed(2)}%
                            </span>
                        </div>
                    </div>
                </div>
            </td>
        `;

        for (const opponent of weapons) {
            if (weapon.name === opponent.name) {
                const mirror = weapon.matchups?.[opponent.name]?.fights || 0;
                html += `<td><div class="mirror">${formatNumber(mirror)}</div></td>`;
                continue;
            }

            const matchup = weapon.matchups?.[opponent.name];

            if (!matchup || Number(matchup.fights) === 0) {
                html += `<td><div class="empty">-</div></td>`;
                continue;
            }

            const winrate = Number(matchup.winrate || 0);
            const colorClass = winrate >= 50 ? "good" : "bad";

            html += `
                <td>
                    <button class="matchup" type="button"
                            data-weapon="${escapeHtml(weapon.name)}"
                            data-opponent="${escapeHtml(opponent.name)}"
                            title="${escapeHtml(weapon.name)} vs ${escapeHtml(opponent.name)}">
                        <span class="winrate ${colorClass}">${winrate.toFixed(2)}%</span>
                        <span class="fight-count">${formatNumber(matchup.fights)} fights</span>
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
// WEAPON OVERVIEW
// --------------------------------------------------

function hideWeaponOverview() {
    const section = document.getElementById("weaponOverview");
    const content = document.getElementById("weaponOverviewContent");

    if (section) section.hidden = true;
    if (content) content.innerHTML = "";
}

function calculateWeaponOverview(weapon) {
    const matchups = Object.entries(weapon.matchups || {});

    let totalIP = 0;
    let totalIPFights = 0;
    const aggregatedGear = {};

    for (const [, matchup] of matchups) {
        const fights = Number(matchup.fights || 0);

        if (fights <= 0) continue;

        // killerAvgIP is the selected weapon's IP in this weapon's matchup row.
        // Weight each matchup average by its fight count. Mirror matchups are
        // included here because the selected weapon is still the killer side.
        const killerAvgIP = Number(matchup.killerAvgIP);

        if (Number.isFinite(killerAvgIP)) {
            totalIP += killerAvgIP * fights;
            totalIPFights += fights;
        }

        // gearUses also describes the selected weapon's killer-side equipment.
        // Sum the item counts across all matchups, including mirror matchups.
        const gearUses = matchup.gearUses || {};

        for (const [slot, items] of Object.entries(gearUses)) {
            if (!aggregatedGear[slot]) aggregatedGear[slot] = {};

            for (const [itemName, countValue] of Object.entries(items || {})) {
                const count = Number(countValue || 0);
                aggregatedGear[slot][itemName] =
                    (aggregatedGear[slot][itemName] || 0) + count;
            }
        }
    }

    const strongest = matchups
        .filter(([opponentName, matchup]) =>
            opponentName !== weapon.name &&
            Number(matchup.fights || 0) > 0 &&
            Number(matchup.winrate) > 50
        )
        .sort((a, b) => Number(b[1].winrate) - Number(a[1].winrate));

    const weakest = matchups
        .filter(([opponentName, matchup]) =>
            opponentName !== weapon.name &&
            Number(matchup.fights || 0) > 0 &&
            Number(matchup.winrate) < 50
        )
        .sort((a, b) => Number(a[1].winrate) - Number(b[1].winrate));

    return {
        averageIP: totalIPFights > 0 ? totalIP / totalIPFights : null,
        aggregatedGear,
        strongest,
        weakest
    };
}

function renderWeaponMatchupList(entries, weaponName) {
    if (!entries.length) {
        return '<p class="overview-empty">No qualifying matchups in this dataset.</p>';
    }

    return entries.map(([opponentName, matchup]) => {
        const opponentImage =
            currentMatrix.gearImages?.MainHand?.[opponentName] || "";
        const winrate = Number(matchup.winrate || 0);

        return `
            <button class="overview-matchup" type="button"
                    data-weapon="${escapeHtml(weaponName)}"
                    data-opponent="${escapeHtml(opponentName)}"
                    title="Open ${escapeHtml(weaponName)} vs ${escapeHtml(opponentName)} details">
                <img src="${escapeHtml(opponentImage)}"
                     alt="" loading="lazy">
                <span class="overview-matchup-name">${escapeHtml(opponentName)}</span>
                <span class="overview-matchup-result ${winrate >= 50 ? "good" : "bad"}">
                    ${winrate.toFixed(2)}%
                </span>
                <span class="overview-matchup-fights">
                    ${formatNumber(matchup.fights)} fights
                </span>
            </button>
        `;
    }).join("");
}

function showWeaponOverview(weaponName) {
    if (!currentMatrix) return;

    const weapon = currentMatrix.weapons?.[weaponName];
    if (!weapon) return;

    const overview = calculateWeaponOverview(weapon);
    const weaponImage = getWeaponImage(currentMatrix, weapon);
    const overall = weapon.overall || {};

    const html = `
        <div class="weapon-overview-header">
            <img src="${escapeHtml(weaponImage)}"
                 alt="${escapeHtml(weaponName)}">
            <div class="weapon-overview-heading">
                <h2>${escapeHtml(weaponName)}</h2>
                <span>Weapon overview</span>
            </div>
        </div>

        <div class="weapon-overview-stats">
            <div class="overview-stat">
                <span>Overall winrate</span>
                <strong class="${Number(overall.winrate || 0) >= 50 ? "good" : "bad"}">
                    ${formatNumber(overall.winrate)}%
                </strong>
            </div>
            <div class="overview-stat">
                <span>Pickrate</span>
                <strong>${formatNumber(overall.pickrate)}%</strong>
            </div>
            <div class="overview-stat">
                <span>Average IP</span>
                <strong>${overview.averageIP === null
                    ? "N/A" : formatNumber(overview.averageIP)}</strong>
            </div>
            <div class="overview-stat">
                <span>Total fights</span>
                <strong>${formatNumber(overall.fights)}</strong>
            </div>
        </div>

        <div class="weapon-overview-grid">
            <section class="overview-section overview-equipment">
                <h3>Most used equipment</h3>
                ${renderGear(
                    { gearUses: overview.aggregatedGear },
                    currentMatrix.gearImages || {}
                )}
            </section>

            <section class="overview-section">
                <h3>Strongest matchups <span>(over 50% WR)</span></h3>
                <div class="overview-matchup-list">
                    ${renderWeaponMatchupList(overview.strongest, weaponName)}
                </div>
            </section>

            <section class="overview-section">
                <h3>Weakest matchups <span>(under 50% WR)</span></h3>
                <div class="overview-matchup-list">
                    ${renderWeaponMatchupList(overview.weakest, weaponName)}
                </div>
            </section>
        </div>
    `;

    document.getElementById("weaponOverviewContent").innerHTML = html;
    document.getElementById("weaponOverview").hidden = false;
}

// --------------------------------------------------
// WEAPON TIER LIST
// --------------------------------------------------

function renderTierList(data) {
    const container = document.getElementById("tierlist");
    if (!container) return;

    const weapons = Object.values(data.weapons || {})
        .map(weapon => ({
            ...weapon,
            winrate: Number(weapon.overall?.winrate ?? 0),
            pickrate: Number(weapon.overall?.pickrate ?? 0),
            score: Number(weapon.overall?.[currentMatrixOrder] ?? 0)
        }))
        .filter(weapon => Number.isFinite(weapon.score));

    if (!weapons.length) {
        container.innerHTML = '<p class="empty">No weapon data available.</p>';
        return;
    }

    weapons.sort((a, b) => b.score - a.score);

    const tiers = { S: [], A: [], B: [], C: [], D: [], E: [] };

    const sTierCutoff = weapons.length >= 3 ? weapons[2].score : null;
    const remaining = [];

    for (const weapon of weapons) {
        if (sTierCutoff !== null && weapon.score >= sTierCutoff) {
            tiers.S.push(weapon);
        } else {
            remaining.push(weapon);
        }
    }

    if (remaining.length > 0) {
        const maxValue = remaining[0].score;
        const minValue = remaining[remaining.length - 1].score;
        const range = maxValue - minValue;
        const weights = [1, 2, 3, 4, 5];
        const totalWeight = weights.reduce((sum, value) => sum + value, 0);

        if (range === 0) {
            tiers.A.push(...remaining);
        } else {
            const thresholds = [];
            let boundary = maxValue;

            for (const weight of weights) {
                boundary -= range * weight / totalWeight;
                thresholds.push(boundary);
            }

            for (const weapon of remaining) {
                const score = weapon.score;

                if (score >= thresholds[0]) tiers.A.push(weapon);
                else if (score >= thresholds[1]) tiers.B.push(weapon);
                else if (score >= thresholds[2]) tiers.C.push(weapon);
                else if (score >= thresholds[3]) tiers.D.push(weapon);
                else tiers.E.push(weapon);
            }
        }
    }

    let html = "";

    for (const tier of TIER_ORDER) {
        const tierWeapons = tiers[tier];

        html += `
            <div class="tier-row tier-${tier.toLowerCase()}">
                <div class="tier-label">${tier}</div>
                <div class="tier-weapons">
        `;

        if (tierWeapons.length === 0) {
            html += '<span class="tier-empty">-</span>';
        } else {
            for (const weapon of tierWeapons) {
                const weaponImage = getWeaponImage(data, weapon);

                html += `
                    <div class="tier-weapon" title="${escapeHtml(weapon.name)}">
                        <img src="${escapeHtml(weaponImage)}"
                             alt="${escapeHtml(weapon.name)}" loading="lazy">
                        <span class="tier-weapon-name">${escapeHtml(weapon.name)}</span>
                        <div class="tier-weapon-stats">
                            <span class="tier-weapon-winrate ${
                                weapon.winrate >= 50 ? "good" : "bad"
                            }">Winrate: ${weapon.winrate.toFixed(2)}%</span>
                            <span class="tier-weapon-pickrate">
                                Pickrate: ${weapon.pickrate.toFixed(2)}%
                            </span>
                        </div>
                    </div>
                `;
            }
        }

        html += "</div></div>";
    }

    container.innerHTML = html;
}

// --------------------------------------------------
// DASHBOARD VIEW AND SORTING
// --------------------------------------------------

function setMatrixOrder(metric) {
    currentMatrixOrder = metric;

    if (currentMatrix) {
        renderMatrix(currentMatrix);
        renderTierList(currentMatrix);
    }
}

function setViewMode(mode) {
    document.getElementById("matrixView").hidden = mode !== "matrix";
    document.getElementById("tierlistView").hidden = mode !== "tierlist";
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
    const weaponImage = getWeaponImage(currentMatrix, weapon);

    const html = `
        <div class="matchup-title">
            <img src="${escapeHtml(weaponImage)}" alt="">
            <div>
                <strong>${escapeHtml(weaponName)}</strong>
                <span>vs ${escapeHtml(opponentName)}</span>
            </div>
        </div>

        <div class="detail-stats">
            <div class="detail-stat">
                <span>Winrate</span><strong>${winrate.toFixed(2)}%</strong>
            </div>
            <div class="detail-stat">
                <span>Fights</span><strong>${formatNumber(matchup.fights)}</strong>
            </div>
            <div class="detail-stat">
                <span>Wins</span><strong>${formatNumber(matchup.wins)}</strong>
            </div>
            <div class="detail-stat">
                <span>Losses</span><strong>${formatNumber(matchup.losses)}</strong>
            </div>
            <div class="detail-stat">
                <span>Average IP</span><strong>${formatNumber(matchup.killerAvgIP)}</strong>
            </div>
            <div class="detail-stat">
                <span>Opponent average IP</span><strong>${formatNumber(matchup.victimAvgIP)}</strong>
            </div>
        </div>

        <div class="gear-section">
            <h3>Commonly used equipment</h3>
            ${renderGear(matchup, currentMatrix.gearImages || {})}
        </div>
    `;

    document.getElementById("detailsContent").innerHTML = html;
}

// --------------------------------------------------
// GEAR
// --------------------------------------------------

function renderGear(matchup, matrixGearImages = {}) {
    const gearUses = matchup.gearUses || {};
    const gearImages = matrixGearImages || {};
    const TOP_ITEMS = 3;

    let html = "";

    for (const slot of SLOT_ORDER) {
        const items = gearUses[slot];

        if (!items || Object.keys(items).length === 0) continue;

        const sortedItems = Object.entries(items)
            .sort((a, b) => Number(b[1]) - Number(a[1]))
            .slice(0, TOP_ITEMS);

        html += `
            <div class="gear-slot">
                <div class="gear-slot-title">${escapeHtml(slot)}</div>
        `;

        for (const [itemName, count] of sortedItems) {
            const image = gearImages[slot]?.[itemName] || "";

            html += `
                <div class="gear-item">
                    <img src="${escapeHtml(image)}" alt="" loading="lazy">
                    <div class="gear-info">
                        <div class="gear-name">${escapeHtml(itemName)}</div>
                        <div class="gear-count">Used ${formatNumber(count)} times</div>
                    </div>
                </div>
            `;
        }

        html += "</div>";
    }

    return html || `
        <div class="details-placeholder">No equipment statistics available.</div>
    `;
}

// --------------------------------------------------
// INITIALIZATION
// --------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
    const filterIds = ["server", "fightType", "minIP", "maxIPDiff"];

    filterIds.forEach(id => {
        document.getElementById(id).addEventListener("change", applyFilters);
    });

    document.getElementById("matrixOrderBy")
        .addEventListener("change", event => setMatrixOrder(event.target.value));

    document.getElementById("viewMode")
        .addEventListener("change", event => setViewMode(event.target.value));

    document.getElementById("matrixTable").addEventListener("click", event => {
        const matchupButton = event.target.closest(
            "button[data-weapon][data-opponent]"
        );

        if (matchupButton) {
            showMatchup(
                matchupButton.dataset.weapon,
                matchupButton.dataset.opponent
            );
            return;
        }

        const weaponButton = event.target.closest("button[data-select-weapon]");

        if (weaponButton) {
            showWeaponOverview(weaponButton.dataset.selectWeapon);
        }
    });

    document.getElementById("weaponOverviewContent")
        .addEventListener("click", event => {
            const matchupButton = event.target.closest(
                "button[data-weapon][data-opponent]"
            );

            if (!matchupButton) return;

            showMatchup(
                matchupButton.dataset.weapon,
                matchupButton.dataset.opponent
            );
        });

    setViewMode("matrix");
    applyFilters();
});
