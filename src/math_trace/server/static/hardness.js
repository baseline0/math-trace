        function esc(value) {
            return String(value ?? "").replace(/[&<>"']/g, ch => ({
                "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
            }[ch]));
        }
        async function load() {
            const response = await fetch("/api/hardness/summary");
            if (!response.ok) {
                document.getElementById("status").textContent = "Could not load hardness report.";
                return;
            }
            const data = await response.json();
            document.getElementById("status").textContent =
                `Probe root: ${data.probeRoot} | ${data.totalStubs} stubs | ${data.totalTelemetryRecords} telemetry records`;
            const cards = document.getElementById("cards");
            cards.innerHTML = `
                <div class="card"><div class="value">${data.totalStubs}</div><div class="label">Stubs</div></div>
                <div class="card"><div class="value">${data.totalTelemetryRecords}</div><div class="label">Telemetry records</div></div>
                <div class="card"><div class="value">${data.cases.length}</div><div class="label">Cases</div></div>
            `;
            const cases = document.getElementById("cases");
            cases.innerHTML = data.cases.map(item => `
                <tr>
                    <td><strong>${esc(item.case_id)}</strong><div class="muted">${esc(item.targets.join(", "))}</div></td>
                    <td>${item.stubs}</td>
                    <td>${item.attempt_records.length}</td>
                    <td>${item.max_backtracks}</td>
                    <td>${Number(item.mean_proof_steps).toFixed(2)}</td>
                    <td>${esc(item.friction_mix || "-")}</td>
                </tr>
            `).join("");
            const attempts = document.getElementById("attempts");
            const rows = data.cases.flatMap(item => item.attempt_records.map(attempt => `
                <tr>
                    <td>${esc(attempt.case_id)}</td>
                    <td>${esc(attempt.target_name)}</td>
                    <td class="${attempt.status === "ok" ? "status-ok" : "status-error"}">${esc(attempt.status)}</td>
                    <td>${esc(attempt.friction)}</td>
                    <td>${attempt.proof_steps ?? "-"}</td>
                    <td>${attempt.backtracks ?? "-"}</td>
                    <td><pre>${esc((attempt.error_message || "").slice(0, 180))}</pre></td>
                </tr>
            `));
            attempts.innerHTML = rows.join("");
        }
        load().catch(error => {
            document.getElementById("status").textContent = `Failed to load report: ${error}`;
        });
