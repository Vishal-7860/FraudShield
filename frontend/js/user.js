// User Dashboard Operations

document.addEventListener('DOMContentLoaded', () => {
    // 1. Enforce Authentication
    checkAuthAndRedirect('user');
    
    // 2. Initial Data Load
    loadUserDashboard();
    loadUserProfile();
    
    // 3. Form Submit Handler
    const transForm = document.getElementById('transaction-form');
    if (transForm) {
        transForm.addEventListener('submit', handleTransactionSubmit);
    }
    
    // 4. Edit Profile Handler
    const profileForm = document.getElementById('profile-form');
    if (profileForm) {
        profileForm.addEventListener('submit', handleProfileUpdate);
    }
    
    // 5. Change Tx Type handler to toggle recipient field
    const txTypeSelect = document.getElementById('tx-type');
    if (txTypeSelect) {
        txTypeSelect.addEventListener('change', (e) => {
            const recipientGroup = document.getElementById('recipient-group');
            if (e.target.value === 'transfer') {
                recipientGroup.style.display = 'block';
                document.getElementById('tx-recipient').setAttribute('required', 'required');
            } else {
                recipientGroup.style.display = 'none';
                document.getElementById('tx-recipient').removeAttribute('required');
            }
        });
    }
});

// Load User Account, History & Alerts
async function loadUserDashboard() {
    try {
        const response = await fetch(`${API_URL}/api/user/dashboard`, {
            method: 'GET',
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to fetch dashboard data.');
        
        // Update elements
        document.getElementById('wallet-balance').innerText = `$${data.balance.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
        
        // Update user display name in sidebar
        const user = getUser();
        if (user) {
            document.getElementById('sidebar-username').innerText = user.username;
        }
        
        // Render Transaction History
        renderTransactions(data.transactions);
        
        // Render Fraud Alerts
        renderAlerts(data.alerts);
        
    } catch (err) {
        console.error(err);
        showNotification(err.message, 'danger');
    }
}

// Render transactions to history table
function renderTransactions(transactions) {
    const tbody = document.getElementById('transactions-table-body');
    if (!tbody) return;
    
    if (transactions.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No transactions found.</td></tr>`;
        return;
    }
    
    tbody.innerHTML = transactions.map(t => {
        const date = new Date(t.timestamp).toLocaleString();
        
        let typeBadge = '';
        if (t.transaction_type === 'deposit') typeBadge = '<span class="badge bg-success">Deposit</span>';
        else if (t.transaction_type === 'withdrawal') typeBadge = '<span class="badge bg-secondary">Withdrawal</span>';
        else typeBadge = '<span class="badge bg-primary">Transfer</span>';
        
        let predictionBadge = '';
        if (t.fraud_prediction === 'Fraud') {
            predictionBadge = `<span class="status-badge fraud alert-pulse"><i class="bi bi-shield-x"></i> Flagged</span>`;
        } else {
            predictionBadge = `<span class="status-badge genuine"><i class="bi bi-shield-check"></i> Genuine</span>`;
        }
        
        // Determine flow display (incoming green, outgoing red/white)
        const user = getUser();
        let amountDisplay = '';
        if (t.transaction_type === 'deposit' || (t.transaction_type === 'transfer' && t.receiver_name === user.username)) {
            amountDisplay = `<span class="text-success font-weight-bold">+$${t.amount.toFixed(2)}</span>`;
        } else {
            amountDisplay = `<span class="text-danger font-weight-bold">-$${t.amount.toFixed(2)}</span>`;
        }
        
        return `
            <tr>
                <td>${typeBadge}</td>
                <td>${amountDisplay}</td>
                <td>${t.sender_name}</td>
                <td>${t.receiver_name}</td>
                <td><small class="text-muted">${date}</small></td>
                <td><small>${t.location}</small></td>
                <td>${predictionBadge}</td>
            </tr>
        `;
    }).join('');
}

// Render alerts
function renderAlerts(alerts) {
    const alertContainer = document.getElementById('alerts-container');
    const alertCount = document.getElementById('alert-count-badge');
    if (!alertContainer) return;
    
    const pendingAlerts = alerts.filter(a => a.status === 'pending');
    
    if (alertCount) {
        if (pendingAlerts.length > 0) {
            alertCount.innerText = pendingAlerts.length;
            alertCount.style.display = 'inline-block';
        } else {
            alertCount.style.display = 'none';
        }
    }
    
    if (alerts.length === 0) {
        alertContainer.innerHTML = `
            <div class="text-center text-muted py-4">
                <i class="bi bi-shield-check text-success fs-1"></i>
                <p class="mt-2 mb-0">No security alerts detected on your account.</p>
            </div>
        `;
        return;
    }
    
    alertContainer.innerHTML = alerts.map(a => {
        const date = new Date(a.created_at).toLocaleString();
        const t = a.transaction_details;
        
        let statusBadge = '';
        if (a.status === 'pending') statusBadge = '<span class="badge bg-danger">Requires Review</span>';
        else if (a.status === 'resolved') statusBadge = '<span class="badge bg-success">Resolved</span>';
        else statusBadge = '<span class="badge bg-secondary">Dismissed</span>';
        
        return `
            <div class="alert glass-card p-3 mb-3 border-start border-4 ${a.status === 'pending' ? 'border-danger' : 'border-secondary'}">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <h6 class="mb-0 text-danger font-weight-bold"><i class="bi bi-exclamation-triangle-fill"></i> Suspicious Transaction</h6>
                    ${statusBadge}
                </div>
                <p class="mb-1 text-sm"><small>A transfer of <strong>$${t.amount.toFixed(2)}</strong> to <strong>${t.receiver_name}</strong> was flagged by AI Shield.</small></p>
                <div class="bg-black bg-opacity-25 rounded p-2 mb-2">
                    <small class="text-secondary d-block"><strong>Risk Probability:</strong> ${t.fraud_probability}% (${t.risk_level} Risk)</small>
                    <small class="text-secondary d-block"><strong>Reason:</strong> ${t.reason}</small>
                </div>
                <div class="d-flex justify-content-between align-items-center">
                    <small class="text-muted">${date}</small>
                    <small class="text-muted"><i class="bi bi-geo-alt"></i> ${t.location} (${t.ip_address})</small>
                </div>
            </div>
        `;
    }).join('');
}

// Load Profile Info
async function loadUserProfile() {
    try {
        const response = await fetch(`${API_URL}/api/user/profile`, {
            method: 'GET',
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Failed to fetch profile.');
        
        // Prefill forms if present
        const formFullName = document.getElementById('profile-fullname');
        const formEmail = document.getElementById('profile-email');
        const formPhone = document.getElementById('profile-phone');
        const formAddress = document.getElementById('profile-address');
        
        if (formFullName) formFullName.value = data.profile?.full_name || '';
        if (formEmail) formEmail.value = data.email || '';
        if (formPhone) formPhone.value = data.profile?.phone || '';
        if (formAddress) formAddress.value = data.profile?.address || '';
        
        // Also update landing header welcome
        const welcomeHeader = document.getElementById('user-welcome-name');
        if (welcomeHeader) {
            welcomeHeader.innerText = data.profile?.full_name || data.username;
        }
    } catch (err) {
        console.error(err);
    }
}

// Handle Profile Update
async function handleProfileUpdate(e) {
    e.preventDefault();
    
    const email = document.getElementById('profile-email').value;
    const fullName = document.getElementById('profile-fullname').value;
    const phone = document.getElementById('profile-phone').value;
    const address = document.getElementById('profile-address').value;
    const password = document.getElementById('profile-password').value;
    
    const payload = { email, full_name: fullName, phone, address };
    if (password) payload.password = password;
    
    try {
        const response = await fetch(`${API_URL}/api/user/profile`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(payload)
        });
        
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'Profile update failed.');
        
        showNotification(data.message, 'success');
        
        // Update cached email in localstorage
        const user = getUser();
        user.email = email;
        localStorage.setItem('fs_user', JSON.stringify(user));
        
        // Reload settings view
        loadUserProfile();
        
        // Clear password box
        document.getElementById('profile-password').value = '';
    } catch (err) {
        showNotification(err.message, 'danger');
    }
}

// Send Money / Transaction Handler
async function handleTransactionSubmit(e) {
    e.preventDefault();
    
    const amount = parseFloat(document.getElementById('tx-amount').value);
    const type = document.getElementById('tx-type').value;
    const receiver = document.getElementById('tx-recipient').value;
    const device = document.getElementById('tx-device').value;
    
    const submitBtn = e.target.querySelector('button[type="submit"]');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Scoring Transaction...';
    
    try {
        // Fetch real external IP dynamically to pass to backend so ip-api.com returns real cities
        let publicIp = '127.0.0.1';
        try {
            const ipResponse = await fetch('https://api.ipify.org?format=json', { timeout: 2000 });
            if (ipResponse.ok) {
                const ipData = await ipResponse.json();
                publicIp = ipData.ip;
            }
        } catch (ipErr) {
            console.log('Using local IP routing fallback', ipErr);
        }
        
        const payload = {
            amount: amount,
            type: type,
            receiver: receiver,
            device_type: device,
            ip_address: publicIp
        };
        
        const response = await fetch(`${API_URL}/api/user/transaction`, {
            method: 'POST',
            headers: getAuthHeaders(),
            body: JSON.stringify(payload)
        });
        
        const data = await response.json();
        submitBtn.disabled = false;
        submitBtn.innerText = 'Submit Transaction';
        
        if (!response.ok) throw new Error(data.message || 'Transaction submission failed.');
        
        // Open Modal to show prediction output
        showPredictionModal(data.transaction, data.flagged);
        
        // Clear Form
        document.getElementById('tx-amount').value = '';
        document.getElementById('tx-recipient').value = '';
        
        // Reload dashboard ledger
        loadUserDashboard();
        
    } catch (err) {
        submitBtn.disabled = false;
        submitBtn.innerText = 'Submit Transaction';
        showNotification(err.message, 'danger');
    }
}

// Display AI scoring outputs in prediction result modal
function showPredictionModal(tx, flagged) {
    const modalEl = document.getElementById('predictionModal');
    if (!modalEl) return;
    
    // Select elements
    const probVal = document.getElementById('modal-prob');
    const predVal = document.getElementById('modal-prediction');
    const riskVal = document.getElementById('modal-risk');
    const scoreVal = document.getElementById('modal-score');
    const reasonVal = document.getElementById('modal-reason');
    const reasonBox = document.getElementById('modal-reason-box');
    const modalHeader = document.getElementById('predictionModalLabel');
    const modalBody = modalEl.querySelector('.modal-content');
    
    probVal.innerText = `${tx.fraud_probability}%`;
    predVal.innerText = tx.fraud_prediction;
    riskVal.innerText = tx.risk_level;
    scoreVal.innerText = tx.risk_score;
    
    // Style prediction indicators
    if (flagged) {
        modalHeader.innerHTML = '⚠️ Security Alert: High Risk Transaction';
        modalHeader.className = 'modal-title text-danger';
        predVal.className = 'h4 text-danger font-weight-bold';
        riskVal.className = 'status-badge bg-danger text-white';
        reasonVal.innerText = tx.reason;
        reasonBox.style.display = 'block';
        
        // Trigger red flashing card outline
        modalBody.style.border = '2px solid #ef4444';
    } else {
        modalHeader.innerHTML = '✅ Transaction Verified';
        modalHeader.className = 'modal-title text-success';
        predVal.className = 'h4 text-success font-weight-bold';
        riskVal.className = 'status-badge bg-success text-white';
        reasonBox.style.display = 'none';
        
        modalBody.style.border = '1px solid var(--border-color)';
    }
    
    const bootstrapModal = new bootstrap.Modal(modalEl);
    bootstrapModal.show();
}

// Helper to flash notification toasts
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
