document.addEventListener('DOMContentLoaded', () => {
    
    const ui = {
        grid: document.getElementById('ticket-list'),
        btnRun: document.getElementById('runAllBtn'),
        btnText: document.querySelector('.btn-text'),
        btnLoader: document.querySelector('.btn-loader'),
        overlay: document.getElementById('overlay'),
        drawer: document.getElementById('audit-drawer'),
        btnClose: document.getElementById('close-drawer'),
        
        statTotal: document.getElementById('stat-total'),
        statResolved: document.getElementById('stat-resolved'),
        statEscalated: document.getElementById('stat-escalated'),
        statProcessing: document.getElementById('stat-processing'),
        
        // Drawer elements
        drwTitle: document.getElementById('drawer-title'),
        drwTimeline: document.getElementById('drawer-timeline'),
        drwFinalStatus: document.getElementById('drawer-final-status'),
        drwResponse: document.getElementById('drawer-response-text'),
        drwConf: document.getElementById('drawer-confidence'),
        drwNote: document.getElementById('drawer-note'),
        drwClassInfo: document.getElementById('drawer-classification'),
        drwFinalBox: document.querySelector('.final-decision-box'),
        toastContainer: document.getElementById('toast-container')
    };

    function showToast(message) {
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.innerHTML = `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fcd34d" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg> <span>${message}</span>`;
        ui.toastContainer.appendChild(toast);
        
        setTimeout(() => {
            toast.classList.add('hiding');
            toast.addEventListener('animationend', () => {
                if(toast.parentNode) toast.parentNode.removeChild(toast);
            });
        }, 3000);
    }

    let tickets = [];
    let state = { total: 0, resolved: 0, escalated: 0, processing: 0 };
    let resultsMap = {};

    // 1. Initial Load
    async function loadTickets() {
        try {
            const res = await fetch('/api/tickets');
            tickets = await res.json();
            state.total = tickets.length;
            renderTickets();
            updateStats();
        } catch (e) {
            console.error("Failed to load tickets", e);
        }
    }

    // 2. Render initial grid
    function renderTickets() {
        ui.grid.innerHTML = '';
        tickets.forEach(t => {
            const row = document.createElement('div');
            row.className = 'ticket-row';
            row.id = `row-${t.ticket_id}`;
            row.innerHTML = `
                <div class="ticket-info">
                    <span class="ticket-id">${t.ticket_id}</span>
                    <span class="ticket-subject">${t.subject}</span>
                </div>
                <div class="status-badge status-pending" id="badge-${t.ticket_id}">Pending</div>
            `;
            
            row.addEventListener('click', () => {
                if(resultsMap[t.ticket_id]) {
                    openDrawer(resultsMap[t.ticket_id]);
                } else {
                    showToast("This ticket hasn't been processed yet!");
                }
            });
            
            ui.grid.appendChild(row);
        });
    }

    function updateStats() {
        ui.statTotal.textContent = state.total;
        ui.statResolved.textContent = state.resolved;
        ui.statEscalated.textContent = state.escalated;
        ui.statProcessing.textContent = state.processing;
    }

    function setBadge(id, status) {
        const badge = document.getElementById(`badge-${id}`);
        if(badge) {
            badge.className = `status-badge status-${status.toLowerCase()}`;
            badge.textContent = status;
        }
    }

    // 3. Process Execution
    ui.btnRun.addEventListener('click', async () => {
        if(state.processing > 0) return; // Prevent double click
        
        ui.btnText.textContent = "Processing...";
        ui.btnLoader.classList.remove('hidden');
        ui.btnRun.disabled = true;
        
        // Process batch sequentially with a concurrency limit to avoid 429 Rate Limit errors from API
        const concurrencyLimit = 12;
        
        // Helper for concurrent array mapping
        async function asyncPool(poolLimit, array, iteratorFn) {
            const ret = [];
            const executing = [];
            for (const item of array) {
                const p = Promise.resolve().then(() => iteratorFn(item));
                ret.push(p);
                if (poolLimit <= array.length) {
                    const e = p.then(() => executing.splice(executing.indexOf(e), 1));
                    executing.push(e);
                    if (executing.length >= poolLimit) {
                        await Promise.race(executing);
                    }
                }
            }
            return Promise.all(ret);
        }

        await asyncPool(concurrencyLimit, tickets, async (t) => {
            const tid = t.ticket_id;
            state.processing++;
            updateStats();
            setBadge(tid, 'Processing');
            
            try {
                const res = await fetch(`/api/process/${tid}`, { method: 'POST' });
                const resultData = await res.json();
                
                resultsMap[tid] = resultData;
                
                state.processing--;
                if(resultData.final_decision === "Resolved") {
                    state.resolved++;
                    setBadge(tid, 'Resolved');
                } else {
                    state.escalated++;
                    setBadge(tid, 'Escalated');
                }
            } catch (err) {
                console.error("Failed on " + tid, err);
                state.processing--;
                state.escalated++;
                setBadge(tid, 'Escalated');
            }
            updateStats();
        });

        ui.btnText.textContent = "Processing Complete";
        ui.btnLoader.classList.add('hidden');
    });

    // 4. Drawer Logic
    function openDrawer(resultData) {
        ui.drwTitle.textContent = `Audit Log: ${resultData.ticket_id}`;
        
        // Classification
        const c = resultData.classification;
        ui.drwClassInfo.innerHTML = `
            <strong>Category:</strong> ${c.category} &nbsp;|&nbsp; 
            <strong>Urgency:</strong> ${c.urgency} &nbsp;|&nbsp; 
            <strong>Resolvable:</strong> ${c.resolvable}
        `;
        
        // Helper to format JSON and escaped newlines
        function formatOutput(str) {
            try {
                let parsed = JSON.parse(str);
                if (typeof parsed === 'string') return parsed.replace(/\\n/g, '\n');
                let pretty = JSON.stringify(parsed, null, 2);
                return pretty.replace(/\\n/g, '\n').replace(/\\"/g, '"');
            } catch(e) {
                if(!str) return "";
                return str.toString().replace(/\\n/g, '\n');
            }
        }

        // Timeline
        ui.drwTimeline.innerHTML = '';
        resultData.actions_taken.forEach(act => {
            ui.drwTimeline.innerHTML += `
                <div class="timeline-item">
                    <div class="tool-name">${act.tool}</div>
                    <div class="tool-args"><strong>Input:</strong>\n${formatOutput(act.input)}</div>
                    <div class="tool-output"><strong>Output:</strong>\n${formatOutput(act.output)}</div>
                </div>
            `;
        });
        
        // Final Decision
        ui.drwFinalStatus.textContent = `Decision: ${resultData.final_decision}`;
        ui.drwResponse.innerHTML = `<strong>Reply to Customer:</strong><div class="response-block">${resultData.response_to_customer || 'None'}</div>`;
        ui.drwConf.innerHTML = `<strong>Confidence Score:</strong> ${resultData.confidence_score}%`;
        
        let formattedAuditLog = resultData.audit_log.replace(/(\d+\.)/g, '<br/><br/><strong>$1</strong>');
        ui.drwNote.innerHTML = formattedAuditLog;
        
        if(resultData.final_decision === "Escalated") {
            ui.drwFinalBox.classList.add('escalated');
        } else {
             ui.drwFinalBox.classList.remove('escalated');
        }

        ui.overlay.classList.remove('hidden');
        ui.drawer.classList.remove('hidden');
    }

    function closeDrawer() {
        ui.overlay.classList.add('hidden');
        ui.drawer.classList.add('hidden');
    }

    ui.btnClose.addEventListener('click', closeDrawer);
    ui.overlay.addEventListener('click', closeDrawer);

    // Init
    loadTickets();
});
