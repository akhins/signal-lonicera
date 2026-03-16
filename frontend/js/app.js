// State
let currentTab = 'dashboard';
let chart = null;
let lineSeries = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initChart();
    fetchStatus();
    fetchRecentSignals();
    fetchRecentAnalysis();
    
    setInterval(fetchStatus, 30000); // 30s
    setInterval(fetchRecentSignals, 30000);
    setInterval(fetchRecentAnalysis, 30000);
});

function showTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.add('hidden'));
    document.querySelectorAll('.nav-item').forEach(el => {
        el.classList.remove('active', 'text-primary', 'bg-primary/10');
        el.classList.add('text-gray-400');
    });
    
    document.getElementById(`tab-${tabId}`).classList.remove('hidden');
    const activeNav = document.querySelector(`.nav-item[onclick="showTab('${tabId}')"]`);
    if(activeNav) {
        activeNav.classList.remove('text-gray-400');
        activeNav.classList.add('active', 'text-primary', 'bg-primary/10');
    }
    document.getElementById('page-title').innerText = tabId.charAt(0).toUpperCase() + tabId.slice(1);
    
    if (tabId === 'signals') {
        fetchAllSignals();
    } else if (tabId === 'settings') {
        fetchSettings();
    } else if (tabId === 'logs') {
        fetchLogs();
    } else if (tabId === 'dashboard') {
        fetchStatus();
        fetchRecentSignals();
        if(chart) {
            chart.timeScale().fitContent();
        }
    }
    
    currentTab = tabId;
}

function initChart() {
    const container = document.getElementById('chart-container');
    chart = LightweightCharts.createChart(container, {
        layout: {
            background: { type: 'solid', color: 'transparent' },
            textColor: '#94a3b8',
        },
        grid: {
            vertLines: { color: 'rgba(51, 65, 85, 0.5)' },
            horzLines: { color: 'rgba(51, 65, 85, 0.5)' },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
        },
        rightPriceScale: {
            borderColor: 'rgba(51, 65, 85, 0.5)',
        },
        timeScale: {
            borderColor: 'rgba(51, 65, 85, 0.5)',
            timeVisible: true,
        },
    });

    lineSeries = chart.addCandlestickSeries({
        upColor: '#10b981',
        downColor: '#ef4444',
        borderVisible: false,
        wickUpColor: '#10b981',
        wickDownColor: '#ef4444'
    });
    
    document.getElementById('chart-symbol').addEventListener('change', (e) => {
        loadChartData(e.target.value);
    });
    
    loadChartData('BTCUSDT');
    
    window.addEventListener('resize', () => {
        chart.applyOptions({ width: container.clientWidth, height: container.clientHeight });
    });
}

async function loadChartData(symbol) {
    try {
        const fetchSym = symbol.replace('/', '');
        const res = await fetch(`/api/chart/${fetchSym}`);
        const data = await res.json();
        if(data && data.length > 0) {
            lineSeries.setData(data);
        }
    } catch (e) {
        console.error("Failed to load chart data", e);
    }
}

async function fetchStatus() {
    try {
        const res = await fetch('/api/status');
        const data = await res.json();
        
        document.getElementById('stat-total-signals').innerText = data.total_signals;
        document.getElementById('stat-active-signals').innerText = data.active_signals;
        document.getElementById('stat-last-scan').innerText = new Date().toLocaleTimeString();
        
        const dot = document.getElementById('status-dot');
        const ping = document.getElementById('status-ping');
        const text = document.getElementById('bot-status-text');
        
        if(data.scanning) {
            dot.className = "relative inline-flex rounded-full h-3 w-3 bg-accent";
            ping.className = "animate-ping absolute inline-flex h-full w-full rounded-full bg-accent opacity-75 hidden md:block";
            text.innerText = `Scanning... (${data.last_scan_mode || 'N/A'})`;
        } else if(data.is_active) {
            dot.className = "relative inline-flex rounded-full h-3 w-3 bg-success";
            ping.className = "animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75 hidden md:block";
            text.innerText = "Scanner Active";
        } else {
            dot.className = "relative inline-flex rounded-full h-3 w-3 bg-slate-500";
            ping.className = "hidden";
            text.innerText = "Scanner Paused";
        }
    } catch (e) {
        console.error(e);
    }
}

async function fetchRecentAnalysis() {
    try {
        const res = await fetch('/api/scan/last');
        const data = await res.json();
        const tbody = document.getElementById('recent-analysis-table');
        if (!tbody) return;

        tbody.innerHTML = '';
        if (!data || data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="py-4 text-center text-slate-500">No analysis yet.</td></tr>`;
            return;
        }

        data.slice(0, 10).forEach(row => {
            const condOk =
                (row.trend === 'LONG' && row.macd_up_cross && row.stoch_up_cross) ||
                (row.trend === 'SHORT' && row.macd_down_cross && row.stoch_down_cross);

            const condClass = condOk ? 'text-success' : 'text-slate-300';
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="py-3 px-4 text-slate-400">${new Date(row.timestamp).toLocaleTimeString()}</td>
                <td class="py-3 px-4 font-bold text-white">${row.symbol}</td>
                <td class="py-3 px-4">${row.trend || '-'}</td>
                <td class="py-3 px-4 ${condClass}">
                    MACD: ${row.macd_up_cross || row.macd_down_cross ? 'OK' : 'NO'} /
                    Stoch: ${row.stoch_up_cross || row.stoch_down_cross ? 'OK' : 'NO'}
                </td>
                <td class="py-3 px-4">${row.atr != null ? row.atr.toFixed(5) : '-'}</td>
                <td class="py-3 px-4">${row.triggered ? '<span class="text-success font-semibold">SIGNAL</span>' : '-'}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

async function fetchRecentSignals() {
    try {
        const res = await fetch('/api/signals?limit=5');
        const data = await res.json();
        
        const tbody = document.getElementById('recent-signals-table');
        tbody.innerHTML = '';
        
        if(data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" class="py-4 text-center text-slate-500">No signals found yet.</td></tr>`;
            return;
        }
        
        data.forEach(sig => {
            const dirColor = sig.direction === 'LONG' ? 'text-success' : 'text-danger';
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td class="py-3 px-4">${new Date(sig.timestamp).toLocaleTimeString()}</td>
                <td class="py-3 px-4 font-bold text-white">${sig.symbol}</td>
                <td class="py-3 px-4 font-bold ${dirColor}">${sig.direction}</td>
                <td class="py-3 px-4">${sig.entry_price.toFixed(4)}</td>
                <td class="py-3 px-4">${sig.stop_loss.toFixed(4)}</td>
                <td class="py-3 px-4">${sig.take_profit.toFixed(4)}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

async function fetchAllSignals() {
    try {
        const res = await fetch('/api/signals?limit=100');
        const data = await res.json();
        
        const tbody = document.getElementById('all-signals-table');
        tbody.innerHTML = '';
        
        if(data.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="py-4 text-center text-slate-500">No signals found yet.</td></tr>`;
            return;
        }
        
        data.forEach(sig => {
            const dirColor = sig.direction === 'LONG' ? 'text-success bg-success/10' : 'text-danger bg-danger/10';
            const tr = document.createElement('tr');
            tr.className = "hover:bg-slate-800/30 transition-colors";
            tr.innerHTML = `
                <td class="py-3 px-4 text-slate-400">#${sig.id}</td>
                <td class="py-3 px-4">${new Date(sig.timestamp).toLocaleString()}</td>
                <td class="py-3 px-4 font-bold text-white">${sig.symbol}</td>
                <td class="py-3 px-4"><span class="px-2 py-1 rounded text-xs font-bold ${dirColor}">${sig.direction}</span></td>
                <td class="py-3 px-4 text-slate-300">${sig.entry_price.toFixed(5)}</td>
                <td class="py-3 px-4 text-danger">${sig.stop_loss.toFixed(5)}</td>
                <td class="py-3 px-4 text-success">${sig.take_profit.toFixed(5)}</td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.error(e);
    }
}

async function fetchLogs() {
    try {
        const res = await fetch('/api/logs?limit=100');
        const data = await res.json();
        
        const container = document.getElementById('logs-container');
        container.innerHTML = '';
        
        if(data.length === 0) {
            container.innerHTML = `<div class="text-slate-500 text-center py-10">No logs found.</div>`;
            return;
        }
        
        data.forEach(log => {
            let color = 'text-slate-300';
            if(log.level === 'ERROR') color = 'text-danger';
            if(log.level === 'WARNING') color = 'text-yellow-400';
            if(log.level === 'INFO') color = 'text-primary';
            
            const div = document.createElement('div');
            div.className = 'mb-2 border-b border-slate-700/30 pb-2 hover:bg-slate-800/50 p-1 rounded transition-colors';
            div.innerHTML = `<span class="text-slate-500">[${new Date(log.timestamp).toISOString()}]</span> <span class="font-bold ${color}">[${log.level}]</span> <span class="text-slate-300 tracking-wide">${log.message}</span>`;
            container.appendChild(div);
        });
    } catch (e) {
        console.error(e);
    }
}

async function fetchSettings() {
    try {
        const res = await fetch('/api/settings');
        const data = await res.json();
        if(data) {
            document.getElementById('tg-token').value = data.telegram_token || '';
            document.getElementById('tg-chat-id').value = data.telegram_chat_id || '';
            document.getElementById('scanner-active').checked = data.is_active;
            updateToggleBtnUI(data.is_active);
        }
    } catch (e) {
        console.error(e);
    }
}

async function saveSettings() {
    const token = document.getElementById('tg-token').value;
    const chatId = document.getElementById('tg-chat-id').value;
    const isActive = document.getElementById('scanner-active').checked;
    
    try {
        const res = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                telegram_token: token,
                telegram_chat_id: chatId,
                is_active: isActive
            })
        });
        
        if(res.ok) {
            showToast("Settings saved successfully!");
            if(currentTab === 'dashboard') fetchStatus();
        } else {
            showToast("Failed to save settings.", true);
        }
    } catch (e) {
        console.error(e);
        showToast("Error saving settings.", true);
    }
}

function showToast(msg, isError = false) {
    const toast = document.getElementById('toast');
    document.getElementById('toast-message').innerText = msg;
    
    if(isError) {
        document.getElementById('toast-icon').innerHTML = `<svg class="w-5 h-5" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 20 20"><path d="M10 .5a9.5 9.5 0 1 0 9.5 9.5A9.51 9.51 0 0 0 10 .5Zm3.707 11.793a1 1 0 1 1-1.414 1.414L10 11.414l-2.293 2.293a1 1 0 0 1-1.414-1.414L8.586 10 6.293 7.707a1 1 0 0 1 1.414-1.414L10 8.586l2.293-2.293a1 1 0 0 1 1.414 1.414L11.414 10l2.293 2.293Z"/></svg>`;
        document.getElementById('toast-icon').className = "inline-flex items-center justify-center flex-shrink-0 w-8 h-8 text-red-500 bg-red-100 rounded-lg";
    } else {
        document.getElementById('toast-icon').innerHTML = `<svg class="w-5 h-5" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" fill="currentColor" viewBox="0 0 20 20"><path d="M10 .5a9.5 9.5 0 1 0 9.5 9.5A9.51 9.51 0 0 0 10 .5Zm3.707 8.207-4 4a1 1 0 0 1-1.414 0l-2-2a1 1 0 0 1 1.414-1.414L9 10.586l3.293-3.293a1 1 0 0 1 1.414 1.414Z"/></svg>`;
        document.getElementById('toast-icon').className = "inline-flex items-center justify-center flex-shrink-0 w-8 h-8 text-green-500 bg-green-100 rounded-lg";
    }
    
    toast.style.transform = "translateY(0)";
    setTimeout(() => {
        toast.style.transform = "translateY(150%)";
    }, 3000);
}

async function forceManualScan() {
    const btn = document.getElementById('btn-force-scan');
    const originalHtml = btn.innerHTML;
    try {
        btn.innerHTML = `<svg class="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg> Scanning...`;
        btn.disabled = true;
        
        const res = await fetch('/api/scan', { method: 'POST' });
        if(res.ok) {
            showToast("Market scan started in background.");
            setTimeout(fetchStatus, 3000); // Check status shortly after
        }
    } catch (e) {
        showToast("Failed to initiate scan.", true);
    } finally {
        setTimeout(() => {
            btn.innerHTML = originalHtml;
            btn.disabled = false;
        }, 2000);
    }
}

async function stopCurrentScan() {
    const btn = document.getElementById('btn-stop-current-scan');
    if (!btn) return;
    const originalHtml = btn.innerHTML;
    try {
        btn.innerHTML = `<svg class="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg> Stopping...`;
        btn.disabled = true;
        const res = await fetch('/api/scan/stop', { method: 'POST' });
        if (res.ok) {
            showToast("Stop requested.");
            setTimeout(fetchStatus, 1000);
        } else {
            showToast("Failed to stop scan.", true);
        }
    } catch (e) {
        showToast("Failed to stop scan.", true);
    } finally {
        setTimeout(() => {
            btn.innerHTML = originalHtml;
            btn.disabled = false;
        }, 1500);
    }
}

async function clearAllSignals() {
    if(!confirm("Are you sure you want to clear all signal history?")) return;
    
    try {
        const res = await fetch('/api/signals/clear', { method: 'POST' });
        if(res.ok) {
            showToast("All signals cleared.");
            fetchAllSignals();
            fetchRecentSignals();
            fetchStatus();
        } else {
            showToast("Failed to clear signals.", true);
        }
    } catch (e) {
        showToast("Error clearing signals.", true);
    }
}

async function toggleScanner() {
    const btn = document.getElementById('btn-toggle-scan');
    const originalHtml = btn.innerHTML;
    try {
        btn.innerHTML = `<svg class="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg> Please wait...`;
        btn.disabled = true;
        
        const settingsRes = await fetch('/api/settings');
        const settings = await settingsRes.json();
        
        const newStatus = !settings.is_active;
        
        const res = await fetch('/api/settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                telegram_token: settings.telegram_token || '',
                telegram_chat_id: settings.telegram_chat_id || '',
                is_active: newStatus
            })
        });
        
        if (res.ok) {
            showToast(newStatus ? "Scanner started." : "Scanner stopped.");
            document.getElementById('scanner-active').checked = newStatus;
            updateToggleBtnUI(newStatus);
            fetchStatus();
        }
    } catch (e) {
        showToast("Failed to toggle scanner.", true);
        btn.innerHTML = originalHtml;
    } finally {
        btn.disabled = false;
    }
}

function updateToggleBtnUI(isActive) {
    const btn = document.getElementById('btn-toggle-scan');
    if (!btn) return;
    
    if (isActive) {
        btn.innerHTML = `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 10a1 1 0 011-1h4a1 1 0 011 1v4a1 1 0 01-1 1h-4a1 1 0 01-1-1v-4z"></path></svg> Stop Scanner`;
        btn.className = "px-3 py-1.5 bg-danger/20 text-danger hover:bg-danger hover:text-white rounded-lg transition-all text-sm font-medium flex items-center gap-1 shadow-md";
    } else {
        btn.innerHTML = `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg> Start Scanner`;
        btn.className = "px-3 py-1.5 bg-success/20 text-success hover:bg-success hover:text-white rounded-lg transition-all text-sm font-medium flex items-center gap-1 shadow-md";
    }
}
