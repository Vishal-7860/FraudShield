// Admin Dashboard Operations

let typeChart = null;
let riskChart = null;
let deviceChart = null;

document.addEventListener('DOMContentLoaded', () => {
    // 1. Enforce Authentication
    checkAuthAndRedirect('admin');
    
    // 2. Load Dashboard Metrics
    loadAdminDashboard();
    
    // 3. Tab filter listeners for all vs fraud transactions
    const allTab = document.getElementById('tab-all-txs');
    const fraudTab = document.getElementById('tab-fraud-txs');
    
    if (allTab) {
        allTab.addEventListener('click', () => {
            allTab.classList.add('active');
            fraudTab.classList.remove('active');
            loadTransactions('all');
        });
    }
    
    if (fraudTab) {
        fraudTab.addEventListener('click', () => {
            fraudTab.classList.add('active');
            allTab.classList.remove('active');
            loadTransactions('fraud');
        });
    }
    
    // 4. Bind Export Buttons
    const exportCsvBtn = document.getElementById('btn-export-csv');
    if (exportCsvBtn) {
        exportCsvBtn.addEventListener('click', exportToCSV);
    }
    
    const exportPdfBtn = document.getElementById('btn-export-pdf');
    if (exportPdfBtn) {
        exportPdfBtn.addEventListener('click', exportToPDF);
    }
    
    // 5. Search User Listener
    const searchInput = document.getElementById('user-search');
    if (searchInput) {
        searchInput.addEventListener('input', filterUsersTable);
    }
});

// Load admin stats, charts, users, and alerts
async function loadAdminDashboard() {
    try {
        const response = await fetch(`${API_URL}/api/admin/dashboard`, {
            method: 'GET',
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to load administrator dashboard.');
        
        // 1. Update Stats Card Counters
        document.getElementById('stat-total-users').innerText = data.stats.total_users;
        document.getElementById('stat-blocked-users').innerText = data.stats.blocked_users;
        document.getElementById('stat-total-txs').innerText = data.stats.total_transactions;
        document.getElementById('stat-volume').innerText = `$${data.stats.total_volume.toLocaleString()}`;
        document.getElementById('stat-fraud-count').innerText = data.stats.fraud_count;
        document.getElementById('stat-fraud-rate').innerText = `${data.stats.fraud_rate}%`;
        
        // Update admin user profile name in sidebar
        const user = getUser();
        if (user) {
            document.getElementById('sidebar-username').innerText = `${user.username} (Admin)`;
        }
        
        // 2. Render Charts
        renderCharts(data.charts);
        
        // 3. Render Users Management Table
        renderUsers(data.users);
        
        // 4. Render Active Alerts
        renderAdminAlerts(data.alerts);
        
        // 5. Load Initial Transactions Log (default 'all')
        loadTransactions('all');
        
    } catch (err) {
        console.error(err);
        showNotification(err.message, 'danger');
    }
}

// Draw Chart.js visuals
function renderCharts(chartData) {
    const isDark = document.documentElement.getAttribute('data-theme') !== 'light';
    const textColor = isDark ? '#9ca3af' : '#4b5563';
    const gridColor = isDark ? 'rgba(255, 255, 255, 0.08)' : 'rgba(0, 0, 0, 0.08)';
    
    // Chart 1: Transaction Types (Doughnut)
    const ctxType = document.getElementById('chart-tx-types').getContext('2d');
    if (typeChart) typeChart.destroy();
    
    typeChart = new Chart(ctxType, {
        type: 'doughnut',
        data: {
            labels: Object.keys(chartData.types).map(k => k.charAt(0).toUpperCase() + k.slice(1)),
            datasets: [{
                data: Object.values(chartData.types),
                backgroundColor: ['#6366f1', '#10b981', '#6b7280'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: textColor, font: { family: 'Outfit' } }
                }
            }
        }
    });
    
    // Chart 2: Risks (Bar)
    const ctxRisk = document.getElementById('chart-risks').getContext('2d');
    if (riskChart) riskChart.destroy();
    
    riskChart = new Chart(ctxRisk, {
        type: 'bar',
        data: {
            labels: Object.keys(chartData.risks),
            datasets: [{
                label: 'Transactions Count',
                data: Object.values(chartData.risks),
                backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: { ticks: { color: textColor }, grid: { color: gridColor } },
                y: { ticks: { color: textColor }, grid: { color: gridColor } }
            }
        }
    });
    
    // Chart 3: Device (Pie)
    const ctxDevice = document.getElementById('chart-devices').getContext('2d');
    if (deviceChart) deviceChart.destroy();
    
    deviceChart = new Chart(ctxDevice, {
        type: 'polarArea',
        data: {
            labels: Object.keys(chartData.devices),
            datasets: [{
                data: Object.values(chartData.devices),
                backgroundColor: ['#3b82f6', '#ec4899', '#f59e0b'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: textColor, font: { family: 'Outfit' } }
                }
            },
            scales: {
                r: {
                    grid: { color: gridColor },
                    angleLines: { color: gridColor },
                    pointLabels: { color: textColor }
                }
            }
        }
    });
}

// Render user rows to administrative panel
function renderUsers(users) {
    const tbody = document.getElementById('users-table-body');
    if (!tbody) return;
    
    if (users.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-3">No users registered yet.</td></tr>`;
        return;
    }
    
    tbody.innerHTML = users.map(u => {
        const date = new Date(u.created_at).toLocaleDateString();
        const isBlocked = u.status === 'blocked';
        
        const actionBtn = isBlocked 
            ? `<button class="btn btn-sm btn-success me-2" onclick="toggleUserStatus(${u.id}, 'active')"><i class="bi bi-unlock"></i> Unblock</button>`
            : `<button class="btn btn-sm btn-warning me-2" onclick="toggleUserStatus(${u.id}, 'blocked')"><i class="bi bi-lock"></i> Block</button>`;
            
        return `
            <tr class="user-row" data-username="${u.username}" data-name="${u.profile?.full_name || ''}">
                <td><strong>${u.username}</strong></td>
                <td>${u.profile?.full_name || '<em class="text-muted">Not Set</em>'}</td>
                <td>${u.email}</td>
                <td>$${u.balance.toFixed(2)}</td>
                <td>
                    <span class="status-badge ${isBlocked ? 'blocked' : 'active'}">
                        ${u.status.toUpperCase()}
                    </span>
                </td>
                <td>
                    ${actionBtn}
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${u.id})"><i class="bi bi-trash"></i> Delete</button>
                </td>
            </tr>
        `;
    }).join('');
}

// Filter users in search box
function filterUsersTable(e) {
    const query = e.target.value.toLowerCase();
    const rows = document.querySelectorAll('.user-row');
    
    rows.forEach(row => {
        const username = row.getAttribute('data-username').toLowerCase();
        const fullName = row.getAttribute('data-name').toLowerCase();
        
        if (username.includes(query) || fullName.includes(query)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// Toggle active/blocked user status
async function toggleUserStatus(userId, newStatus) {
    if (!confirm(`Are you sure you want to change user status to ${newStatus}?`)) return;
    
    try {
        const response = await fetch(`${API_URL}/api/admin/users/${userId}/status`, {
            method: 'PUT',
            headers: getAuthHeaders(),
            body: JSON.stringify({ status: newStatus })
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to update user status.');
        
        showNotification(data.message, 'success');
        loadAdminDashboard(); // Reload tables
    } catch (err) {
        showNotification(err.message, 'danger');
    }
}

// Remove/delete user profile
async function deleteUser(userId) {
    if (!confirm("WARNING: This will permanently delete this user, their entire wallet transaction logs, and security alerts. Continue?")) return;
    
    try {
        const response = await fetch(`${API_URL}/api/admin/users/${userId}`, {
            method: 'DELETE',
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to delete user.');
        
        showNotification(data.message, 'success');
        loadAdminDashboard();
    } catch (err) {
        showNotification(err.message, 'danger');
    }
}

// Render security alerts to administrator panel
function renderAdminAlerts(alerts) {
    const tbody = document.getElementById('admin-alerts-tbody');
    if (!tbody) return;
    
    const pendingAlerts = alerts.filter(a => a.status === 'pending');
    
    if (pendingAlerts.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-3">No pending security alerts.</td></tr>`;
        return;
    }
    
    tbody.innerHTML = pendingAlerts.map(a => {
        const date = new Date(a.created_at).toLocaleString();
        const t = a.transaction_details;
        
        return `
            <tr>
                <td><strong>TXN-${t.id}</strong></td>
                <td>${t.sender_name}</td>
                <td>$${t.amount.toFixed(2)}</td>
                <td><span class="status-badge high">${t.fraud_probability}% (${t.risk_level})</span></td>
                <td><small class="d-block text-truncate" style="max-width: 250px;">${t.reason}</small></td>
                <td>
                    <button class="btn btn-sm btn-success me-1" onclick="resolveAlert(${a.id}, 'resolved')">Resolve</button>
                    <button class="btn btn-sm btn-outline-secondary" onclick="resolveAlert(${a.id}, 'dismissed')">Dismiss</button>
                </td>
            </tr>
        `;
    }).join('');
}

// Update alert status
async function resolveAlert(alertId, actionStatus) {
    try {
        const response = await fetch(`${API_URL}/api/admin/alerts/${alertId}/status`, {
            method: 'PUT',
            headers: getAuthHeaders(),
            body: JSON.stringify({ status: actionStatus })
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to resolve alert.');
        
        showNotification(data.message, 'success');
        loadAdminDashboard();
    } catch (err) {
        showNotification(err.message, 'danger');
    }
}

// Fetch and render transaction logs
async function loadTransactions(filterType = 'all') {
    const tbody = document.getElementById('admin-txs-tbody');
    if (!tbody) return;
    
    tbody.innerHTML = `<tr><td colspan="9" class="text-center"><span class="spinner-border spinner-border-sm" role="status"></span> Loading transactions...</td></tr>`;
    
    try {
        const response = await fetch(`${API_URL}/api/admin/transactions?filter=${filterType}`, {
            method: 'GET',
            headers: getAuthHeaders()
        });
        
        const txs = await response.json();
        if (!response.ok) throw new Error(txs.message || 'Failed to retrieve transactions.');
        
        // Cache globally on window object for exports
        window.loadedTransactions = txs;
        
        if (txs.length === 0) {
            tbody.innerHTML = `<tr><td colspan="9" class="text-center text-muted py-4">No transactions recorded.</td></tr>`;
            return;
        }
        
        tbody.innerHTML = txs.map(t => {
            const date = new Date(t.timestamp).toLocaleString();
            
            let typeBadge = '';
            if (t.transaction_type === 'deposit') typeBadge = '<span class="badge bg-success">Deposit</span>';
            else if (t.transaction_type === 'withdrawal') typeBadge = '<span class="badge bg-secondary">Withdrawal</span>';
            else typeBadge = '<span class="badge bg-primary">Transfer</span>';
            
            let predictionBadge = '';
            if (t.fraud_prediction === 'Fraud') {
                predictionBadge = `<span class="status-badge fraud alert-pulse"><i class="bi bi-shield-x"></i> Fraud</span>`;
            } else {
                predictionBadge = `<span class="status-badge genuine"><i class="bi bi-shield-check"></i> Genuine</span>`;
            }
            
            let riskBadge = '';
            if (t.risk_level === 'High') riskBadge = '<span class="badge bg-danger">High</span>';
            else if (t.risk_level === 'Medium') riskBadge = '<span class="badge bg-warning text-dark">Med</span>';
            else riskBadge = '<span class="badge bg-success">Low</span>';
            
            return `
                <tr>
                    <td><strong>TXN-${t.id}</strong></td>
                    <td>${typeBadge}</td>
                    <td>$${t.amount.toFixed(2)}</td>
                    <td>${t.sender_name}</td>
                    <td>${t.receiver_name}</td>
                    <td><small>${date}</small></td>
                    <td><small>${t.location}</small></td>
                    <td>${riskBadge} (${t.fraud_probability}%)</td>
                    <td>${predictionBadge}</td>
                </tr>
            `;
        }).join('');
        
    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center text-danger">${err.message}</td></tr>`;
    }
}

// Export Transactions ledger to CSV format
function exportToCSV() {
    const txs = window.loadedTransactions;
    if (!txs || txs.length === 0) {
        showNotification("No transaction records available to export.", "warning");
        return;
    }
    
    // CSV Header row
    let csvContent = "data:text/csv;charset=utf-8,";
    csvContent += "Transaction ID,Type,Amount ($),Sender,Receiver,Timestamp,IP Address,Location,Device,Risk Score (%),Risk Level,Prediction\n";
    
    // Add row details
    txs.forEach(t => {
        const date = new Date(t.timestamp).toISOString();
        const row = [
            `TXN-${t.id}`,
            t.transaction_type,
            t.amount,
            t.sender_name,
            t.receiver_name,
            date,
            t.ip_address,
            `"${t.location.replace(/"/g, '""')}"`, // Quote escape strings containing commas
            t.device_type,
            t.fraud_probability,
            t.risk_level,
            t.fraud_prediction
        ].join(",");
        csvContent += row + "\n";
    });
    
    // Create download link
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    
    const filterText = document.getElementById('tab-all-txs').classList.contains('active') ? 'all' : 'fraud';
    link.setAttribute("download", `fraudshield_report_${filterText}_${new Date().toISOString().split('T')[0]}.csv`);
    document.body.appendChild(link);
    
    link.click();
    document.body.removeChild(link);
    showNotification("Transactions successfully exported to CSV.", "success");
}

// Export Report as a beautiful PDF by printing standard document window
function exportToPDF() {
    const txs = window.loadedTransactions;
    if (!txs || txs.length === 0) {
        showNotification("No transactions to generate report.", "warning");
        return;
    }
    
    // Create simple printer friendly window content
    const reportWindow = window.open('', '_blank');
    const isFraudFilter = document.getElementById('tab-fraud-txs').classList.contains('active');
    
    const rowsHtml = txs.map(t => `
        <tr>
            <td>TXN-${t.id}</td>
            <td>${t.transaction_type.toUpperCase()}</td>
            <td>$${t.amount.toFixed(2)}</td>
            <td>${t.sender_name}</td>
            <td>${t.receiver_name}</td>
            <td>${new Date(t.timestamp).toLocaleString()}</td>
            <td>${t.location}</td>
            <td>${t.risk_level} (${t.fraud_probability}%)</td>
            <td><strong>${t.fraud_prediction.toUpperCase()}</strong></td>
        </tr>
    `).join('');
    
    reportWindow.document.write(`
        <html>
            <head>
                <title>AI FraudShield Security Audit Report</title>
                <style>
                    body { font-family: Arial, sans-serif; padding: 30px; color: #333; }
                    .header { text-align: center; margin-bottom: 40px; }
                    .header h1 { margin: 0; color: #4f46e5; }
                    .header p { color: #666; margin-top: 5px; }
                    .meta { margin-bottom: 20px; font-size: 14px; color: #444; }
                    table { width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 12px; }
                    th, td { border: 1px solid #ddd; padding: 10px; text-align: left; }
                    th { background-color: #f3f4f6; font-weight: bold; }
                    tr:nth-child(even) { background-color: #f9fafb; }
                    .footer { margin-top: 40px; font-size: 11px; text-align: center; color: #777; }
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>AI FraudShield Audit Report</h1>
                    <p>Financial Transaction Monitoring & Security Analysis Ledger</p>
                </div>
                <div class="meta">
                    <strong>Export Date:</strong> ${new Date().toLocaleString()}<br>
                    <strong>Scope:</strong> ${isFraudFilter ? 'Flagged Suspicious Transactions Only' : 'Complete Ledger Transactions'}<br>
                    <strong>Record Count:</strong> ${txs.length} Transactions
                </div>
                <table>
                    <thead>
                        <tr>
                            <th>TXN ID</th>
                            <th>Type</th>
                            <th>Amount</th>
                            <th>Sender</th>
                            <th>Receiver</th>
                            <th>Timestamp</th>
                            <th>Geographic Location</th>
                            <th>Risk Score</th>
                            <th>AI Prediction</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${rowsHtml}
                    </tbody>
                </table>
                <div class="footer">
                    This document is a computer-generated security report processed via AI Random Forest Classifier. Confidentially secured.
                </div>
                <script>
                    window.onload = function() {
                        window.print();
                        window.close();
                    }
                </script>
            </body>
        </html>
    `);
    
    reportWindow.document.close();
    showNotification("Transactions successfully compiled to PDF format.", "success");
}

// Notification Helper
function showNotification(message, type = 'success') {
    const container = document.getElementById('notification-container') || document.body;
    const toast = document.createElement('div');
    toast.className = `alert alert-${type} glass-card position-fixed bottom-0 end-0 m-3 z-3`;
    toast.style.minWidth = '300px';
    toast.innerHTML = `
        <div class="d-flex justify-content-between align-items-center">
            <span>${message}</span>
            <button type="button" class="btn-close btn-close-white ms-3" data-bs-dismiss="alert" aria-label="Close"></button>
        </div>
    `;
    container.appendChild(toast);
    
    // Remove after 4s
    setTimeout(() => {
        toast.classList.add('fade');
        setTimeout(() => toast.remove(), 500);
    }, 4000);
}
